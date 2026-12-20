/**
 * Which network destinations a scanned page may reach (remediation A1, docs/DECISIONS.md ADR-0013).
 *
 * Pure logic, no browser. Two questions, answered separately:
 *  - Is this address or name private, internal or otherwise not a public destination?
 *  - May a request from the scanned page go to this URL?
 *
 * What this does NOT do: it does not make DNS safe. A name is looked up here, and the browser looks it up
 * again when it connects. A server that answers differently the second time (DNS rebinding) is not caught.
 * Closing that needs control over where the browser's traffic can go (an egress proxy, a network
 * namespace, a container), which is outside this code. See CONTRACT.md section 8 and ADR-0013.
 */

import { promises as dns } from 'node:dns';
import { BlockList, isIP } from 'node:net';

export type NetworkDecision = { readonly allowed: true } | { readonly allowed: false; readonly reason: string };
export type Resolver = (host: string) => Promise<readonly string[]>;

const NOT_PUBLIC_V4 = new BlockList();
for (const [net, prefix] of [
  ['0.0.0.0', 8], // "this network"
  ['10.0.0.0', 8],
  ['100.64.0.0', 10], // carrier-grade NAT
  ['127.0.0.0', 8], // loopback
  ['169.254.0.0', 16], // link-local, including cloud metadata (169.254.169.254)
  ['172.16.0.0', 12],
  ['192.0.0.0', 24], // IETF protocol assignments
  ['192.168.0.0', 16],
  ['198.18.0.0', 15], // benchmarking
  ['224.0.0.0', 4], // multicast
  ['240.0.0.0', 4], // reserved, and 255.255.255.255
] as const) NOT_PUBLIC_V4.addSubnet(net, prefix, 'ipv4');

const NOT_PUBLIC_V6 = new BlockList();
for (const [net, prefix] of [
  ['::', 128], // unspecified
  ['::1', 128], // loopback
  ['fc00::', 7], // unique local
  ['fe80::', 10], // link-local: fe80 to febf, not only "fe80:"
  ['ff00::', 8], // multicast
  ['64:ff9b:1::', 48], // local-use NAT64
  ['100::', 64], // discard-only
  ['2001::', 32], // Teredo
  ['2001:db8::', 32], // documentation
] as const) NOT_PUBLIC_V6.addSubnet(net, prefix, 'ipv6');

/** Parses an IPv6 literal into 8 groups of 16 bits, or null. Accepts "::" and an embedded dotted IPv4 tail. */
function parseIPv6(text: string): number[] | null {
  let s = text;
  const dotted = /(\d+\.\d+\.\d+\.\d+)$/.exec(s);
  if (dotted) {
    const o = dotted[1]!.split('.').map(Number);
    if (o.some((n) => n > 255)) return null;
    s = s.slice(0, -dotted[1]!.length) + ((o[0]! << 8) | o[1]!).toString(16) + ':' + ((o[2]! << 8) | o[3]!).toString(16);
  }
  const halves = s.split('::');
  if (halves.length > 2) return null;
  const head = halves[0] ? halves[0].split(':') : [];
  const tail = halves.length === 2 && halves[1] ? halves[1].split(':') : [];
  const missing = 8 - head.length - tail.length;
  if ((halves.length === 1 && missing !== 0) || missing < 0) return null;
  const groups = [...head, ...Array<string>(halves.length === 2 ? missing : 0).fill('0'), ...tail].map((g) => parseInt(g, 16));
  return groups.length === 8 && groups.every((g) => Number.isInteger(g) && g >= 0 && g <= 0xffff) ? groups : null;
}

const v4Text = (hi: number, lo: number): string => `${hi >> 8}.${hi & 255}.${lo >> 8}.${lo & 255}`;

/** True for any address that is not an ordinary public destination. Text that is not an IP literal is false. */
export function isPrivateAddress(address: string): boolean {
  const ip = address.replace(/^\[|\]$/g, '').replace(/%.*$/, '').toLowerCase();
  const family = isIP(ip);
  if (family === 4) return NOT_PUBLIC_V4.check(ip, 'ipv4');
  if (family !== 6) return false;
  const g = parseIPv6(ip);
  if (g === null) return true; // an IPv6 literal we cannot read is not trusted
  const [a, b, c, d, e, f, hi, lo] = g as [number, number, number, number, number, number, number, number];
  const zeros5 = a === 0 && b === 0 && c === 0 && d === 0 && e === 0;
  // An IPv4 address carried inside an IPv6 one is judged as that IPv4 address.
  if (zeros5 && f === 0xffff) return NOT_PUBLIC_V4.check(v4Text(hi, lo), 'ipv4'); // ::ffff:a.b.c.d (mapped)
  if (zeros5 && f === 0 && (hi !== 0 || lo > 1)) return NOT_PUBLIC_V4.check(v4Text(hi, lo), 'ipv4'); // ::a.b.c.d (deprecated)
  if (a === 0x64 && b === 0xff9b && c === 0 && d === 0 && e === 0 && f === 0) return NOT_PUBLIC_V4.check(v4Text(hi, lo), 'ipv4'); // 64:ff9b::/96 NAT64
  if (a === 0x2002) return NOT_PUBLIC_V4.check(v4Text(b, c), 'ipv4'); // 2002::/16 6to4
  return NOT_PUBLIC_V6.check(ip, 'ipv6');
}

const INTERNAL_SUFFIXES = ['localhost', 'local', 'localdomain', 'internal', 'home.arpa'];

/**
 * True for a host that names this machine, the local network or a private address.
 * Works on what a URL parser gives (`new URL(x).hostname`), which has already turned decimal, hex, octal and
 * short IPv4 spellings into dotted form. It does not resolve DNS.
 */
export function isPrivateHostname(name: string): boolean {
  const h = name.trim().replace(/^\[|\]$/g, '').toLowerCase().replace(/\.+$/, '');
  if (h === '') return true;
  if (isIP(h) !== 0) return isPrivateAddress(h);
  if (!h.includes('.')) return true; // one label only resolves through a local search domain
  return INTERNAL_SUFFIXES.some((s) => h === s || h.endsWith('.' + s));
}

/** Looks names up through the operating system, once per name per resolver. */
export function systemResolver(): Resolver {
  const cache = new Map<string, Promise<readonly string[]>>();
  return (host) => {
    let hit = cache.get(host);
    if (!hit) {
      hit = dns.lookup(host, { all: true, verbatim: true }).then((rs) => rs.map((r) => r.address));
      cache.set(host, hit);
    }
    return hit;
  };
}

/**
 * Decides one request made by the scanned page (anything that is not a top-level navigation).
 * `allowedOrigins` holds the origins the run is allowed to scan (the page's own origin, and each redirect or
 * frame target the allow-list accepted).
 *
 * A request to one of those origins is allowed even when the origin is a private address, because the owner put
 * it on the list, **but only for URLs the allow-list actually covers** (review finding R-02): the allow-list
 * rule's path prefix applies, so a page in `/demo` cannot read `/secret/` on the same private origin.
 * `withinAllowList` answers that, using the real matcher (origin, normalised path, prefix on a segment boundary).
 * Without it, or if it throws, the exception is not granted (fail closed). For a public allow-listed origin the
 * prefix is not applied to the page's own assets: they are public, so a page could load them from any browser,
 * and narrowing them would only make the baseline screenshot differ from the re-scan.
 *
 * Every other private destination is refused.
 */
export async function decideSubresource(
  url: string,
  allowedOrigins: ReadonlySet<string>,
  resolve?: Resolver,
  withinAllowList?: (url: string) => boolean,
): Promise<NetworkDecision> {
  const no = (reason: string): NetworkDecision => ({ allowed: false, reason });
  let u: URL;
  try {
    u = new URL(url);
  } catch {
    return no('the request address cannot be read');
  }
  if (u.protocol === 'data:' || u.protocol === 'blob:' || u.protocol === 'about:') return { allowed: true };
  if (u.protocol === 'ws:' || u.protocol === 'wss:') return no('WebSocket connections are not allowed');
  if (u.protocol !== 'http:' && u.protocol !== 'https:') return no(`the scheme ${u.protocol} is not allowed`);
  const isPrivate = isPrivateHostname(u.hostname);
  if (allowedOrigins.has(u.origin)) {
    if (!isPrivate) return { allowed: true };
    let covered = false;
    try {
      covered = withinAllowList !== undefined && withinAllowList(url) === true;
    } catch {
      covered = false;
    }
    return covered ? { allowed: true } : no('the request is on a private allow-listed origin but outside the allow-list (origin and path prefix)');
  }
  if (isPrivate) return no('the request goes to a private or internal address');
  if (isIP(u.hostname.replace(/^\[|\]$/g, '')) !== 0) return { allowed: true }; // a public literal, already classified
  if (resolve) {
    let addresses: readonly string[];
    try {
      addresses = await resolve(u.hostname);
    } catch {
      return no('the host name could not be resolved');
    }
    if (addresses.length === 0) return no('the host name did not resolve to any address');
    if (addresses.some(isPrivateAddress)) return no('the host name resolves to a private address (checked once, at this moment)');
  }
  return { allowed: true };
}
