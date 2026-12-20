/**
 * Permission policy, scanner side (docs/CONTRACT.md section 3.1).
 * The allow-list is exact-origin, default-deny, and re-checked on every redirect.
 */
import { describe, expect, it } from 'vitest';
import { createPermissionPolicy } from '../src/policy';
import { DESKTOP, makeConfig } from './support/builders';

const config = makeConfig({
  allowList: [
    { origin: 'https://example.com' },
    { origin: 'https://docs.example.org:8443', pathPrefix: '/guide/' },
  ],
});
const policy = () => createPermissionPolicy(config);
const scanReq = (url: string) => ({ url, viewport: DESKTOP, wcagTags: ['wcag2a'] });

describe('scanner allow-list: what is allowed', () => {
  it.each([
    'https://example.com/',
    'https://example.com/a/b?x=1#frag',
    'https://EXAMPLE.com/Mixed/Case',
    'https://docs.example.org:8443/guide/intro',
  ])('allows %s', (url) => {
    expect(policy().checkScan(scanReq(url))).toEqual({ allowed: true });
  });
});

describe('scanner allow-list: denied by default', () => {
  it.each([
    ['other host', 'https://evil.test/'],
    ['subdomain of an allowed host', 'https://docs.example.com/'],
    ['allowed host as a prefix of another', 'https://example.com.evil.test/'],
    ['allowed host in the path', 'https://evil.test/@example.com'],
    ['allowed host as userinfo of another host', 'https://example.com@evil.test/'],
    ['port mismatch', 'https://example.com:8443/'],
    ['trailing-dot host', 'https://example.com./'],
    ['http when the rule says https', 'http://example.com/'],
    ['path outside the rule prefix', 'https://docs.example.org:8443/admin'],
    ['prefix without the trailing slash', 'https://docs.example.org:8443/guidebook'],
    ['dot-dot escape from the prefix', 'https://docs.example.org:8443/guide/../admin'],
    ['encoded dot-dot escape from the prefix', 'https://docs.example.org:8443/guide/%2e%2e/admin'],
    ['homograph host (Cyrillic a)', 'https://ex\u0430mple.com/'],
    ['cloud metadata address', 'http://169.254.169.254/latest/meta-data/'],
    ['localhost', 'http://localhost:3000/'],
    ['loopback IPv4', 'http://127.0.0.1/'],
    ['loopback IPv6', 'http://[::1]/'],
  ])('denies %s', (_name, url) => {
    expect(policy().checkScan(scanReq(url))).toMatchObject({ allowed: false, code: 'URL_NOT_ALLOW_LISTED' });
  });

  it.each([
    'file:///etc/passwd',
    'javascript:alert(1)',
    'data:text/html,<script>alert(1)</script>',
    'ftp://example.com/',
    'chrome://settings',
    'about:blank',
  ])('denies the non-web scheme in %s', (url) => {
    expect(policy().checkScan(scanReq(url))).toMatchObject({ allowed: false, code: 'URL_SCHEME_NOT_ALLOWED' });
  });

  it.each(['', 'not a url', 'https://', '//example.com/', 'https://exa mple.com/', 'https://user:pass@example.com/'])(
    'denies the malformed or credential-bearing URL %j',
    (url) => {
      expect(policy().checkScan(scanReq(url))).toMatchObject({ allowed: false, code: 'URL_MALFORMED' });
    },
  );

  it('explains every denial in words and never throws', () => {
    const d = policy().checkScan(scanReq('https://evil.test/'));
    expect(d.allowed).toBe(false);
    if (!d.allowed) expect(d.message.length).toBeGreaterThan(10);
  });
});

describe('scanner allow-list: redirects and navigations are re-checked', () => {
  it('allows a hop that stays on the allow-list', () => {
    expect(policy().checkNavigation('https://example.com/', 'https://example.com/login')).toEqual({ allowed: true });
  });

  it.each([
    'https://evil.test/',
    'http://example.com/',
    'javascript:void(0)',
    'file:///etc/passwd',
    'data:text/html,hi',
    'not a url',
  ])('denies a hop from an allowed page to %s', (to) => {
    expect(policy().checkNavigation('https://example.com/', to)).toMatchObject({
      allowed: false,
      code: 'REDIRECT_NOT_ALLOW_LISTED',
    });
  });
});

describe('the allow-list belongs to the config, not to anything a page can say', () => {
  it('returns the same answer however many times and in whatever order it is asked', () => {
    const p = policy();
    const first = p.checkScan(scanReq('https://evil.test/'));
    p.checkScan(scanReq('https://example.com/'));
    expect(p.checkScan(scanReq('https://evil.test/'))).toEqual(first);
  });

  it('is frozen: the returned policy cannot be widened at run time', () => {
    const p = policy();
    expect(Object.isFrozen(p)).toBe(true);
  });
});

describe('scanner allow-list: a path prefix cannot be trusted when the path hides a separator (automated review finding 2)', () => {
  // `new URL()` turns `%2e%2e` into a real dot-segment, but it leaves `%2f`, `%5c`, `%25` and `;` alone, and some
  // servers decode or interpret them. A path that carries any of them is refused when a path prefix is what
  // keeps the page inside its allowed directory.
  const prefixed = createPermissionPolicy(makeConfig({ allowList: [{ origin: 'https://docs.example.org:8443', pathPrefix: '/guide' }] }));
  const wholeOrigin = createPermissionPolicy(makeConfig({ allowList: [{ origin: 'https://example.com' }] }));
  const BASE = 'https://docs.example.org:8443';

  it.each([
    ['an encoded slash', '/guide/..%2fadmin'],
    ['an upper-case encoded slash', '/guide/..%2Fadmin'],
    ['an encoded backslash', '/guide/..%5cadmin'],
    ['an upper-case encoded backslash', '/guide/..%5Cadmin'],
    ['an encoded slash on its own', '/guide/a%2fb'],
    ['a path parameter that some servers treat as a dot-segment', '/guide/..;/admin'],
    ['a path parameter in the middle of a name', '/guide/a;jsessionid=1/b'],
    ['a double-encoded dot-segment', '/guide/%252e%252e/admin'],
    ['a double-encoded slash', '/guide/..%252fadmin'],
    ['an encoded dot next to an encoded slash', '/guide/%2e%2e%2fadmin'],
    ['an encoded dot on its own', '/guide/a%2eb'],
    ['an encoded NUL', '/guide/a%00b'],
    ['an encoded newline', '/guide/a%0ab'],
    ['an encoded carriage return', '/guide/a%0Db'],
    ['an encoded tab', '/guide/a%09b'],
    ['an encoded DEL', '/guide/a%7fb'],
  ])('refuses %s: %s', (_name, path) => {
    const d = prefixed.checkScan(scanReq(BASE + path));
    expect(d).toMatchObject({ allowed: false, code: 'URL_NOT_ALLOW_LISTED' });
    if (!d.allowed) expect(d.message).toMatch(/encoded|ambiguous|separator/i);
    expect(prefixed.checkNavigation('https://docs.example.org:8443/guide/', BASE + path)).toMatchObject({ allowed: false, code: 'REDIRECT_NOT_ALLOW_LISTED' });
    expect(prefixed.checkRescan({ sandboxId: 'sbx_1', branch: 'a11yproof/run_0001', commit: 'c', pageUrl: BASE + path, viewport: DESKTOP, wcagTags: ['wcag2a'], baselineScreenshot: { path: 'p', sha256: 'a'.repeat(64) }, changedTargets: [] }, { ...{ runId: 'run_0001', sandboxId: 'sbx_1', workingBranch: 'a11yproof/run_0001', repo: { owner: 'acme', name: 'site' }, baseBranch: 'main', now: new Date(), consumedNonces: new Set<string>(), trustedKeys: [] } }).allowed).toBe(false);
  });

  it.each([
    '/guide/a%20b.html',
    '/guide/caf%C3%A9.html',
    '/guide/a-b_c.d/e.html',
    '/guide/x.css?next=%2fadmin%2f&p=%252e',
    '/guide/x.css#section%2f2',
    '/guide/a%7Eb.html',
    '/guide',
    '/guide/',
  ])('still allows an ordinary path: %s', (path) => {
    expect(prefixed.checkScan(scanReq(BASE + path))).toEqual({ allowed: true });
  });

  it('only judges the path: the same characters in the query string or fragment are harmless', () => {
    expect(prefixed.checkScan(scanReq(`${BASE}/guide/x?a=%2f%5c%00;b#%2f`))).toEqual({ allowed: true });
  });

  it('does not apply when the allow-list rule has no path prefix: there is no directory boundary to protect', () => {
    for (const path of ['/a%2fb', '/..%2fadmin', '/a;b', '/a%5cb']) {
      expect(wholeOrigin.checkScan(scanReq('https://example.com' + path))).toEqual({ allowed: true });
    }
  });

  it('keeps the dot-segment behaviour that already existed: a real dot-segment is normalised away first', () => {
    expect(prefixed.checkScan(scanReq(`${BASE}/guide/../admin`))).toMatchObject({ allowed: false, code: 'URL_NOT_ALLOW_LISTED' });
    expect(prefixed.checkScan(scanReq(`${BASE}/guide/%2e%2e/admin`))).toMatchObject({ allowed: false, code: 'URL_NOT_ALLOW_LISTED' });
    expect(prefixed.checkScan(scanReq(`${BASE}/guide/./intro`))).toEqual({ allowed: true });
  });

  it('uses the whole-origin rule when two rules cover the same origin and one has no prefix', () => {
    const both = createPermissionPolicy(makeConfig({ allowList: [{ origin: BASE, pathPrefix: '/guide' }, { origin: BASE }] }));
    expect(both.checkScan(scanReq(BASE + '/guide/a%2fb'))).toEqual({ allowed: true });
  });
});
