/**
 * ScannerTool on Playwright and axe-core: loads one allow-listed page in a real browser and scans it.
 *
 * - Every top-level navigation, redirect hop, meta refresh and location change goes through
 *   `hooks.checkNavigation` (via request interception) before it is allowed to leave the browser. A denial
 *   aborts the request and the scan; the guard then throws the denial whatever this adapter returns.
 * - Redirects are followed by this adapter, one hop at a time, never by the browser (see `followAndFulfill`):
 *   the browser does not call the route handler for the hops it follows itself.
 * - A redirect may not change the origin of an iframe or a subresource: the final response is fulfilled under
 *   the URL first requested, so a cross-origin target would reach the page as same-origin, past CORS. Such a
 *   redirect is refused before its target is requested (ADR-0020).
 * - It loads exactly the URL it is given. It never follows links and never crawls.
 * - Iframe navigations go through the same check as top-level ones: a frame on an origin the allow-list does
 *   not accept is refused and ends the scan.
 * - Other requests from the page are judged by `decideSubresource` (src/adapters/network-policy.ts): the page's
 *   own allow-listed origin may load its own assets even when it is a private address, but only at paths the
 *   allow-list covers (`hooks.allowsRequest`); any other private destination is refused, and host names are
 *   resolved and refused if they point at a private address.
 * - Popups are closed and their requests refused, and WebSockets are blocked (ADR-0013).
 * - Each scan uses its own browser context, which is discarded afterwards.
 */

import type { Route } from 'playwright';
import { ToolError } from '../errors';
import type { ScanHooks, ScanRequest, ScanResult, ScannerTool } from '../types';
import { ArtifactStore } from './artifact-store';
import { assertHasContent, blockWebSockets, closePopups, launchBrowser, mapNavigationError, newContext, newId, runAxe, type BrowserOptions } from './browser-common';
import { decideSubresource, systemResolver } from './network-policy';
import { responseProblem } from './page-content';

/** Redirect hops this scanner will follow for one request. Chromium's own limit is 20. */
const MAX_REDIRECTS = 10;

const originOf = (url: string): string => {
  try {
    return new URL(url).origin;
  } catch {
    return '';
  }
};

export class PlaywrightScanner implements ScannerTool {
  constructor(
    private readonly store: ArtifactStore,
    private readonly opts: BrowserOptions = {},
    private readonly now: () => Date = () => new Date(),
  ) {}

  async scan(req: ScanRequest, hooks: ScanHooks): Promise<ScanResult> {
    const browser = await launchBrowser(this.opts);
    const context = await newContext(browser, req.viewport);
    const timeout = this.opts.navigationTimeoutMs ?? 30_000;
    const chain: string[] = [req.url];
    // The origins this scan may load from: the page it was asked for (the guard has already checked it against
    // the allow-list) and each navigation target the allow-list accepted.
    const allowedOrigins = new Set<string>([originOf(req.url)]);
    const resolve = this.opts.resolve ?? systemResolver();
    let denied = false;
    try {
      await blockWebSockets(context);
      const page = await context.newPage();
      closePopups(context, page);
      page.setDefaultNavigationTimeout(timeout);
      /**
       * Fetches a request in this process and follows its redirects HERE, one hop at a time, asking `judge` about
       * each target before it is requested, then fulfills the browser with the final response. The browser is never
       * left to follow a redirect itself: after `route.continue()`, or after fulfilling a 3xx, Chromium requests the
       * next hops without calling the route handler (observed, 2026-12-18), so a chain could reach a destination
       * nobody judged. Returns true when a final response was fulfilled, false when the request was refused.
       * Redirects that change the protocol are refused (`route.fetch` cannot follow them); that fails closed.
       */
      const followAndFulfill = async (route: Route, first: string, judge: (next: string, current: string) => Promise<boolean>): Promise<boolean> => {
        let current = first;
        for (let hops = 0; hops <= MAX_REDIRECTS; hops++) {
          let res;
          try {
            res = await route.fetch({ url: current, maxRedirects: 0 });
          } catch {
            await route.abort('failed');
            return false;
          }
          const location = res.status() >= 300 && res.status() < 400 ? res.headers()['location'] : undefined;
          if (location === undefined) {
            await route.fulfill({ response: res });
            return true;
          }
          let next: string;
          try {
            next = new URL(location, current).toString();
          } catch {
            await route.abort('blockedbyclient');
            return false;
          }
          if (!(await judge(next, current))) {
            await route.abort('blockedbyclient');
            return false;
          }
          current = next;
        }
        await route.abort('failed'); // too many redirects
        return false;
      };

      // The main frame is different: its URL has to be the page's real URL, so a redirect is not fulfilled with the
      // final content. The navigation is aborted and the scan navigates to the next hop itself (see the loop below),
      // which makes every hop a fresh, routed navigation.
      const redirect = { next: null as string | null };

      // A context route, not a page route: only a context route sees the first request of a popup.
      await context.route('**/*', async (route) => {
        const request = route.request();
        const url = request.url();
        let frame;
        try {
          frame = request.frame();
        } catch {
          await route.abort('blockedbyclient'); // a worker request with no frame
          return;
        }
        if (frame.page() !== page) {
          await route.abort('blockedbyclient'); // a popup, or anything outside the scanned tab
          return;
        }
        if (request.isNavigationRequest()) {
          const isMain = frame === page.mainFrame();
          const from = isMain ? (chain[chain.length - 1] ?? req.url) : (frame.parentFrame()?.url() ?? req.url);
          if (isMain && url !== from) chain.push(url);
          if (!hooks.checkNavigation(from, url).allowed) {
            denied = true;
            await route.abort('blockedbyclient');
            return;
          }
          allowedOrigins.add(originOf(url));
          if (!isMain) {
            // An iframe: every hop is asked about, and a redirect may not move the frame to another origin.
            await followAndFulfill(route, url, async (next, current) => {
              if (!hooks.checkNavigation(current, next).allowed) {
                denied = true;
                return false;
              }
              if (originOf(next) !== originOf(url)) return false;
              allowedOrigins.add(originOf(next));
              return true;
            });
            return;
          }
          let hop;
          try {
            hop = await route.fetch({ maxRedirects: 0 });
          } catch {
            await route.abort('failed');
            return;
          }
          const location = hop.status() >= 300 && hop.status() < 400 ? hop.headers()['location'] : undefined;
          if (location === undefined) {
            await route.fulfill({ response: hop });
            return;
          }
          let next: string;
          try {
            next = new URL(location, url).toString();
          } catch {
            denied = true;
            await route.abort('blockedbyclient');
            return;
          }
          if (!hooks.checkNavigation(url, next).allowed) {
            denied = true;
            await route.abort('blockedbyclient');
            return;
          }
          allowedOrigins.add(originOf(next));
          chain.push(next);
          redirect.next = next;
          await route.abort('aborted');
          return;
        }
        const decision = await decideSubresource(url, allowedOrigins, resolve, hooks.allowsRequest);
        if (!decision.allowed) {
          await route.abort('blockedbyclient');
          return;
        }
        // Subresources too: a redirect must not take the browser anywhere that was not judged. Nor to another
        // origin: the final response is served under the first URL, so the page would read it as its own.
        await followAndFulfill(
          route,
          url,
          async (next) => originOf(next) === originOf(url) && (await decideSubresource(next, allowedOrigins, resolve, hooks.allowsRequest)).allowed,
        );
      });

      let response;
      let target = req.url;
      for (let hops = 0; ; hops++) {
        redirect.next = null;
        try {
          response = await page.goto(target, { waitUntil: 'load' });
          break;
        } catch (e) {
          if (denied) throw new ToolError('scan', 'NAVIGATION_FAILED', 'navigation was blocked by the allow-list', false);
          if (redirect.next !== null) {
            if (hops >= MAX_REDIRECTS) throw new ToolError('scan', 'NAVIGATION_FAILED', 'the page redirected too many times', false);
            target = redirect.next;
            continue;
          }
          throw mapNavigationError('scan', e);
        }
      }
      if (denied) throw new ToolError('scan', 'NAVIGATION_FAILED', 'navigation was blocked by the allow-list', false);
      const problem = responseProblem(response ? response.status() : null, response ? await response.headerValue('content-type') : null);
      if (problem) throw new ToolError('scan', 'NAVIGATION_FAILED', problem, false);
      await page.evaluate('document.fonts && document.fonts.ready').catch(() => undefined);
      await page.waitForLoadState('networkidle', { timeout: 5_000 }).catch(() => undefined);
      if (denied) throw new ToolError('scan', 'NAVIGATION_FAILED', 'navigation was blocked by the allow-list', false);
      await assertHasContent(page, 'scan');

      const finalUrl = page.url();
      const axe = await runAxe(page, req.url, req.viewport, req.wcagTags, 'scan');
      const scanId = newId('scan');
      const png = await page.screenshot({ fullPage: true, animations: 'disabled', caret: 'hide', type: 'png' });
      const screenshot = this.store.put(`${scanId}-baseline-${req.viewport.name}.png`, png);
      return {
        scanId,
        requestedUrl: req.url,
        finalUrl,
        redirectChain: chain,
        viewport: req.viewport,
        axeVersion: axe.axeVersion,
        scannedAt: this.now().toISOString(),
        violations: axe.violations,
        screenshot,
      };
    } finally {
      await context.close().catch(() => undefined);
    }
  }
}
