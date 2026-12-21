/**
 * Opt-in: needs Chromium and A11YPROOF_ADAPTER_BROWSER=1. Talks only to servers on 127.0.0.1 that the test starts.
 */
import { createServer, type Server } from 'node:http';
import { afterAll, describe, expect, it } from 'vitest';
import { ArtifactStore } from '../../src/adapters/artifact-store';
import { closeBrowser } from '../../src/adapters/browser-common';
import { GitSandboxEditor, provisionSandbox } from '../../src/adapters/git-sandbox';
import { FileLedger } from '../../src/adapters/file-ledger';
import { PlaywrightRescanner } from '../../src/adapters/playwright-rescanner';
import { PlaywrightScanner } from '../../src/adapters/playwright-scanner';
import { serveDirectory } from '../../src/adapters/static-server';
import { ToolError } from '../../src/errors';
import { violationKey } from '../../src/ledger';
import { runLoop } from '../../src/loop';
import type { ScanHooks } from '../../src/types';
import { DESKTOP, makeConfig } from '../support/builders';
import { FakeClock, FakeGate, FakeIds, FakePrOpener, type AgentScript, ScriptedAgent } from '../support/fakes';
import { BROWSER_TESTS, makeRepo, tempDir } from './helpers';

const SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="#036"/></svg>';
const PAGE = [
  '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Acme</title></head>',
  '<body><main><h1>Acme</h1>',
  '<img src="logo.svg" width="40" height="40">',
  '<p>Hello</p></main></body></html>',
  '',
].join('\n');
const FIX = { find: '<img src="logo.svg" width="40" height="40">', replace: '<img src="logo.svg" width="40" height="40" alt="Acme logo">' };

const allowAll = (origin: string): ScanHooks => ({
  checkNavigation: (_f, to) => (to.startsWith(origin) ? { allowed: true } : { allowed: false, code: 'REDIRECT_NOT_ALLOW_LISTED', message: 'no' }),
});

const servers: { close(): Promise<void> }[] = [];
afterAll(async () => {
  for (const s of servers) await s.close();
  await closeBrowser();
});

describe.skipIf(!BROWSER_TESTS)('Playwright adapters (local fixtures only)', () => {
  async function world() {
    const source = makeRepo({ 'index.html': PAGE, 'logo.svg': SVG });
    const live = await serveDirectory(source);
    servers.push(live);
    const store = new ArtifactStore(tempDir('art'));
    const sandbox = await provisionSandbox({ source, baseBranch: 'main', runId: 'run_0001', sandboxId: 'sbx_1', branchPrefix: 'a11yproof/', root: tempDir('sbx') });
    return { source, live, store, sandbox, editor: new GitSandboxEditor(sandbox) };
  }
  const tags = ['wcag2a', 'wcag2aa'];

  it('scans a page, finds the missing alt text, and keys violations by the requested URL', async () => {
    const { live, store } = await world();
    const url = `${live.origin}/index.html`;
    const res = await new PlaywrightScanner(store).scan({ url, viewport: DESKTOP, wcagTags: tags }, allowAll(live.origin));
    const v = res.violations.find((x) => x.ruleId === 'image-alt');
    expect(v).toBeDefined();
    expect(v!.key).toBe(violationKey({ ruleId: 'image-alt', pageUrl: url, target: v!.target }));
    expect(v!.html.kind).toBe('untrusted_page_text');
    expect(res.finalUrl).toBe(url);
    expect(res.screenshot.sha256).toMatch(/^[0-9a-f]{64}$/);
  });

  it('asks the hook before following a redirect and stops when it says no', async () => {
    const { live, store } = await world();
    const redirecting: Server = createServer((_q, r) => r.writeHead(302, { location: `${live.origin}/index.html` }).end());
    await new Promise<void>((ok) => redirecting.listen(0, '127.0.0.1', ok));
    servers.push({ close: () => new Promise((ok) => redirecting.close(() => ok())) });
    const port = (redirecting.address() as { port: number }).port;
    const seen: string[] = [];
    const hooks: ScanHooks = {
      checkNavigation: (_f, to) => (seen.push(to), to.includes(`:${port}`) ? { allowed: true } : { allowed: false, code: 'REDIRECT_NOT_ALLOW_LISTED', message: 'off the list' }),
    };
    await expect(new PlaywrightScanner(store).scan({ url: `http://127.0.0.1:${port}/`, viewport: DESKTOP, wcagTags: tags }, hooks)).rejects.toBeInstanceOf(ToolError);
    expect(seen).toContain(`${live.origin}/index.html`);
  });

  it.each([
    ['a meta refresh', (to: string) => `<!doctype html><meta http-equiv="refresh" content="0;url=${to}"><title>x</title>`],
    ['a script that sets location', (to: string) => `<!doctype html><title>x</title><script>setTimeout(function(){location.href=${JSON.stringify(to)}},50)</script>`],
  ])('asks the hook before %s leaves the allowed origin, and the scan fails', async (_name, html) => {
    const { live, store } = await world();
    const target = `${live.origin}/index.html`;
    const page: Server = createServer((_q, r) => r.writeHead(200, { 'content-type': 'text/html' }).end(html(target)));
    await new Promise<void>((ok) => page.listen(0, '127.0.0.1', ok));
    servers.push({ close: () => new Promise((ok) => page.close(() => ok())) });
    const origin = `http://127.0.0.1:${(page.address() as { port: number }).port}`;
    const seen: string[] = [];
    const hooks: ScanHooks = {
      checkNavigation: (_f, to) => (seen.push(to), to.startsWith(origin) ? { allowed: true } : { allowed: false, code: 'REDIRECT_NOT_ALLOW_LISTED', message: 'off the list' }),
    };
    await expect(new PlaywrightScanner(store).scan({ url: `${origin}/`, viewport: DESKTOP, wcagTags: tags }, hooks)).rejects.toBeInstanceOf(ToolError);
    expect(seen).toContain(target);
  });

  it('re-scans the sandbox branch: the fix resolves the violation and the layout holds', async () => {
    const { live, store, sandbox, editor } = await world();
    const url = `${live.origin}/index.html`;
    const baseline = await new PlaywrightScanner(store).scan({ url, viewport: DESKTOP, wcagTags: tags }, allowAll(live.origin));
    const target = baseline.violations.find((v) => v.ruleId === 'image-alt')!;
    const applied = await editor.apply({ sandboxId: 'sbx_1', branch: sandbox.branch, summary: 'alt', edits: [{ path: 'index.html', ...FIX }] });
    const after = await new PlaywrightRescanner(sandbox, store).rescan({
      sandboxId: 'sbx_1', branch: sandbox.branch, commit: applied.commit, pageUrl: url, viewport: DESKTOP, wcagTags: tags,
      baselineScreenshot: baseline.screenshot, changedTargets: [target.target],
    });
    expect(after.violations.map((v) => v.key)).not.toContain(target.key);
    expect(after.layout.diffRatioOutsideChanged).toBeLessThan(0.001);
    expect(after.layout.horizontalOverflowIntroduced).toBe(false);
  });

  it('measures a layout change outside the changed node, and horizontal overflow', async () => {
    const { live, store, sandbox, editor } = await world();
    const url = `${live.origin}/index.html`;
    const baseline = await new PlaywrightScanner(store).scan({ url, viewport: DESKTOP, wcagTags: tags }, allowAll(live.origin));
    const applied = await editor.apply({
      sandboxId: 'sbx_1', branch: sandbox.branch, summary: 'breaks layout',
      edits: [
        { path: 'index.html', ...FIX },
        { path: 'index.html', find: '<p>Hello</p>', replace: '<p style="margin-top:300px;width:3000px">Hello</p>' },
      ],
    });
    const after = await new PlaywrightRescanner(sandbox, store).rescan({
      sandboxId: 'sbx_1', branch: sandbox.branch, commit: applied.commit, pageUrl: url, viewport: DESKTOP, wcagTags: tags,
      baselineScreenshot: baseline.screenshot, changedTargets: [],
    });
    expect(after.layout.diffRatioOutsideChanged).toBeGreaterThan(0.01);
    expect(after.layout.horizontalOverflowIntroduced).toBe(true);
  });

  // A-4 (2026-12-20): a whole-page rule (html-has-lang, document-title) names html or body. Their box is the page's
  // content, so masking it hid layout changes inside the content; only the area outside it was compared.
  it.each([[['html']], [['body']], [['html > body']]])('does not mask a whole-page target %j: a layout change is still measured (A-4)', async (target) => {
    const { live, store, sandbox, editor } = await world();
    const url = `${live.origin}/index.html`;
    const baseline = await new PlaywrightScanner(store).scan({ url, viewport: DESKTOP, wcagTags: tags }, allowAll(live.origin));
    const applied = await editor.apply({
      sandboxId: 'sbx_1', branch: sandbox.branch, summary: 'lang plus a layout break',
      edits: [
        { path: 'index.html', find: '<html lang="en">', replace: '<html lang="en-US">' },
        { path: 'index.html', find: '<p>Hello</p>', replace: '<div style="height:200px;background:#000"></div><p>Hello</p>' },
      ],
    });
    const after = await new PlaywrightRescanner(sandbox, store).rescan({
      sandboxId: 'sbx_1', branch: sandbox.branch, commit: applied.commit, pageUrl: url, viewport: DESKTOP, wcagTags: tags,
      baselineScreenshot: baseline.screenshot, changedTargets: [target],
    });
    expect(after.layout.diffRatioOutsideChanged).toBeGreaterThan(0.005); // the default maxLayoutDiffRatio
  });

  it('a whole-page target whose fix changes nothing visible stays under the layout threshold (A-4)', async () => {
    const { live, store, sandbox, editor } = await world();
    const url = `${live.origin}/index.html`;
    const baseline = await new PlaywrightScanner(store).scan({ url, viewport: DESKTOP, wcagTags: tags }, allowAll(live.origin));
    const applied = await editor.apply({ sandboxId: 'sbx_1', branch: sandbox.branch, summary: 'title', edits: [{ path: 'index.html', find: '<title>Acme</title>', replace: '<title>Acme home</title>' }] });
    const after = await new PlaywrightRescanner(sandbox, store).rescan({
      sandboxId: 'sbx_1', branch: sandbox.branch, commit: applied.commit, pageUrl: url, viewport: DESKTOP, wcagTags: tags,
      baselineScreenshot: baseline.screenshot, changedTargets: [['html']],
    });
    // Unmasked, this fixture measures 0.0015625 with no visible edit: exactly the 40x40 logo, blank in the baseline and drawn
    // in the re-scan, because allowAll() has no allowsRequest and the baseline scan refuses the logo. Well under 0.005.
    expect(after.layout.diffRatioOutsideChanged).toBeLessThan(0.005);
  });

  it('refuses to re-scan a commit the sandbox is not at', async () => {
    const { live, store, sandbox } = await world();
    const baseline = await new PlaywrightScanner(store).scan({ url: `${live.origin}/index.html`, viewport: DESKTOP, wcagTags: tags }, allowAll(live.origin));
    await expect(
      new PlaywrightRescanner(sandbox, store).rescan({
        sandboxId: 'sbx_1', branch: sandbox.branch, commit: 'deadbeef', pageUrl: `${live.origin}/index.html`, viewport: DESKTOP, wcagTags: tags,
        baselineScreenshot: baseline.screenshot, changedTargets: [],
      }),
    ).rejects.toMatchObject({ code: 'SANDBOX_SERVER_FAILED' });
  });

  it('runs the whole loop on real adapters with a scripted model: scan, fix, re-scan, gate, PR (fake opener)', async () => {
    const { live, store, sandbox, editor } = await world();
    const clock = new FakeClock();
    const ledger = new FileLedger({ path: `${tempDir('ledger')}/ledger.jsonl`, clock });
    const script: AgentScript = {
      act: (input) => ({ kind: 'tool_call', call: { tool: 'edit', args: { sandboxId: input.sandboxId, branch: input.workingBranch, summary: 'Add alt text', edits: [{ path: 'index.html', ...FIX }] } } }),
    };
    const prOpener = new FakePrOpener();
    const config = makeConfig({
      targets: [{ url: `${live.origin}/index.html`, viewports: [DESKTOP] }],
      allowList: [{ origin: live.origin }],
      wcagTags: tags,
    });
    const result = await runLoop(
      {
        tools: { scanner: new PlaywrightScanner(store), editor, rescanner: new PlaywrightRescanner(sandbox, store), prOpener },
        agent: new ScriptedAgent(script), gate: new FakeGate(clock), ledger, clock, ids: new FakeIds(), sandboxId: 'sbx_1',
      },
      config,
    );
    expect(result.stop.kind).toBe('clean_rescan');
    expect(result.gate).toBe('approved');
    expect(result.verifiedFixes).toBe(1);
    expect(prOpener.calls[0]!.diff).toContain('alt="Acme logo"');
    expect((await ledger.readAll()).map((e) => e.type)).toContain('pr_opened');
  });
});
