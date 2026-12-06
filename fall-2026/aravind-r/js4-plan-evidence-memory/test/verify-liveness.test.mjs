// Liveness check: a separate single-posting fetch per id, through the policy session. fetch is a
// STUB here; no request leaves the machine. Status rule: PLAN.md Revision 1.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { checkLiveness } from '../src/verify/liveness.mjs';
import { createNetSession } from '../src/policy.mjs';
import { checkEdge } from '../src/edges.mjs';

const BUDGET = { max_http_requests: 10, max_claude_calls: 0, wall_seconds: 60, liveness_max_per_board: 3, max_retries: 0 };
const GH = { id: 'gh-stripe', system: 'greenhouse', token: 'stripe' };
function stub(map) {
  const f = async url => {
    f.calls.push(url);
    const id = url.split('/').pop();
    const [status, body] = map[id] ?? [500, 'oops'];
    return { status, headers: new Headers(), text: async () => (typeof body === 'string' ? body : JSON.stringify(body)) };
  };
  f.calls = [];
  return f;
}
const session = (f, b = BUDGET) => createNetSession({ budget: b, deadline: 1e15, now: () => 1000, fetchImpl: f, sleep: async () => {}, setTimer: () => 0, clearTimer: () => {} });

test('200 with the same id = live; 404 = gone; 500 = unconfirmed; every record names the single-posting url', async () => {
  const f = stub({ 1: [200, { id: 1 }], 2: [404, { status: 404, error: 'Job not found' }], 3: [500, 'x'] });
  const recs = await checkLiveness({ session: session(f), board: GH, ids: ['1', '2', '3'], max: 3 });
  assert.deepEqual(recs.map(r => r.status), ['live', 'gone', 'unconfirmed']);
  assert.deepEqual(recs.map(r => r.http_status), [200, 404, 500]);
  assert.ok(recs.every(r => r.url === `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/${r.id}`));
  assert.equal(checkEdge('E_liveness', { toCheck: ['1', '2', '3'], liveness: recs, hosts: ['boards-api.greenhouse.io'] }).ok, true);
  assert.equal(f.calls.length, 3); // no retry of the 500
});

test('a 200 whose body is a different posting is unconfirmed, not live', async () => {
  const recs = await checkLiveness({ session: session(stub({ 1: [200, { id: 2 }] })), board: GH, ids: ['1'], max: 3 });
  assert.equal(recs[0].status, 'unconfirmed');
  assert.match(recs[0].reason, /id/);
});

test('ids past the per-board cap are unconfirmed and never fetched', async () => {
  const f = stub({ 1: [200, { id: 1 }], 2: [200, { id: 2 }] });
  const recs = await checkLiveness({ session: session(f), board: GH, ids: ['1', '2', '3', '4'], max: 2 });
  assert.deepEqual(recs.map(r => r.status), ['live', 'live', 'unconfirmed', 'unconfirmed']);
  assert.match(recs[2].reason, /liveness_max_per_board/);
  assert.equal(f.calls.length, 2);
});

test('the request budget running out makes the rest unconfirmed', async () => {
  const f = stub({ 1: [200, { id: 1 }], 2: [200, { id: 2 }] });
  const recs = await checkLiveness({ session: session(f, { ...BUDGET, max_http_requests: 1 }), board: GH, ids: ['1', '2'], max: 3 });
  assert.deepEqual(recs.map(r => r.status), ['live', 'unconfirmed']);
  assert.match(recs[1].reason, /budget/);
});

test('an id the policy refuses (bad format) is unconfirmed, never gone', async () => {
  const f = stub({});
  const recs = await checkLiveness({ session: session(f), board: GH, ids: ['007'], max: 3 });
  assert.equal(recs[0].status, 'unconfirmed');
  assert.match(recs[0].reason, /refused|invalid/);
  assert.equal(f.calls.length, 0);
});

test('Lever: 404 on /v0/postings/{token}/{id} = gone', async () => {
  const id = '0b1f6c3e-1111-4a2b-9c3d-000000000001';
  const recs = await checkLiveness({ session: session(stub({ [id]: [404, { ok: false }] })), board: { id: 'lv-spotify', system: 'lever', token: 'spotify' }, ids: [id], max: 1 });
  assert.equal(recs[0].status, 'gone');
  assert.equal(recs[0].url, `https://api.lever.co/v0/postings/spotify/${id}`);
});
