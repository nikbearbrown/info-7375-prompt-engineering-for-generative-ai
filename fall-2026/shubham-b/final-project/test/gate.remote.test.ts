import { describe, expect, it } from 'vitest';
import { RemoteHumanGate, assertLoopbackUrl } from '../src/adapters/remote-gate';
import { makePackage } from './support/gate';
import { FakeClock } from './support/fakes';
import { makeApproval } from './support/builders';

const TOKEN = 't'.repeat(40);

function setup(script: (url: string, init: RequestInit) => Response | Error) {
  const clock = new FakeClock();
  const calls: { url: string; method: string; auth: string | null }[] = [];
  const notices: string[] = [];
  const f = (async (url: URL | string, init: RequestInit) => {
    calls.push({ url: String(url), method: init.method ?? 'GET', auth: new Headers(init.headers).get('authorization') });
    const r = script(String(url), init);
    if (r instanceof Error) throw r;
    return r;
  }) as unknown as typeof fetch;
  const gate = new RemoteHumanGate({
    gateUrl: 'http://127.0.0.1:4173',
    submitToken: TOKEN,
    clock,
    fetch: f,
    pollMs: 1000,
    sleep: async (ms) => clock.advance(ms),
    onNotice: (m) => notices.push(m),
  });
  return { gate, calls, notices, clock };
}

const json = (status: number, v: unknown) => new Response(JSON.stringify(v), { status });

describe('RemoteHumanGate (the agent side of the gate)', () => {
  it('sends the package with the submit token, polls, and returns the signed decision untouched', async () => {
    const decision = makeApproval();
    let polls = 0;
    const t = setup((url) => (url.endsWith('/api/proposals') ? json(201, { proposalId: 'proposal_0001' }) : ++polls < 3 ? json(200, { status: 'pending' }) : json(200, { status: 'decided', decision })));
    const r = await t.gate.review(makePackage(), { timeoutMs: 60_000 });
    expect(r).toEqual({ kind: 'decision', decision });
    expect(t.calls[0]).toMatchObject({ method: 'POST', url: 'http://127.0.0.1:4173/api/proposals', auth: `Bearer ${TOKEN}` });
    expect(t.calls.slice(1).every((c) => c.url === 'http://127.0.0.1:4173/api/proposals/proposal_0001/decision' && c.method === 'GET')).toBe(true);
  });

  it('nobody answers: timeout, which is never an approval', async () => {
    const t = setup((url) => (url.endsWith('/api/proposals') ? json(201, {}) : json(200, { status: 'pending' })));
    expect(await t.gate.review(makePackage(), { timeoutMs: 5_000 })).toEqual({ kind: 'timeout' });
  });

  it('the gate is down or refuses the package: timeout, not an exception, not an approval', async () => {
    expect(await setup(() => new Error('ECONNREFUSED')).gate.review(makePackage(), { timeoutMs: 5_000 })).toEqual({ kind: 'timeout' });
    const refused = setup(() => json(400, { error: 'x' }));
    expect(await refused.gate.review(makePackage(), { timeoutMs: 5_000 })).toEqual({ kind: 'timeout' });
    expect(refused.notices[0]).toContain('HTTP 400');
    const garbage = setup((url) => (url.endsWith('/api/proposals') ? json(201, {}) : json(200, { status: 'decided' })));
    expect(await garbage.gate.review(makePackage(), { timeoutMs: 3_000 })).toEqual({ kind: 'timeout' });
  });

  it('only talks to loopback, and needs a long token', () => {
    for (const bad of ['https://127.0.0.1:4173', 'http://example.com', 'http://127.0.0.1.evil.test', 'http://0.0.0.0:4173', 'file:///x']) {
      expect(() => assertLoopbackUrl(bad)).toThrow();
    }
    expect(() => assertLoopbackUrl('http://localhost:4173')).not.toThrow();
    const clock = new FakeClock();
    expect(() => new RemoteHumanGate({ gateUrl: 'http://127.0.0.1:1', submitToken: 'short', clock })).toThrow(/32 characters/);
  });

  it('has no way to sign: no key, no sign method', () => {
    const t = setup(() => json(200, {}));
    expect(Object.getOwnPropertyNames(Object.getPrototypeOf(t.gate)).filter((n) => /sign|key/i.test(n))).toEqual([]);
  });
});
