/**
 * Opt-in (needs Chromium and A11YPROOF_ADAPTER_BROWSER=1): what a scanned page is allowed to reach.
 *
 * Remediation A1 (docs/DECISIONS.md ADR-0013). Everything here talks only to servers on 127.0.0.1 that
 * the test starts. A "probe" server stands in for a private service the page must not be able to touch:
 * it records every request and every WebSocket upgrade it receives, and the tests assert on those counts.
 */
import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http';
import { afterAll, describe, expect, it } from 'vitest';
import { ArtifactStore } from '../../src/adapters/artifact-store';
import { closeBrowser } from '../../src/adapters/browser-common';
import { provisionSandbox } from '../../src/adapters/git-sandbox';
import { PlaywrightRescanner } from '../../src/adapters/playwright-rescanner';
import { PlaywrightScanner } from '../../src/adapters/playwright-scanner';
import { serveDirectory } from '../../src/adapters/static-server';
import { ToolError } from '../../src/errors';
import { createPermissionPolicy } from '../../src/policy';
import type { ScanHooks } from '../../src/types';
import { DESKTOP, makeConfig } from '../support/builders';
import { BROWSER_TESTS, makeRepo, tempDir } from './helpers';

const tags = ['wcag2a', 'wcag2aa'];
const closers: (() => Promise<void>)[] = [];
afterAll(async () => {
  for (const c of closers) await c();
  await closeBrowser();
});

interface Recording {
  readonly origin: string;
  readonly hits: string[];
  upgrades: number;
}

function listen(server: Server): Promise<string> {
  return new Promise((ok) => {
    server.listen(0, '127.0.0.1', () => {
      closers.push(() => new Promise((done) => server.close(() => done())));
      ok(`http://127.0.0.1:${(server.address() as { port: number }).port}`);
    });
  });
}

/** A server that answers everything with a tiny page and counts what reached it. */
type Route = { type: string; body: string } | { redirectTo: string };

async function recorder(routes: Record<string, Route> = {}): Promise<Recording> {
  const rec: Recording = { origin: '', hits: [], upgrades: 0 };
  const server = createServer((q: IncomingMessage, r: ServerResponse) => {
    const path = new URL(q.url ?? '/', 'http://x').pathname;
    rec.hits.push(path);
    const hit = routes[path];
    if (hit && 'redirectTo' in hit) {
      r.writeHead(302, { location: hit.redirectTo }).end();
      return;
    }
    r.writeHead(200, { 'content-type': hit?.type ?? 'text/html' }).end(hit?.body ?? '<!doctype html><title>probe</title><p>probe</p>');
  });
  server.on('upgrade', (_q, socket) => {
    rec.upgrades += 1;
    socket.destroy();
  });
  (rec as { origin: string }).origin = await listen(server);
  return rec;
}

const page = (body: string, head = ''): { type: string; body: string } => ({
  type: 'text/html',
  body: `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Fixture</title>${head}</head><body><main><h1>Fixture</h1><p>Hello</p>${body}</main></body></html>`,
});

/**
 * Allows navigation only to the given origin, and remembers what it was asked about. `allowsRequest` answers
 * what the guard's does: whether the allow-list covers a URL. Default: the whole origin. Pass a prefix to model
 * an allow-list rule that has a `pathPrefix`.
 */
function hooksFor(origin: string, prefix?: string): { hooks: ScanHooks; asked: string[] } {
  const asked: string[] = [];
  const covered = (to: string): boolean => {
    if (!(to.startsWith(origin + '/') || to === origin)) return false;
    if (prefix === undefined) return true;
    const path = new URL(to).pathname;
    return path === prefix || path.startsWith(prefix + '/');
  };
  return {
    asked,
    hooks: {
      checkNavigation: (_f, to) => (asked.push(to), covered(to) ? { allowed: true } : { allowed: false, code: 'REDIRECT_NOT_ALLOW_LISTED', message: 'off the list' }),
      allowsRequest: covered,
    },
  };
}

/** Hooks built from the real permission policy, so the path-prefix matcher under test is the shipped one. */
function policyHooks(origin: string, pathPrefix: string): { hooks: ScanHooks; asked: string[] } {
  const policy = createPermissionPolicy(makeConfig({ allowList: [{ origin, pathPrefix }] }));
  const asked: string[] = [];
  return {
    asked,
    hooks: {
      checkNavigation: (f, to) => (asked.push(to), policy.checkNavigation(f, to)),
      allowsRequest: (to) => policy.checkNavigation('', to).allowed,
    },
  };
}

const settle = () => new Promise((r) => setTimeout(r, 700));

describe.skipIf(!BROWSER_TESTS)('the scanner: what a page may reach', () => {
  const scan = (url: string, hooks: ScanHooks) => new PlaywrightScanner(new ArtifactStore(tempDir('iso-art'))).scan({ url, viewport: DESKTOP, wcagTags: tags }, hooks);

  it('loads the page’s own stylesheet and image when the page itself is on an allow-listed private origin', async () => {
    const site = await recorder({
      '/index.html': page('<img src="/logo.svg" width="10" height="10" alt="x">', '<link rel="stylesheet" href="/site.css">'),
      '/site.css': { type: 'text/css', body: 'h1{color:#c00;font-size:64px}' },
      '/logo.svg': { type: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>' },
    });
    await scan(`${site.origin}/index.html`, hooksFor(site.origin).hooks);
    expect(site.hits).toContain('/site.css');
    expect(site.hits).toContain('/logo.svg');
  });

  it('lets a page on an allow-listed private origin with a path prefix load its assets inside the prefix, and no others (review finding R-02)', async () => {
    const site = await recorder({
      '/demo/index.html': page('<img src="/demo/inside.svg" width="8" height="8" alt="x"><img src="/secret/outside.svg" width="8" height="8" alt="y"><img src="/demo-evil/look-alike.svg" width="8" height="8" alt="z">', '<link rel="stylesheet" href="/demo/site.css">'),
      '/demo/site.css': { type: 'text/css', body: 'h1{color:#c00}' },
      '/demo/inside.svg': { type: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>' },
    });
    await scan(`${site.origin}/demo/index.html`, hooksFor(site.origin, '/demo').hooks);
    await settle();
    expect(site.hits).toContain('/demo/site.css');
    expect(site.hits).toContain('/demo/inside.svg');
    expect(site.hits).not.toContain('/secret/outside.svg');
    expect(site.hits).not.toContain('/demo-evil/look-alike.svg');
  });

  it('does not let the page read another path of its own private origin with fetch (review finding R-02)', async () => {
    const site = await recorder({
      '/demo/index.html': page(`<script>fetch('/secret/data.json').then(function(r){return r.text()}).catch(function(){});fetch('/demo/ok.json').catch(function(){})</script>`),
      '/secret/data.json': { type: 'application/json', body: '{"secret":true}' },
      '/demo/ok.json': { type: 'application/json', body: '{}' },
    });
    await scan(`${site.origin}/demo/index.html`, hooksFor(site.origin, '/demo').hooks);
    await settle();
    expect(site.hits).toContain('/demo/ok.json');
    expect(site.hits).not.toContain('/secret/data.json');
  });

  it('never contacts another private origin for an image, script or stylesheet', async () => {
    const probe = await recorder();
    const site = await recorder({
      '/index.html': page(`<img src="${probe.origin}/pixel.png" alt="x"><script src="${probe.origin}/lib.js"></script>`, `<link rel="stylesheet" href="${probe.origin}/x.css">`),
    });
    await scan(`${site.origin}/index.html`, hooksFor(site.origin).hooks);
    await settle();
    expect(probe.hits).toEqual([]);
  });

  it('judges an iframe by the allow-list: another origin is refused, never loaded, and the scan fails', async () => {
    const probe = await recorder();
    const site = await recorder({ '/index.html': page(`<iframe title="other" src="${probe.origin}/frame.html"></iframe>`) });
    const { hooks, asked } = hooksFor(site.origin);
    await expect(scan(`${site.origin}/index.html`, hooks)).rejects.toBeInstanceOf(ToolError);
    expect(asked).toContain(`${probe.origin}/frame.html`);
    await settle();
    expect(probe.hits).toEqual([]);
  });

  it('scans an iframe of the same allow-listed origin', async () => {
    const site = await recorder({
      '/index.html': page('<iframe title="inner" src="/inner.html"></iframe>'),
      '/inner.html': page('<p>inner</p>'),
    });
    await scan(`${site.origin}/index.html`, hooksFor(site.origin).hooks);
    expect(site.hits).toContain('/inner.html');
  });

  it('resolves a public-looking host name before the page may request it, and refuses one that points at a private address', async () => {
    const asked: string[] = [];
    const site = await recorder({ '/index.html': page('<img src="http://assets.rebind-fixture.test/pixel.png" alt="x">') });
    const resolve = async (host: string): Promise<string[]> => (asked.push(host), ['10.0.0.9']);
    await new PlaywrightScanner(new ArtifactStore(tempDir('iso-art')), { resolve }).scan(
      { url: `${site.origin}/index.html`, viewport: DESKTOP, wcagTags: tags },
      hooksFor(site.origin).hooks,
    );
    expect(asked).toContain('assets.rebind-fixture.test');
  });

  it('does not let a page reach another directory through an encoded separator, with the shipped matcher (automated review finding 2)', async () => {
    const site = await recorder({
      '/demo/index.html': page(`<img src="/demo/..%2fsecret/outside.svg" width="8" height="8" alt="x"><script>fetch('/demo/..%5csecret/data.json').catch(function(){});fetch('/demo/..;/secret/data.json').catch(function(){});fetch('/demo/inside.json').catch(function(){})</script>`),
      '/demo/inside.json': { type: 'application/json', body: '{}' },
    });
    await scan(`${site.origin}/demo/index.html`, policyHooks(site.origin, '/demo').hooks);
    await settle();
    expect(site.hits).toContain('/demo/inside.json'); // an ordinary asset in the prefix still loads
    expect(site.hits.filter((h) => /secret/.test(h))).toEqual([]); // none of the three disguised paths was requested
  });

  describe('redirects on navigations are judged at every hop, not only the first (found while fixing review finding 1)', () => {
    it('refuses a two-hop redirect whose second hop leaves the allow-list, and never contacts that origin', async () => {
      const probe = await recorder();
      const site = await recorder({ '/one': { redirectTo: '/two' }, '/two': { redirectTo: `${probe.origin}/leak` } });
      const { hooks, asked } = hooksFor(site.origin);
      await expect(scan(`${site.origin}/one`, hooks)).rejects.toBeInstanceOf(ToolError);
      await settle();
      expect(asked).toContain(`${probe.origin}/leak`); // the hook was asked about the second hop's target
      expect(probe.hits).toEqual([]); // and it was never requested
    });

    it('follows a two-hop redirect inside the allowed origin, scans the page it ends on and reports the whole chain', async () => {
      const site = await recorder({ '/one': { redirectTo: '/two' }, '/two': { redirectTo: '/final.html' }, '/final.html': page('<p>the end</p>') });
      const result = await scan(`${site.origin}/one`, hooksFor(site.origin).hooks);
      expect(result.finalUrl).toBe(`${site.origin}/final.html`);
      expect(result.redirectChain).toEqual([`${site.origin}/one`, `${site.origin}/two`, `${site.origin}/final.html`]);
    });

    it('gives up on a redirect loop instead of following it for ever', async () => {
      const site = await recorder({ '/loop': { redirectTo: '/loop' } });
      await expect(scan(`${site.origin}/loop`, hooksFor(site.origin).hooks)).rejects.toBeInstanceOf(ToolError);
    });

    it('refuses an iframe whose address redirects twice to another origin, without contacting it', async () => {
      const probe = await recorder();
      const site = await recorder({
        '/index.html': page('<iframe title="f" src="/frame"></iframe>'),
        '/frame': { redirectTo: '/frame2' },
        '/frame2': { redirectTo: `${probe.origin}/leak` },
      });
      await scan(`${site.origin}/index.html`, hooksFor(site.origin).hooks).catch(() => undefined);
      await settle();
      expect(probe.hits).toEqual([]);
    });
  });

  describe('redirects on subresources are judged at every hop (automated review finding 1)', () => {
    it('does not follow a redirect from an allowed asset to another private origin', async () => {
      const probe = await recorder();
      const site = await recorder({ '/demo/hop.svg': { redirectTo: `${probe.origin}/pixel.svg` } });
      site.hits.length = 0;
      const html = page('<img src="/demo/hop.svg" width="8" height="8" alt="x">');
      const withPage = await recorder({ '/demo/index.html': html, '/demo/hop.svg': { redirectTo: `${probe.origin}/pixel.svg` } });
      await scan(`${withPage.origin}/demo/index.html`, hooksFor(withPage.origin, '/demo').hooks);
      await settle();
      expect(withPage.hits).toContain('/demo/hop.svg'); // the allowed first hop was requested
      expect(probe.hits).toEqual([]); // the redirect target was never contacted
    });

    it('follows a redirect that stays inside the allowed prefix', async () => {
      const site = await recorder({
        '/demo/index.html': page('', '<link rel="stylesheet" href="/demo/old.css">'),
        '/demo/old.css': { redirectTo: '/demo/new.css' },
        '/demo/new.css': { type: 'text/css', body: 'h1{color:#c00}' },
      });
      await scan(`${site.origin}/demo/index.html`, hooksFor(site.origin, '/demo').hooks);
      await settle();
      expect(site.hits).toContain('/demo/new.css');
    });

    it('does not follow a redirect from inside the prefix to a path outside it on the same origin', async () => {
      const site = await recorder({
        '/demo/index.html': page('<img src="/demo/jump.svg" width="8" height="8" alt="x">'),
        '/demo/jump.svg': { redirectTo: '/secret/outside.svg' },
        '/secret/outside.svg': { type: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg"/>' },
      });
      await scan(`${site.origin}/demo/index.html`, hooksFor(site.origin, '/demo').hooks);
      await settle();
      expect(site.hits).not.toContain('/secret/outside.svg');
    });

    it('judges every hop of a chain: the first hop is allowed, the second leaves the allow-list', async () => {
      const probe = await recorder();
      const site = await recorder({
        '/demo/index.html': page('<img src="/demo/one.svg" width="8" height="8" alt="x">'),
        '/demo/one.svg': { redirectTo: '/demo/two.svg' },
        '/demo/two.svg': { redirectTo: `${probe.origin}/pixel.svg` },
      });
      await scan(`${site.origin}/demo/index.html`, hooksFor(site.origin, '/demo').hooks);
      await settle();
      expect(site.hits).toContain('/demo/two.svg');
      expect(probe.hits).toEqual([]);
    });

    it('does not follow a redirect that a script fetch is given, either', async () => {
      const probe = await recorder();
      const site = await recorder({
        '/demo/index.html': page(`<script>fetch('/demo/api').catch(function(){})</script>`),
        '/demo/api': { redirectTo: `${probe.origin}/data.json` },
      });
      await scan(`${site.origin}/demo/index.html`, hooksFor(site.origin, '/demo').hooks);
      await settle();
      expect(probe.hits).toEqual([]);
    });

    it('does not serve another origin under the page’s own address: a same-origin request redirected cross-origin is refused', async () => {
      // A second origin the run may load (it is allow-listed and the page frames it), holding data the page's
      // script must not be able to read: its responses carry no CORS header.
      const other = await recorder({
        '/frame.html': page(''),
        '/data.json': { type: 'application/json', body: '"cross-origin-secret"' },
      });
      // The iframe's onload runs before the page's load event, and synchronous XHR finishes inside it, so the
      // attempt is over before the scan ends. It reports what it read, or that the read was refused.
      const attempt =
        "try{var x=new XMLHttpRequest();x.open('GET','/api',false);x.send();var r=new XMLHttpRequest();r.open('GET','/report/'+encodeURIComponent(x.responseText),false);r.send()}" +
        "catch(e){var f=new XMLHttpRequest();f.open('GET','/report/refused',false);f.send()}";
      const site = await recorder({
        '/index.html': page(`<iframe title="other" src="${other.origin}/frame.html" onload="${attempt}"></iframe>`),
        '/api': { redirectTo: `${other.origin}/data.json` },
      });
      const covered = (to: string) => [site.origin, other.origin].some((o) => to === o || to.startsWith(o + '/'));
      const hooks: ScanHooks = {
        checkNavigation: (_f, to) => (covered(to) ? { allowed: true } : { allowed: false, code: 'REDIRECT_NOT_ALLOW_LISTED', message: 'off the list' }),
        allowsRequest: covered,
      };
      await scan(`${site.origin}/index.html`, hooks);
      await settle();
      expect(other.hits).toContain('/frame.html'); // the second origin really was allowed
      expect(site.hits.filter((h) => h.includes('cross-origin-secret'))).toEqual([]);
      expect(other.hits).not.toContain('/data.json');
      expect(site.hits).toContain('/report/refused');
    });
  });

  it('does not let a popup reach another origin', async () => {
    const probe = await recorder();
    const site = await recorder({ '/index.html': page(`<script>window.open(${JSON.stringify(probe.origin + '/popup')})</script>`) });
    await scan(`${site.origin}/index.html`, hooksFor(site.origin).hooks).catch(() => undefined);
    await settle();
    expect(probe.hits).toEqual([]);
  });

  it('does not let a page open a WebSocket', async () => {
    const probe = await recorder();
    const site = await recorder({ '/index.html': page(`<script>new WebSocket(${JSON.stringify(probe.origin.replace('http', 'ws') + '/socket')})</script>`) });
    await scan(`${site.origin}/index.html`, hooksFor(site.origin).hooks);
    await settle();
    expect(probe.upgrades).toBe(0);
  });

  it('does not let a page open a WebSocket back to its own origin either', async () => {
    const site = await recorder({ '/index.html': page(`<script>new WebSocket(location.origin.replace('http', 'ws') + '/socket')</script>`) });
    await scan(`${site.origin}/index.html`, hooksFor(site.origin).hooks);
    await settle();
    expect(site.upgrades).toBe(0);
  });
});

describe.skipIf(!BROWSER_TESTS)('the re-scanner: the sandbox page can reach only the sandbox server', () => {
  it('lets no popup, WebSocket or other-origin request out of a re-scan', async () => {
    const probe = await recorder();
    const hostile = page(
      `<script>window.open(${JSON.stringify(probe.origin + '/popup')});new WebSocket(${JSON.stringify(probe.origin.replace('http', 'ws') + '/socket')});fetch(${JSON.stringify(probe.origin + '/fetch')},{mode:'no-cors'})</script>`,
    ).body;
    const source = makeRepo({ 'index.html': hostile });
    const live = await serveDirectory(source);
    closers.push(() => live.close());
    const store = new ArtifactStore(tempDir('iso-art'));
    const sandbox = await provisionSandbox({ source, baseBranch: 'main', runId: 'run_0001', sandboxId: 'sbx_1', branchPrefix: 'a11yproof/', root: tempDir('iso-sbx') });
    const url = `${live.origin}/index.html`;
    const baseline = await new PlaywrightScanner(store).scan({ url, viewport: DESKTOP, wcagTags: tags }, hooksFor(live.origin).hooks);
    await settle();
    probe.hits.length = 0;
    probe.upgrades = 0;

    await new PlaywrightRescanner(sandbox, store).rescan({
      sandboxId: 'sbx_1', branch: sandbox.branch, commit: sandbox.baseCommit, pageUrl: url, viewport: DESKTOP, wcagTags: tags,
      baselineScreenshot: baseline.screenshot, changedTargets: [],
    });
    await settle();
    expect(probe.hits).toEqual([]);
    expect(probe.upgrades).toBe(0);
  });
});
