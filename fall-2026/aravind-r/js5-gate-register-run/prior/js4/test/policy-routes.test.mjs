// Fix 4a (PLAN.md Revision 1): single-posting routes, strict ids, and matching that tries every
// route for a host. URLs here are built for the test; nothing is sent.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { checkRequest, postingUrl, boardUrl } from '../src/policy.mjs';

const GET = url => checkRequest({ method: 'GET', url });
const UUID = '0b1f6c3e-1111-4a2b-9c3d-000000000001';

test('Greenhouse single-posting path is allowed and reported as a posting request', () => {
  const r = GET('https://boards-api.greenhouse.io/v1/boards/stripe/jobs/7306915');
  assert.equal(r.decision, 'allow', r.reason);
  assert.equal(r.kind, 'posting');
  assert.equal(r.system, 'greenhouse');
  assert.equal(r.token, 'stripe');
  assert.equal(r.id, '7306915');
});

test('Lever single-posting path is allowed and reported as a posting request', () => {
  const r = GET(`https://api.lever.co/v0/postings/spotify/${UUID}`);
  assert.equal(r.decision, 'allow', r.reason);
  assert.equal(r.kind, 'posting');
  assert.equal(r.id, UUID);
});

test('the listing paths are still allowed, as listings (second route for the same host does not shadow the first)', () => {
  const g = GET('https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true');
  assert.equal(g.decision, 'allow', g.reason);
  assert.equal(g.kind, 'listing');
  const l = GET('https://api.lever.co/v0/postings/spotify?mode=json');
  assert.equal(l.decision, 'allow', l.reason);
  assert.equal(l.kind, 'listing');
});

test('postingUrl builds an allowed URL and refuses a bad id', () => {
  assert.equal(GET(postingUrl('greenhouse', 'stripe', '42')).decision, 'allow');
  assert.equal(GET(postingUrl('lever', 'spotify', UUID)).decision, 'allow');
  assert.throws(() => postingUrl('greenhouse', 'stripe', '042'));
  assert.throws(() => postingUrl('lever', 'spotify', '42'));
  assert.equal(GET(boardUrl('greenhouse', 'stripe')).kind, 'listing');
});

for (const [why, url] of [
  ['extra segment after the id', 'https://boards-api.greenhouse.io/v1/boards/stripe/jobs/42/questions'],
  ['extra segment after a Lever id', `https://api.lever.co/v0/postings/spotify/${UUID}/apply`],
  ['Greenhouse id with a leading zero', 'https://boards-api.greenhouse.io/v1/boards/stripe/jobs/042'],
  ['Greenhouse id that is not digits', 'https://boards-api.greenhouse.io/v1/boards/stripe/jobs/abc'],
  ['Greenhouse id that is a UUID', `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/${UUID}`],
  ['Greenhouse id longer than a safe integer', 'https://boards-api.greenhouse.io/v1/boards/stripe/jobs/12345678901234567890'],
  ['Lever id that is a number', 'https://api.lever.co/v0/postings/spotify/12345'],
  ['Lever id in upper case', `https://api.lever.co/v0/postings/spotify/${UUID.toUpperCase()}`],
  ['dot-dot traversal', 'https://boards-api.greenhouse.io/v1/boards/stripe/jobs/../../jobs'],
  ['encoded traversal', 'https://boards-api.greenhouse.io/v1/boards/stripe/jobs/%2e%2e'],
  ['a query on a single-posting request', 'https://boards-api.greenhouse.io/v1/boards/stripe/jobs/42?questions=true'],
  ['a Lever apply path', `https://api.lever.co/v0/postings/spotify/${UUID}/apply?x=1`],
  ['another host', 'https://example.com/v1/boards/stripe/jobs/42'],
]) {
  test(`still denied: ${why}`, () => {
    const r = GET(url);
    assert.equal(r.decision, 'deny', `${url} was allowed`);
  });
}
