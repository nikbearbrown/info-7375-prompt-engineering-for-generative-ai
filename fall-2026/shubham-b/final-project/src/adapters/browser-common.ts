/** Shared helpers for the Playwright adapters. */

import { randomUUID } from 'node:crypto';
import { AxeBuilder } from '@axe-core/playwright';
import type { Browser, BrowserContext, Page } from 'playwright';
import { chromium } from 'playwright';
import { ToolError } from '../errors';
import { violationKey } from '../ledger';
import type { ToolName, Viewport, Violation } from '../types';
import type { Resolver } from './network-policy';
import { contentProblem, SNAPSHOT_SCRIPT, type PageSnapshot } from './page-content';

export const newId = (prefix: string): string => `${prefix}_${randomUUID().replace(/-/g, '').slice(0, 12)}`;

export interface BrowserOptions {
  /** Chromium executable. Default: the one Playwright installed. */
  readonly executablePath?: string;
  readonly navigationTimeoutMs?: number;
  /** Looks a host name up before a page may request it. Default: the system resolver. Tests inject a fake. */
  readonly resolve?: Resolver;
}

let shared: Promise<Browser> | null = null;

export function launchBrowser(o: BrowserOptions): Promise<Browser> {
  shared ??= chromium
    .launch({ headless: true, ...(o.executablePath ? { executablePath: o.executablePath } : {}) })
    .catch((e: unknown) => {
      shared = null;
      throw new ToolError('scan', 'BROWSER_UNAVAILABLE', `could not start the browser: ${String((e as Error).message).slice(0, 200)}`, false);
    });
  return shared;
}

export async function closeBrowser(): Promise<void> {
  const b = shared;
  shared = null;
  if (b) await (await b).close();
}

export async function newContext(browser: Browser, viewport: Viewport): Promise<BrowserContext> {
  return browser.newContext({
    viewport: { width: viewport.width, height: viewport.height },
    deviceScaleFactor: 1,
    reducedMotion: 'reduce',
    serviceWorkers: 'block',
    acceptDownloads: false,
    permissions: [],
    // axe is injected into the page; a strict Content-Security-Policy would block it.
    bypassCSP: true,
  });
}

/**
 * Closes any window the scanned page opens (window.open, target=_blank). Pages that have no opener are left
 * alone: axe-core opens its own helper page in the same context and needs it. A window opened with
 * `noopener` also has no opener, so it stays open until the context closes; it is harmless, because the
 * context-level route refuses every request from a page other than the scanned one.
 */
export function closePopups(context: BrowserContext, main: Page): void {
  context.on('page', (popup) => {
    if (popup === main) return;
    void popup
      .opener()
      .then((opener) => (opener ? popup.close() : undefined))
      .catch(() => undefined);
  });
}

/**
 * Refuses every WebSocket from every page in the context. A page-level or context-level `route` does not
 * see WebSocket handshakes, so this is a separate, explicit block (ADR-0013).
 */
export async function blockWebSockets(context: BrowserContext): Promise<void> {
  await context.routeWebSocket(
    () => true,
    (ws) => {
      void ws.close({ code: 1008, reason: 'blocked by A11yProof' });
    },
  );
}

/** Fails the scan when the loaded page is blank: an empty page has no violations and must not read as clean. */
export async function assertHasContent(page: Page, tool: ToolName): Promise<void> {
  const snapshot = (await page.evaluate(SNAPSHOT_SCRIPT).catch(() => null)) as PageSnapshot | null;
  const problem = snapshot ? contentProblem(snapshot) : 'the page could not be inspected';
  if (problem) throw new ToolError(tool, 'NAVIGATION_FAILED', problem, false);
}

export function mapNavigationError(tool: ToolName, e: unknown): ToolError {
  if (e instanceof ToolError) return e;
  const msg = String((e as Error)?.message ?? e).slice(0, 300);
  if ((e as Error)?.name === 'TimeoutError') return new ToolError(tool, 'TIMEOUT', msg, true);
  return new ToolError(tool, 'NAVIGATION_FAILED', msg, false);
}

/** axe's selector path, with shadow-DOM groups joined by a space (Playwright's CSS engine pierces open shadow roots). */
export function flattenTarget(target: unknown): string[] {
  if (!Array.isArray(target)) return [];
  return target.map((t) => (Array.isArray(t) ? t.join(' ') : String(t)));
}

export interface AxeOutcome {
  readonly violations: Violation[];
  readonly axeVersion: string;
}

/** Runs axe on the page and flattens rule -> nodes into one Violation per node. `pageUrl` is the identity URL for keys. */
export async function runAxe(page: Page, pageUrl: string, viewport: Viewport, wcagTags: readonly string[], tool: ToolName): Promise<AxeOutcome> {
  let results;
  try {
    results = await new AxeBuilder({ page: page as never }).withTags([...wcagTags]).analyze();
  } catch (e) {
    throw new ToolError(tool, 'AXE_FAILED', String((e as Error).message).slice(0, 300), false);
  }
  const violations: Violation[] = [];
  for (const rule of results.violations) {
    for (const node of rule.nodes) {
      const target = flattenTarget(node.target);
      violations.push({
        key: violationKey({ ruleId: rule.id, pageUrl, target }),
        ruleId: rule.id,
        impact: (node.impact ?? rule.impact ?? null) as Violation['impact'],
        wcagTags: rule.tags.filter((t) => t.startsWith('wcag')),
        pageUrl,
        viewport: viewport.name,
        target,
        html: { kind: 'untrusted_page_text', origin: pageUrl, text: node.html },
        failureSummary: { kind: 'untrusted_page_text', origin: pageUrl, text: node.failureSummary ?? '' },
      });
    }
  }
  return { violations, axeVersion: results.testEngine.version };
}
