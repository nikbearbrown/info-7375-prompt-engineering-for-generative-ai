import { describe, expect, it } from 'vitest';
import { hashDiff, verifyApproval } from '../src/approval';
import { toTrustedKey } from '../src/gate/keys';
import { createGateHandler, csrfTokenFor, type EvidenceSource } from '../src/gate/http';
import { SAMPLE_DIFF, makeVerifyCtx } from './support/builders';
import { makeGate, makePackage } from './support/gate';

const SUBMIT = 's'.repeat(40);
const UI = 'u'.repeat(40);
const HOST = '127.0.0.1:4173';
const evidence: EvidenceSource = { verify: () => true, read: () => Buffer.from('PNGDATA') };

function setup() {
  const g = makeGate({ evidence: { verify: () => true } });
  const handle = createGateHandler({ service: g.service, evidence, submitToken: SUBMIT, uiToken: UI, allowedHosts: () => [HOST, 'localhost:4173'] });
  const call = (method: string, url: string, o: { headers?: Record<string, string>; body?: string } = {}) =>
    handle({ method, url, headers: { host: HOST, ...o.headers }, body: o.body ?? '' });
  const agent = { authorization: `Bearer ${SUBMIT}` };
  const person = { cookie: `a11yproof_gate=${UI}` };
  const submit = () => call('POST', '/api/proposals', { headers: agent, body: JSON.stringify(makePackage()) });
  const form = (o: Record<string, string>) => new URLSearchParams(o).toString();
  return { g, call, agent, person, submit, form };
}

describe('the gate http surface', () => {
  it('the whole happy path: agent submits, person views, person decides, agent picks up a verifiable approval', async () => {
    const { g, call, agent, person, submit, form } = setup();
    expect((await submit()).status).toBe(201);
    expect(JSON.parse(String((await call('GET', '/api/proposals/proposal_0001/decision', { headers: agent })).body))).toEqual({ status: 'pending' });

    const view = await call('GET', '/p/proposal_0001', { headers: person });
    expect(view.status).toBe(200);
    expect(String(view.body)).toContain(hashDiff(SAMPLE_DIFF));

    const res = await call('POST', '/p/proposal_0001/decide', {
      headers: { ...person, origin: `http://${HOST}` },
      body: form({ decision: 'approve', diffHash: hashDiff(SAMPLE_DIFF), csrf: csrfTokenFor(UI, 'proposal_0001') }),
    });
    expect(res.status).toBe(200);

    const polled = JSON.parse(String((await call('GET', '/api/proposals/proposal_0001/decision', { headers: agent })).body));
    expect(polled.status).toBe('decided');
    expect(verifyApproval(polled.decision, makeVerifyCtx({ trustedKeys: [toTrustedKey(g.key)], now: new Date(polled.decision.decidedAt) })).ok).toBe(true);
  });

  it('before the agent submits anything, the person sees nothing to decide: no review page, no buttons, nothing signed', async () => {
    const { g, call, person, form } = setup();
    const home = String((await call('GET', '/', { headers: person })).body);
    expect(home).toContain('nothing is waiting');
    expect(home).not.toMatch(/<form|<button/);
    expect((await call('GET', '/p/proposal_0001', { headers: person })).status).toBe(404);
    const res = await call('POST', '/p/proposal_0001/decide', {
      headers: { ...person, origin: `http://${HOST}` },
      body: form({ decision: 'refuse', diffHash: hashDiff(SAMPLE_DIFF), csrf: csrfTokenFor(UI, 'proposal_0001') }),
    });
    expect(res.status).toBe(404);
    expect(g.signer.signCalls).toBe(0);
  });

  it('a refusal made in the page is signed, is not an approval, and the agent picks it up', async () => {
    const { g, call, agent, person, submit, form } = setup();
    await submit();
    expect(String((await call('GET', '/', { headers: person })).body)).toContain('/p/proposal_0001');
    await call('GET', '/p/proposal_0001', { headers: person });
    const res = await call('POST', '/p/proposal_0001/decide', {
      headers: { ...person, origin: `http://${HOST}` },
      body: form({ decision: 'refuse', diffHash: hashDiff(SAMPLE_DIFF), csrf: csrfTokenFor(UI, 'proposal_0001') }),
    });
    expect(res.status).toBe(200);
    const polled = JSON.parse(String((await call('GET', '/api/proposals/proposal_0001/decision', { headers: agent })).body));
    expect(polled.decision).toMatchObject({ decision: 'refuse', diffHash: hashDiff(SAMPLE_DIFF) });
    const ctx = makeVerifyCtx({ trustedKeys: [toTrustedKey(g.key)], now: new Date(polled.decision.decidedAt) });
    expect(verifyApproval(polled.decision, ctx)).toMatchObject({ ok: false, reason: 'NOT_AN_APPROVAL' });
  });

  it('the agent cannot decide: the submit token does not open the person side', async () => {
    const { g, call, agent, submit, form } = setup();
    await submit();
    for (const [method, url] of [['GET', '/p/proposal_0001'], ['POST', '/p/proposal_0001/decide'], ['GET', '/'], ['GET', '/evidence/proposal_0001/before/0']] as const) {
      const r = await call(method, url, { headers: agent, body: form({ decision: 'approve', diffHash: hashDiff(SAMPLE_DIFF), csrf: csrfTokenFor(UI, 'proposal_0001') }) });
      expect(r.status).toBe(401);
    }
    expect(g.signer.signCalls).toBe(0);
  });

  it('the person token does not open the agent API', async () => {
    const { call, person } = setup();
    expect((await call('POST', '/api/proposals', { headers: { ...person }, body: JSON.stringify(makePackage()) })).status).toBe(401);
    expect((await call('GET', '/api/proposals/x/decision', { headers: person })).status).toBe(401);
  });

  it('a decision for a proposal that was never viewed is not signed', async () => {
    const { g, call, person, submit, form } = setup();
    await submit();
    const r = await call('POST', '/p/proposal_0001/decide', {
      headers: { ...person, origin: `http://${HOST}` },
      body: form({ decision: 'approve', diffHash: hashDiff(SAMPLE_DIFF), csrf: csrfTokenFor(UI, 'proposal_0001') }),
    });
    expect(r.status).toBe(400);
    expect(String(r.body)).toContain('NOT_DISPLAYED');
    expect(g.signer.signCalls).toBe(0);
  });

  it('a wrong CSRF token, a missing one, or a foreign Origin is refused and nothing is signed', async () => {
    const { g, call, person, submit, form } = setup();
    await submit();
    await call('GET', '/p/proposal_0001', { headers: person });
    const ok = { decision: 'approve', diffHash: hashDiff(SAMPLE_DIFF), csrf: csrfTokenFor(UI, 'proposal_0001') };
    const fromGate = { ...person, origin: `http://${HOST}` };
    const badCsrf = async (body: Record<string, string>) => {
      const r = await call('POST', '/p/proposal_0001/decide', { headers: fromGate, body: form(body) });
      expect(r.status).toBe(403);
      expect(String(r.body)).toContain('form token is not valid'); // refused by the CSRF check, not the origin check
    };
    await badCsrf({ ...ok, csrf: 'nope' });
    await badCsrf({ decision: 'approve', diffHash: ok.diffHash });
    await badCsrf({ ...ok, csrf: csrfTokenFor(UI, 'other') });
    // a valid CSRF token does not help a request whose Origin is foreign, null, unexpected or missing
    for (const origin of ['https://evil.test', 'null', 'http://127.0.0.1:9999', `https://${HOST}`, `http://${HOST}/`, undefined]) {
      const r = await call('POST', '/p/proposal_0001/decide', { headers: origin === undefined ? person : { ...person, origin }, body: form(ok) });
      expect(r.status).toBe(403);
      expect(String(r.body)).toContain('did not come from the gate page');
    }
    expect(g.signer.signCalls).toBe(0);
  });

  it('a wrong Host header (DNS rebinding) is refused before anything else', async () => {
    const { call, agent, person } = setup();
    for (const host of ['evil.test', '127.0.0.1:9999', 'localhost', '']) {
      const r = await call('GET', '/', { headers: { ...person, host } });
      expect(r.status).toBe(421);
    }
    expect((await call('GET', '/', { headers: { ...agent, host: 'evil.test' } })).status).toBe(421);
  });

  it('the link token signs the person in once, and a wrong token does not', async () => {
    const { call } = setup();
    const bad = await call('GET', `/?token=${'x'.repeat(40)}`);
    expect(bad.status).toBe(401);
    expect(bad.headers['set-cookie']).toBeUndefined();
    const good = await call('GET', `/?token=${UI}`);
    expect(good.status).toBe(200);
    expect(good.headers['set-cookie']).toMatch(/HttpOnly; SameSite=Strict/);
  });

  it('the review page, which holds the form, sends its origin with the form; every other page sends no referrer at all', async () => {
    const { call, person, submit } = setup();
    await submit();
    expect((await call('GET', '/p/proposal_0001', { headers: person })).headers['referrer-policy']).toBe('same-origin');
    for (const r of [await call('GET', '/', { headers: person }), await call('GET', `/?token=${UI}`, {}), await call('GET', '/nowhere', { headers: person })]) {
      expect(r.headers['referrer-policy']).toBe('no-referrer');
    }
  });

  it('sends security headers on every response', async () => {
    const { call, person } = setup();
    for (const r of [await call('GET', '/', { headers: person }), await call('GET', '/nowhere', { headers: person }), await call('GET', '/', {})]) {
      expect(r.headers['content-security-policy']).toContain("default-src 'none'");
      expect(r.headers['cache-control']).toBe('no-store');
      expect(r.headers['x-content-type-options']).toBe('nosniff');
    }
  });

  it('serves only evidence that belongs to the proposal and matches its hash', async () => {
    const g = makeGate({ evidence: { verify: (ref) => ref.path !== 'artifacts/after.png' } });
    const handle = createGateHandler({ service: g.service, evidence, submitToken: SUBMIT, uiToken: UI, allowedHosts: () => [HOST] });
    const get = (url: string) => handle({ method: 'GET', url, headers: { host: HOST, cookie: `a11yproof_gate=${UI}` }, body: '' });
    g.service.submit(makePackage());
    expect((await get('/evidence/proposal_0001/before/0')).status).toBe(200);
    expect((await get('/evidence/proposal_0001/after/0')).status).toBe(404); // hash does not match
    expect((await get('/evidence/proposal_0001/before/7')).status).toBe(404); // not in this proposal
    expect((await get('/evidence/nope/before/0')).status).toBe(404);
    expect((await get('/evidence/proposal_0001/../../etc/passwd')).status).toBe(404);
  });

  it('refuses a bad package from the agent without storing it, and unknown errors say nothing', async () => {
    const { call, agent, g } = setup();
    const r = await call('POST', '/api/proposals', { headers: agent, body: JSON.stringify({ ...makePackage(), diffHash: hashDiff('other\n') }) });
    expect(r.status).toBe(400);
    expect(g.service.pending()).toEqual([]);
    expect((await call('POST', '/api/proposals', { headers: agent, body: 'not json' })).status).toBe(400);
  });
});
