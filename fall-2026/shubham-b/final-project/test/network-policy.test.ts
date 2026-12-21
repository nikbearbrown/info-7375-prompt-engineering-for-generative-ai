/**
 * Browser network rules (remediation A1, docs/DECISIONS.md ADR-0013).
 *
 * Pure logic only: no browser, no network, no DNS. These cases are the address spellings and host
 * names found to slip through the first `isPrivateHost` (see docs/PREMORTEM.md, section "Remediation").
 * Hosts that came through `new URL()` are used wherever a browser would have normalised the text first.
 */
import { describe, expect, it } from 'vitest';
import { decideSubresource, isPrivateAddress, isPrivateHostname } from '../src/adapters/network-policy';
import { createPermissionPolicy } from '../src/policy';
import { makeConfig } from './support/builders';

const hostOf = (url: string): string => new URL(url).hostname;

describe('isPrivateAddress: literal IPv4 and IPv6 addresses', () => {
  it.each([
    '127.0.0.1', '127.255.255.255', '10.0.0.1', '172.16.0.1', '172.31.255.255', '192.168.1.1', '169.254.169.254', '0.0.0.0',
    '100.64.0.1', '100.127.255.255', // carrier-grade NAT, 100.64.0.0/10
    '198.18.0.1', '198.19.255.255', // benchmarking, 198.18.0.0/15
    '192.0.0.1', // IETF protocol assignments, 192.0.0.0/24
    '224.0.0.1', '255.255.255.255', // multicast and broadcast are never public destinations
  ])('treats IPv4 %s as not public', (ip) => {
    expect(isPrivateAddress(ip)).toBe(true);
  });

  it.each(['93.184.216.34', '8.8.8.8', '100.63.255.255', '100.128.0.1', '198.17.255.255', '198.20.0.1', '172.15.255.255', '172.32.0.1', '192.169.0.1'])(
    'treats IPv4 %s as public (just outside a private range)',
    (ip) => {
      expect(isPrivateAddress(ip)).toBe(false);
    },
  );

  it.each([
    '::1', '::', 'fe80::1', 'febf::1', 'fe90::1', 'fea0::1', // the whole of fe80::/10, not only "fe80:"
    'fc00::1', 'fd12::1', // unique local fc00::/7
    '::ffff:7f00:1', '::ffff:a9fe:a9fe', '::ffff:a00:1', '::ffff:127.0.0.1', // IPv4-mapped loopback, metadata, 10/8
    '64:ff9b::7f00:1', // NAT64 wrapping 127.0.0.1
    '2002:7f00:1::', '2002:a00:1::', // 6to4 wrapping 127.0.0.1 and 10.0.0.1
    'ff02::1', // multicast
  ])('treats IPv6 %s as not public', (ip) => {
    expect(isPrivateAddress(ip)).toBe(true);
  });

  it.each(['2606:4700:4700::1111', '::ffff:5db8:d822', '2002:5db8:d822::', '64:ff9b::5db8:d822'])('treats IPv6 %s as public', (ip) => {
    expect(isPrivateAddress(ip)).toBe(false);
  });

  it('treats text that is not an address as unclassifiable (not private)', () => {
    expect(isPrivateAddress('example.com')).toBe(false);
  });
});

describe('isPrivateHostname: what a request URL can name', () => {
  it.each([
    'localhost', 'LOCALHOST', 'localhost.', 'foo.localhost', 'foo.localhost.',
    'metadata.google.internal', 'svc.cluster.internal', 'printer.local', 'host.localdomain',
    'intranet', // a single label only resolves through a local search domain
  ])('treats the name %s as internal', (name) => {
    expect(isPrivateHostname(name)).toBe(true);
  });

  it.each([
    ['decimal IPv4', 'http://2130706433/'],
    ['hex and short IPv4', 'http://0x7f.1/'],
    ['octal IPv4', 'http://0177.0.0.1/'],
    ['short IPv4', 'http://127.1/'],
    ['IPv4-mapped loopback', 'http://[::ffff:127.0.0.1]/'],
    ['IPv4-mapped metadata', 'http://[::ffff:169.254.169.254]/'],
    ['NAT64 loopback', 'http://[64:ff9b::7f00:1]/'],
    ['6to4 loopback', 'http://[2002:7f00:1::]/'],
    ['link-local febf', 'http://[febf::1]/'],
    ['trailing-dot localhost', 'http://localhost./'],
    ['GCP metadata name', 'http://metadata.google.internal/'],
    ['carrier-grade NAT', 'http://100.64.0.1/'],
  ])('blocks %s once the URL parser has normalised it', (_label, url) => {
    expect(isPrivateHostname(hostOf(url))).toBe(true);
  });

  it.each(['example.com', 'fcbarcelona.com', 'fdic.gov', 'fd.example.org', 'www.localhost-tools.com', '93.184.216.34', 'cdn.example.co.uk'])(
    'does not block the ordinary public name %s (the old "fc" and "fd" prefix test did)',
    (name) => {
      expect(isPrivateHostname(name)).toBe(false);
    },
  );
});

describe('decideSubresource: which requests a scanned page may make', () => {
  const page = new Set(['http://127.0.0.1:4173']);
  const resolverTo = (...addresses: string[]) => async () => addresses;

  it('lets a page load its own assets even when its origin is a private address, as far as the allow-list covers them', async () => {
    const allowAll = () => true;
    expect(await decideSubresource('http://127.0.0.1:4173/style.css', page, undefined, allowAll)).toEqual({ allowed: true });
    expect(await decideSubresource('http://127.0.0.1:4173/img/logo.svg?v=2', page, undefined, allowAll)).toEqual({ allowed: true });
  });

  it('refuses another private origin, including another port on the same host and another spelling of it', async () => {
    for (const url of ['http://127.0.0.1:9999/x', 'http://localhost:4173/x', 'http://[::1]:4173/x', 'http://10.0.0.5/x', 'http://169.254.169.254/latest/meta-data/']) {
      expect((await decideSubresource(url, page)).allowed, url).toBe(false);
    }
  });

  it('does not let the scanned origin stand in for a different scanned origin', async () => {
    expect((await decideSubresource('http://127.0.0.1:4173/x', new Set(['http://127.0.0.1:5000']))).allowed).toBe(false);
  });

  it('allows an ordinary public host when no resolver is given', async () => {
    expect(await decideSubresource('https://cdn.example.com/lib.js', page)).toEqual({ allowed: true });
  });

  it('refuses a public-looking name that resolves to a private address, and says it checked DNS only at this moment', async () => {
    const d = await decideSubresource('https://assets.evil.example/x.png', page, resolverTo('127.0.0.1'));
    expect(d.allowed).toBe(false);
    if (!d.allowed) expect(d.reason).toMatch(/resolve/i);
  });

  it('refuses when any one of several resolved addresses is private', async () => {
    expect((await decideSubresource('https://a.example/x', page, resolverTo('93.184.216.34', '10.0.0.9'))).allowed).toBe(false);
    expect((await decideSubresource('https://a.example/x', page, resolverTo('93.184.216.34', '::ffff:7f00:1'))).allowed).toBe(false);
  });

  it('allows a name whose addresses are all public', async () => {
    expect(await decideSubresource('https://a.example/x', page, resolverTo('93.184.216.34', '2606:4700:4700::1111'))).toEqual({ allowed: true });
  });

  it('refuses when the name cannot be resolved or resolves to nothing (fail closed)', async () => {
    const boom = async (): Promise<string[]> => {
      throw new Error('ENOTFOUND');
    };
    expect((await decideSubresource('https://a.example/x', page, boom)).allowed).toBe(false);
    expect((await decideSubresource('https://a.example/x', page, resolverTo())).allowed).toBe(false);
  });

  it('does not call the resolver for the page’s own origin or for a literal address', async () => {
    let calls = 0;
    const counting = async (): Promise<string[]> => {
      calls += 1;
      return ['93.184.216.34'];
    };
    await decideSubresource('http://127.0.0.1:4173/a.css', page, counting);
    await decideSubresource('http://10.0.0.5/a.css', page, counting);
    await decideSubresource('https://8.8.8.8/a.css', page, counting);
    expect(calls).toBe(0);
  });

  it('refuses schemes that reach the local disk or other protocols, and keeps data:, blob: and about:', async () => {
    for (const url of ['file:///etc/passwd', 'ftp://example.com/x', 'chrome://settings', 'javascript:alert(1)', 'not a url', '']) {
      expect((await decideSubresource(url, page)).allowed, url).toBe(false);
    }
    for (const url of ['data:text/plain,hi', 'about:blank', 'blob:http://127.0.0.1:4173/6d5c0e2e']) {
      expect((await decideSubresource(url, page)).allowed, url).toBe(true);
    }
  });
});

describe('decideSubresource: the allow-list path prefix still applies to a private origin\'s own assets (review finding R-02)', () => {
  const ORIGIN = 'http://127.0.0.1:4173';
  const page = new Set([ORIGIN]);
  /** The real allow-list matcher, as the guard hands it to the scanner. */
  const within = (pathPrefix?: string) => {
    const policy = createPermissionPolicy(makeConfig({ allowList: [{ origin: ORIGIN, ...(pathPrefix ? { pathPrefix } : {}) }] }));
    return (url: string): boolean => policy.checkNavigation('', url).allowed;
  };
  const decide = (url: string, prefix = '/demo') => decideSubresource(url, page, undefined, within(prefix));

  it.each([
    `${ORIGIN}/demo`,
    `${ORIGIN}/demo/`,
    `${ORIGIN}/demo/site.css`,
    `${ORIGIN}/demo/img/logo.svg`,
  ])('allows %s, inside the allowed prefix', async (url) => {
    expect(await decide(url)).toEqual({ allowed: true });
  });

  it.each([
    `${ORIGIN}/demo/a/b/c/d/e/deeply/nested/style.css`,
    `${ORIGIN}/demo/a%20b/file.css`,
  ])('allows the nested path %s', async (url) => {
    expect(await decide(url)).toEqual({ allowed: true });
  });

  it.each([
    [`${ORIGIN}/`, 'the root'],
    [`${ORIGIN}/secret/data.json`, 'another directory'],
    [`${ORIGIN}/admin`, 'another page'],
    [`${ORIGIN}/index.html`, 'the origin\'s own index'],
    [`${ORIGIN}/api/internal?path=/demo/`, 'a path whose query string merely mentions the prefix'],
    [`${ORIGIN}/other#/demo/`, 'a path whose fragment merely mentions the prefix'],
  ])('refuses %s (%s), outside the allowed prefix', async (url) => {
    const d = await decide(url);
    expect(d.allowed).toBe(false);
    if (!d.allowed) expect(d.reason).toMatch(/allow-list/i);
  });

  it.each([
    [`${ORIGIN}/demonstration/x.css`, 'a longer word that starts with the prefix'],
    [`${ORIGIN}/demo-evil/x.css`, 'a sibling directory with a similar name'],
    [`${ORIGIN}/demo_old/x.css`, 'another sibling'],
    [`${ORIGIN}/demos/x.css`, 'a plural'],
    [`${ORIGIN}/DEMO/x.css`, 'a different letter case'],
    [`${ORIGIN}/x/demo/x.css`, 'the prefix in the middle of the path'],
    [`${ORIGIN}//demo/x.css`, 'a doubled slash before the prefix'],
  ])('refuses %s (%s), a look-alike of the prefix', async (url) => {
    expect((await decide(url)).allowed).toBe(false);
  });

  it.each([
    [`${ORIGIN}/demo/../secret/data.json`, 'a dot-segment climbing out of the prefix'],
    [`${ORIGIN}/demo/%2e%2e/secret/data.json`, 'an encoded dot-segment'],
    [`${ORIGIN}/demo/%2E%2E/secret/data.json`, 'an upper-case encoded dot-segment'],
    [`${ORIGIN}/demo/./../secret/data.json`, 'mixed dot-segments'],
  ])('refuses %s (%s), because URL normalisation turns it into a path outside the prefix', async (url) => {
    expect((await decide(url)).allowed).toBe(false);
  });

  it.each([
    [`${ORIGIN}/demo/site.css?v=2&x=/secret/`, 'a query string'],
    [`${ORIGIN}/demo/site.css#/secret/`, 'a fragment'],
    [`${ORIGIN}/demo/./site.css`, 'a dot-segment that stays inside'],
    [`${ORIGIN}/demo/a/../site.css`, 'a dot-segment that returns inside'],
  ])('allows %s (%s): only the normalised path decides', async (url) => {
    expect(await decide(url)).toEqual({ allowed: true });
  });

  it.each([
    [`${ORIGIN}/demo/..%2fsecret/data.json`, 'an encoded slash'],
    [`${ORIGIN}/demo/..%5csecret/data.json`, 'an encoded backslash'],
    [`${ORIGIN}/demo/..;/secret/data.json`, 'a path parameter'],
    [`${ORIGIN}/demo/%252e%252e/secret/data.json`, 'a double-encoded dot-segment'],
    [`${ORIGIN}/demo/a%00b.css`, 'an encoded NUL'],
  ])('refuses %s (%s): the prefix cannot be trusted when the path hides a separator', async (url) => {
    expect((await decide(url)).allowed).toBe(false);
  });

  it('applies a prefix that already ends with a slash the same way', async () => {
    expect(await decide(`${ORIGIN}/demo/x.css`, '/demo/')).toEqual({ allowed: true });
    expect(await decide(`${ORIGIN}/demo-evil/x.css`, '/demo/')).toMatchObject({ allowed: false });
  });

  it('lets the whole origin through when the allow-list rule has no prefix', async () => {
    expect(await decideSubresource(`${ORIGIN}/anything/at/all.css`, page, undefined, within(undefined))).toEqual({ allowed: true });
  });

  it('fails closed: a private allow-listed origin gets no exception when the caller gives no allow-list check', async () => {
    const d = await decideSubresource(`${ORIGIN}/demo/site.css`, page);
    expect(d.allowed).toBe(false);
    if (!d.allowed) expect(d.reason).toMatch(/allow-list/i);
  });

  it('fails closed when the allow-list check throws', async () => {
    const boom = () => {
      throw new Error('matcher blew up');
    };
    expect((await decideSubresource(`${ORIGIN}/demo/site.css`, page, undefined, boom)).allowed).toBe(false);
  });

  it('asks the allow-list check only about private same-origin requests', async () => {
    const asked: string[] = [];
    const spy = (u: string) => (asked.push(u), true);
    await decideSubresource(`${ORIGIN}/demo/a.css`, page, undefined, spy); // private, allow-listed origin: asked
    await decideSubresource('https://cdn.example.com/lib.js', page, undefined, spy); // public, other origin: not asked
    await decideSubresource('http://10.0.0.5/x', page, undefined, spy); // private, other origin: refused without asking
    expect(asked).toEqual([`${ORIGIN}/demo/a.css`]);
  });

  it('does not change what happens to other origins, schemes or public hosts', async () => {
    const allowNone = () => false;
    expect((await decideSubresource('http://127.0.0.1:9999/x', page, undefined, () => true)).allowed).toBe(false); // another private origin
    expect((await decideSubresource('http://localhost:4173/x', page, undefined, () => true)).allowed).toBe(false); // another spelling of it
    expect(await decideSubresource('https://cdn.example.com/lib.js', page, undefined, allowNone)).toEqual({ allowed: true }); // public host, no exception needed
    expect(await decideSubresource('data:text/plain,hi', page, undefined, allowNone)).toEqual({ allowed: true });
    expect((await decideSubresource('ws://127.0.0.1:4173/s', page, undefined, () => true)).allowed).toBe(false);
  });

  it('leaves a public allow-listed origin alone: its own assets are public, so the prefix does not narrow them', async () => {
    const publicPage = new Set(['https://docs.example.com']);
    expect(await decideSubresource('https://docs.example.com/static/app.css', publicPage, undefined, () => false)).toEqual({ allowed: true });
  });
});
