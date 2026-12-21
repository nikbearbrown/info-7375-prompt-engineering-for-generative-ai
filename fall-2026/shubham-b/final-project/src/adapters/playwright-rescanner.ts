/**
 * RescannerTool: serves the sandbox branch on a local port, loads the page there, runs axe, and measures the layout.
 *
 * - It serves the working tree of the sandbox, never the live site. The browser may talk to that one local origin
 *   only: every other request is aborted, so a re-scan is repeatable and cannot reach the network.
 * - Layout: a full-page screenshot is compared with the baseline screenshot of the live page (the original one,
 *   never the previous fix). Pixels inside the bounding boxes of `changedTargets` are not counted. Horizontal
 *   overflow counts as introduced if the page is wider than the viewport now and the baseline was not.
 * - Limit, written down in ADR-0007: this is only a fair comparison for pages whose assets live in the repo.
 *   A page that loads fonts or images from other hosts looks different here, and that shows up as a layout diff.
 *   It fails closed (a spurious LAYOUT_BROKEN), never open.
 * - Violation keys use the live page URL (`req.pageUrl`), so they line up with the baseline scan.
 */

import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import type { Page } from 'playwright';
import { ToolError } from '../errors';
import type { RescanRequest, RescanResult, RescannerTool } from '../types';
import { ArtifactStore } from './artifact-store';
import { assertHasContent, blockWebSockets, closePopups, launchBrowser, mapNavigationError, newContext, newId, runAxe, type BrowserOptions } from './browser-common';
import { responseProblem } from './page-content';
import { comparePngs, isWholePageTarget, type Box } from './pixel-diff';
import type { SandboxInfo } from './git-sandbox';
import { serveDirectory } from './static-server';

const exec = promisify(execFile);

export interface RescannerOptions extends BrowserOptions {
  /** Sub-directory of the repo that is the site root (for example "public" or "docs"). Default: the repo root. */
  readonly siteRoot?: string;
  /** Per-channel tolerance for the pixel comparison, 0..255. Default 16. */
  readonly channelTolerance?: number;
}

export class PlaywrightRescanner implements RescannerTool {
  constructor(
    private readonly sandbox: SandboxInfo,
    private readonly store: ArtifactStore,
    private readonly opts: RescannerOptions = {},
  ) {}

  async rescan(req: RescanRequest): Promise<RescanResult> {
    if (req.sandboxId !== this.sandbox.sandboxId || req.branch !== this.sandbox.branch) {
      throw new ToolError('rescan', 'SANDBOX_SERVER_FAILED', 'this re-scanner serves one sandbox and one branch', false);
    }
    const head = await exec('git', ['rev-parse', 'HEAD'], { cwd: this.sandbox.dir }).then((r) => r.stdout.trim(), () => '');
    if (head !== req.commit) {
      throw new ToolError('rescan', 'SANDBOX_SERVER_FAILED', 'the sandbox is not at the commit to be re-scanned', false);
    }

    let live: URL;
    try {
      live = new URL(req.pageUrl);
    } catch {
      throw new ToolError('rescan', 'NAVIGATION_FAILED', 'the page URL cannot be parsed', false);
    }
    const root = this.opts.siteRoot ? `${this.sandbox.dir}/${this.opts.siteRoot}` : this.sandbox.dir;
    const server = await serveDirectory(root).catch((e: Error) => {
      throw new ToolError('rescan', 'SANDBOX_SERVER_FAILED', e.message.slice(0, 200), false);
    });
    const browser = await launchBrowser(this.opts);
    const context = await newContext(browser, req.viewport);
    try {
      await blockWebSockets(context);
      const page = await context.newPage();
      closePopups(context, page);
      page.setDefaultNavigationTimeout(this.opts.navigationTimeoutMs ?? 30_000);
      // A context route, so that a popup's requests are refused too. Only the sandbox server may be reached.
      await context.route('**/*', (route) => (route.request().url().startsWith(server.origin + '/') ? route.continue() : route.abort('blockedbyclient')));

      let response;
      try {
        response = await page.goto(`${server.origin}${live.pathname}${live.search}`, { waitUntil: 'load' });
      } catch (e) {
        throw mapNavigationError('rescan', e);
      }
      const problem = responseProblem(response ? response.status() : null, response ? await response.headerValue('content-type') : null);
      if (problem) throw new ToolError('rescan', 'NAVIGATION_FAILED', `the sandbox page: ${problem}`, false);
      await page.evaluate('document.fonts && document.fonts.ready').catch(() => undefined);
      await page.waitForLoadState('networkidle', { timeout: 5_000 }).catch(() => undefined);
      await assertHasContent(page, 'rescan');

      const axe = await runAxe(page, req.pageUrl, req.viewport, req.wcagTags, 'rescan');
      const boxes = await measureBoxes(page, req.changedTargets);
      const afterWidth = (await page.evaluate('document.documentElement.scrollWidth').catch(() => 0)) as number;
      const png = await page.screenshot({ fullPage: true, animations: 'disabled', caret: 'hide', type: 'png' });

      const scanId = newId('rescan');
      let baseline: Buffer;
      try {
        baseline = this.store.read(req.baselineScreenshot);
      } catch (e) {
        throw new ToolError('rescan', 'AXE_FAILED', `the baseline screenshot cannot be used: ${(e as Error).message}`, false);
      }
      const diff = comparePngs(baseline, png, boxes, this.opts.channelTolerance ?? 16);
      const baselineOverflowed = diff.baselineWidth > req.viewport.width;
      const afterOverflowed = afterWidth > req.viewport.width;

      return {
        scanId,
        commit: req.commit,
        pageUrl: req.pageUrl,
        viewport: req.viewport,
        violations: axe.violations,
        layout: {
          baselineScreenshot: req.baselineScreenshot,
          afterScreenshot: this.store.put(`${scanId}-after-${req.viewport.name}.png`, png),
          diffImage: this.store.put(`${scanId}-diff-${req.viewport.name}.png`, diff.diffPng),
          diffRatioOutsideChanged: diff.ratio,
          horizontalOverflowIntroduced: afterOverflowed && !baselineOverflowed,
        },
      };
    } finally {
      await context.close().catch(() => undefined);
      await server.close();
    }
  }
}

/** Document-coordinate boxes of the changed nodes. A target that cannot be found is simply not masked. */
async function measureBoxes(page: Page, targets: readonly (readonly string[])[]): Promise<Box[]> {
  const boxes: Box[] = [];
  const scroll = (await page.evaluate('({ x: window.scrollX, y: window.scrollY })')) as { x: number; y: number };
  for (const target of targets) {
    if (target.length === 0 || isWholePageTarget(target)) continue;
    try {
      let scope: Page | ReturnType<Page['frameLocator']> = page;
      for (const sel of target.slice(0, -1)) scope = scope.frameLocator(sel);
      const box = await scope.locator(target[target.length - 1] as string).first().boundingBox({ timeout: 2_000 });
      if (box) boxes.push({ x: box.x + scroll.x, y: box.y + scroll.y, width: box.width, height: box.height });
    } catch {
      /* not found: no mask for it */
    }
  }
  return boxes;
}
