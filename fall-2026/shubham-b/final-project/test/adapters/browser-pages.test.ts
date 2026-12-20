/**
 * Opt-in (needs Chromium and A11YPROOF_ADAPTER_BROWSER=1): pages that must never read as "clean".
 *
 * Remediation A3 (docs/DECISIONS.md ADR-0014). A blank or error page has no axe violations, so it would
 * count as a clean scan. Talks only to servers on 127.0.0.1 that the test starts.
 */
import { createServer, type Server } from 'node:http';
import { afterAll, describe, expect, it } from 'vitest';
import { ArtifactStore } from '../../src/adapters/artifact-store';
import { closeBrowser } from '../../src/adapters/browser-common';
import { GitSandboxEditor, provisionSandbox } from '../../src/adapters/git-sandbox';
import { PlaywrightRescanner } from '../../src/adapters/playwright-rescanner';
import { PlaywrightScanner } from '../../src/adapters/playwright-scanner';
import { serveDirectory } from '../../src/adapters/static-server';
import { ToolError } from '../../src/errors';
import type { ScanHooks } from '../../src/types';
import { DESKTOP } from '../support/builders';
import { BROWSER_TESTS, makeRepo, tempDir } from './helpers';

const tags = ['wcag2a', 'wcag2aa'];
const closers: (() => Promise<void>)[] = [];
afterAll(async () => {
  for (const c of closers) await c();
  await closeBrowser();
});

async function serve(status: number, type: string | null, body: string): Promise<string> {
  const server: Server = createServer((_q, r) => {
    r.writeHead(status, type ? { 'content-type': type } : {}).end(body);
  });
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok));
  closers.push(() => new Promise((done) => server.close(() => done())));
  return `http://127.0.0.1:${(server.address() as { port: number }).port}`;
}

const allow = (origin: string): ScanHooks => ({
  checkNavigation: (_f, to) => (to.startsWith(origin) ? { allowed: true } : { allowed: false, code: 'REDIRECT_NOT_ALLOW_LISTED', message: 'off the list' }),
});
const scan = (origin: string) => new PlaywrightScanner(new ArtifactStore(tempDir('pg-art'))).scan({ url: `${origin}/`, viewport: DESKTOP, wcagTags: tags }, allow(origin));
const HTML = 'text/html; charset=utf-8';

describe.skipIf(!BROWSER_TESTS)('the scanner refuses pages that have nothing to scan', () => {
  it.each([
    ['an empty HTML document', 200, HTML, '<!doctype html><html><body></body></html>'],
    ['a zero-byte 200 response', 200, HTML, ''],
    ['a body whose only text is hidden', 200, HTML, '<!doctype html><html lang="en"><head><title>x</title></head><body><p style="display:none">gone</p></body></html>'],
    ['an empty 204 response', 204, HTML, ''],
    ['JSON served on the page URL', 200, 'application/json', '{"ok":true}'],
    ['plain text served on the page URL', 200, 'text/plain', 'Not Found'],
    ['a 404 page with real markup', 404, HTML, '<!doctype html><html lang="en"><head><title>404</title></head><body><h1>Not found</h1></body></html>'],
  ])('%s is a tool failure, never a clean scan', async (_name, status, type, body) => {
    const origin = await serve(status, type, body);
    await expect(scan(origin)).rejects.toMatchObject({ code: 'NAVIGATION_FAILED' });
  });

  it('still scans a normal page, an image-only page, and a page that draws its content with a script', async () => {
    const normal = await serve(200, HTML, '<!doctype html><html lang="en"><head><title>x</title></head><body><main><h1>Hi</h1></main></body></html>');
    expect((await scan(normal)).violations).toBeDefined();
    const image = await serve(200, HTML, '<!doctype html><html lang="en"><head><title>x</title></head><body><img alt="a dot" width="8" height="8" src="data:image/gif;base64,R0lGODlhAQABAAAAACw="></body></html>');
    expect((await scan(image)).violations).toBeDefined();
    const scripted = await serve(200, HTML, '<!doctype html><html lang="en"><head><title>x</title></head><body><script>document.body.innerHTML="<main><h1>Drawn</h1></main>"</script></body></html>');
    expect((await scan(scripted)).violations).toBeDefined();
  });
});

describe.skipIf(!BROWSER_TESTS)('the re-scanner refuses a sandbox page that a fix emptied', () => {
  it('fails the re-scan instead of reporting an empty page as clean', async () => {
    const PAGE = '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Acme</title></head>\n<body><main><h1>Acme</h1><p>Hello</p></main></body></html>\n';
    const source = makeRepo({ 'index.html': PAGE });
    const live = await serveDirectory(source);
    closers.push(() => live.close());
    const store = new ArtifactStore(tempDir('pg-art'));
    const sandbox = await provisionSandbox({ source, baseBranch: 'main', runId: 'run_0001', sandboxId: 'sbx_1', branchPrefix: 'a11yproof/', root: tempDir('pg-sbx') });
    const url = `${live.origin}/index.html`;
    const baseline = await new PlaywrightScanner(store).scan({ url, viewport: DESKTOP, wcagTags: tags }, allow(live.origin));
    const applied = await new GitSandboxEditor(sandbox).apply({
      sandboxId: 'sbx_1', branch: sandbox.branch, summary: 'empties the page',
      edits: [{ path: 'index.html', find: '<main><h1>Acme</h1><p>Hello</p></main>', replace: '' }],
    });
    const result = new PlaywrightRescanner(sandbox, store).rescan({
      sandboxId: 'sbx_1', branch: sandbox.branch, commit: applied.commit, pageUrl: url, viewport: DESKTOP, wcagTags: tags,
      baselineScreenshot: baseline.screenshot, changedTargets: [],
    });
    await expect(result).rejects.toBeInstanceOf(ToolError);
    await expect(result).rejects.toMatchObject({ code: 'NAVIGATION_FAILED' });
  });
});
