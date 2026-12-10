// Evidence on every edge (PLAN.md, "Evidence on the edges"): each predicate passes on a
// well-formed hand-off and fails, naming the reason, on a broken one. All data SYNTHETIC.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { PREDICATES, checkEdge } from '../src/edges.mjs';
import { canonicalJson, contentHash } from '../src/canonical.mjs';

const UUID1 = '0b1f6c3e-1111-4a2b-9c3d-000000000001';
const UUID2 = '0b1f6c3e-1111-4a2b-9c3d-000000000002';
const SHA = 'a'.repeat(64);
const prov = (o = {}) => ({ board: 'gh-a', url: 'https://boards-api.greenhouse.io/v1/boards/a/jobs?content=true', fetched_at: '2026-12-06T12:00:00.000Z', run_id: 'r1', method: 'api', source_file: 'evidence/runs/r1/raw/gh-a.json', ...o });
const fails = r => { assert.equal(r.ok, false); assert.ok(r.failures.length > 0); return r.failures.join(' | '); };
const passes = r => assert.deepEqual(r, { ok: true, failures: [] });

test('canonicalJson sorts keys at every depth; contentHash is its SHA-256', () => {
  assert.equal(canonicalJson({ b: 1, a: { d: [2, { z: 1, y: 2 }], c: null } }), '{"a":{"c":null,"d":[2,{"y":2,"z":1}]},"b":1}');
  assert.equal(contentHash({ x: 1 }), createHash('sha256').update('{"x":1}').digest('hex'));
});

test('every predicate named in the registry is a function', () => {
  for (const [name, fn] of Object.entries(PREDICATES)) assert.equal(typeof fn, 'function', name);
  assert.ok(Object.keys(PREDICATES).length >= 12);
});

test('checkEdge refuses an unknown predicate name instead of passing it', () => {
  fails(checkEdge('E_nope', {}));
});

// ---- E_config
const budget = { max_http_requests: 12, max_claude_calls: 6, wall_seconds: 120, liveness_max_per_board: 4, max_retries: 0 };
const permissions = { hosts: ['boards-api.greenhouse.io', 'api.lever.co'], write_roots: ['evidence/runs/', 'state/'], protected: ['budget.json'], claude_allowed: true };
const boards = [{ id: 'gh-a', system: 'greenhouse', token: 'a' }, { id: 'lv-b', system: 'lever', token: 'b' }];
test('E_config: budget integers in range, retries 0, every board host allowed', () => {
  passes(checkEdge('E_config', { budget, permissions, boards }));
  assert.match(fails(checkEdge('E_config', { budget: { ...budget, max_retries: 1 }, permissions, boards })), /max_retries/);
  assert.match(fails(checkEdge('E_config', { budget: { ...budget, wall_seconds: '120' }, permissions, boards })), /wall_seconds/);
  assert.match(fails(checkEdge('E_config', { budget, permissions: { ...permissions, hosts: ['boards-api.greenhouse.io'] }, boards })), /lv-b.*api\.lever\.co/);
});

// ---- E_raw_listing
function rawFile(body) {
  const dir = mkdtempSync(join(tmpdir(), 'js4-edge-'));
  const path = join(dir, 'raw.json');
  writeFileSync(path, body);
  return { path, sha256: createHash('sha256').update(body).digest('hex') };
}
test('E_raw_listing: file exists, parses, jobs[] N >= 1, ids match the board format, sha256 matches', () => {
  const gh = rawFile(JSON.stringify({ jobs: [{ id: 101 }, { id: '202' }] }));
  passes(checkEdge('E_raw_listing', { system: 'greenhouse', path: gh.path, sha256: gh.sha256 }));
  const lv = rawFile(JSON.stringify([{ id: UUID1 }, { id: UUID2 }]));
  passes(checkEdge('E_raw_listing', { system: 'lever', path: lv.path, sha256: lv.sha256 }));
  assert.match(fails(checkEdge('E_raw_listing', { system: 'greenhouse', path: '/no/such/file.json' })), /does not exist/);
  assert.match(fails(checkEdge('E_raw_listing', { system: 'greenhouse', ...rawFile('{not json') })), /JSON/);
  assert.match(fails(checkEdge('E_raw_listing', { system: 'greenhouse', ...rawFile('{"jobs":[]}') })), /N >= 1/);
  assert.match(fails(checkEdge('E_raw_listing', { system: 'greenhouse', ...rawFile('{"jobs":[{"id":"007"}]}') })), /007/);
  assert.match(fails(checkEdge('E_raw_listing', { system: 'lever', ...rawFile('[{"id":12345}]') })), /12345/);
  assert.match(fails(checkEdge('E_raw_listing', { system: 'greenhouse', ...rawFile('{"jobs":[{"id":1},{"id":"1"}]}') })), /duplicate/);
  assert.match(fails(checkEdge('E_raw_listing', { system: 'greenhouse', path: gh.path, sha256: SHA })), /sha256/);
});

// ---- E_memory_read
function memory(over = {}) {
  const postings = { 'gh-a:101': { board: 'gh-a', id: '101', status: 'live', provenance: [prov()] } };
  return { schema: 'js4-memory/1', version: 3, content_hash: contentHash(postings), postings, ...over };
}
test('E_memory_read: absent memory is a baseline; present memory has version, matching hash, provenance on every posting', () => {
  passes(checkEdge('E_memory_read', { memory: null }));
  passes(checkEdge('E_memory_read', { memory: memory() }));
  assert.match(fails(checkEdge('E_memory_read', { memory: memory({ version: 0 }) })), /version/);
  assert.match(fails(checkEdge('E_memory_read', { memory: memory({ content_hash: SHA }) })), /content_hash/);
  const m = memory();
  m.postings['gh-a:101'].provenance = [prov({ method: 'guess' })];
  m.content_hash = contentHash(m.postings);
  assert.match(fails(checkEdge('E_memory_read', { memory: m })), /method/);
  const n = memory();
  n.postings['gh-a:101'].provenance = [];
  n.content_hash = contentHash(n.postings);
  assert.match(fails(checkEdge('E_memory_read', { memory: n })), /provenance/);
});

// ---- E_normalized
const post = (id, o = {}) => ({ id, board: 'gh-a', title: 't', url: `https://x.example/${id}`, provenance: prov({ source_sha256: SHA }), ...o });
test('E_normalized: count = raw count minus skipped null ids, unique ids, https url, provenance tied to the raw file', () => {
  const ctx = { rawCount: 3, nullIdSkipped: 1, rawSha256: SHA, postings: [post('1'), post('2')] };
  passes(checkEdge('E_normalized', ctx));
  assert.match(fails(checkEdge('E_normalized', { ...ctx, nullIdSkipped: 0 })), /count/);
  assert.match(fails(checkEdge('E_normalized', { ...ctx, postings: [post('1'), post('1')] })), /duplicate/);
  assert.match(fails(checkEdge('E_normalized', { ...ctx, postings: [post('1'), post('2', { url: 'http://x' })] })), /url/);
  assert.match(fails(checkEdge('E_normalized', { ...ctx, postings: [post('1'), post('2', { provenance: prov({ source_sha256: 'b'.repeat(64) }) })] })), /source_sha256/);
});

// ---- E_scores
test('E_scores: one score per posting, valid decisions, shortlist only keeps/cannot_tell and within budget', () => {
  const postings = [post('1'), post('2'), post('3')];
  const scores = [{ id: '1', decision: 'keep' }, { id: '2', decision: 'cannot_tell' }, { id: '3', decision: 'reject' }];
  passes(checkEdge('E_scores', { postings, scores, shortlist: ['1', '2'], maxShortlist: 2 }));
  assert.match(fails(checkEdge('E_scores', { postings, scores: scores.slice(0, 2), shortlist: ['1'], maxShortlist: 2 })), /3/);
  assert.match(fails(checkEdge('E_scores', { postings, scores, shortlist: ['3'], maxShortlist: 2 })), /reject/);
  assert.match(fails(checkEdge('E_scores', { postings, scores, shortlist: ['1', '2'], maxShortlist: 1 })), /budget|exceeds/);
  assert.match(fails(checkEdge('E_scores', { postings, scores: [...scores.slice(0, 2), { id: '3', decision: 'maybe' }], shortlist: [], maxShortlist: 2 })), /decision/);
});

// ---- E_claims
test('E_claims: claims only about shortlisted postings, known types and methods, quotes and numbers present', () => {
  const claims = [
    { claim_id: 'c1', posting_id: '1', type: 'sponsorship', method: 'model', quote: 'We sponsor visas.' },
    { claim_id: 'c2', posting_id: '1', type: 'pay', method: 'rule', numbers: [150000, 200000] },
    { claim_id: 'c3', posting_id: '2', type: 'location', method: 'rule', value: 'Remote' },
  ];
  passes(checkEdge('E_claims', { shortlist: ['1', '2'], claims }));
  assert.match(fails(checkEdge('E_claims', { shortlist: ['2'], claims })), /not on the shortlist/);
  assert.match(fails(checkEdge('E_claims', { shortlist: ['1', '2'], claims: [{ ...claims[0], quote: '' }] })), /quote/);
  assert.match(fails(checkEdge('E_claims', { shortlist: ['1', '2'], claims: [{ ...claims[1], numbers: [] }] })), /numbers/);
  assert.match(fails(checkEdge('E_claims', { shortlist: ['1', '2'], claims: [{ ...claims[2], type: 'vibes' }] })), /type/);
  assert.match(fails(checkEdge('E_claims', { shortlist: ['1', '2'], claims: [{ ...claims[2], method: 'guess' }] })), /method/);
  assert.match(fails(checkEdge('E_claims', { shortlist: ['1', '2'], claims: [claims[0], { ...claims[1], claim_id: 'c1' }] })), /duplicate/);
});

// ---- E_diff (fix 4e, review #3: scoped per board)
const SP = ['0b1f6c3e-1111-4a2b-9c3d-00000000000a', '0b1f6c3e-1111-4a2b-9c3d-00000000000b'];
test('E_diff: per board, added/removed/kept equal the sets recomputed from that board\'s listing and remembered live ids', () => {
  const ctx = {
    boards: [{ board: 'gh-a', listing_ok: true, listingIds: ['1', '2', '3'], memoryLiveIds: ['2', '3', '4'] }],
    diff: { boards: { 'gh-a': { added: ['1'], removed: ['4'], kept: ['2', '3'] } }, excluded: [] },
  };
  passes(checkEdge('E_diff', ctx));
  assert.match(fails(checkEdge('E_diff', { ...ctx, diff: { boards: { 'gh-a': { added: ['1'], removed: [], kept: ['2', '3'] } }, excluded: [] } })), /gh-a removed/);
  assert.match(fails(checkEdge('E_diff', { ...ctx, diff: { boards: { 'gh-a': { added: ['1', '2'], removed: ['4'], kept: ['3'] } }, excluded: [] } })), /gh-a added/);
});

const failedSpotify = {
  boards: [
    { board: 'gh-a', listing_ok: true, listingIds: ['1', '2'], memoryLiveIds: ['2'] },
    { board: 'lv-spotify', listing_ok: false, listingIds: [], memoryLiveIds: SP },
  ],
};
test('E_diff: a failed Spotify listing with a correct diff (Spotify excluded, nothing removed) passes', () => {
  passes(checkEdge('E_diff', { ...failedSpotify, diff: { boards: { 'gh-a': { added: ['1'], removed: [], kept: ['2'] } }, excluded: ['lv-spotify'] } }));
});

test('E_diff: a diff that removes every Spotify id after a failed Spotify listing fails', () => {
  const bad = { boards: { 'gh-a': { added: ['1'], removed: [], kept: ['2'] }, 'lv-spotify': { added: [], removed: SP, kept: [] } }, excluded: [] };
  assert.match(fails(checkEdge('E_diff', { ...failedSpotify, diff: bad })), /lv-spotify.*listing failed/);
  // nor may the failed board's remembered ids be carried as kept (live)
  const keptAsLive = { boards: { 'gh-a': { added: ['1'], removed: [], kept: ['2'] }, 'lv-spotify': { added: [], removed: [], kept: SP } }, excluded: ['lv-spotify'] };
  assert.match(fails(checkEdge('E_diff', { ...failedSpotify, diff: keptAsLive })), /lv-spotify/);
});

// ---- E_liveness
test('E_liveness: one record per id to check; gone needs a 404 or absence; live needs a 200; host allowed', () => {
  const url = id => `https://boards-api.greenhouse.io/v1/boards/a/jobs/${id}`;
  const liveness = [
    { id: '4', status: 'gone', http_status: 404, url: url(4) },
    { id: '5', status: 'live', http_status: 200, url: url(5) },
    { id: '6', status: 'unconfirmed', http_status: null, url: url(6), reason: 'budget: requests' },
  ];
  const hosts = ['boards-api.greenhouse.io'];
  passes(checkEdge('E_liveness', { toCheck: ['4', '5', '6'], liveness, hosts }));
  assert.match(fails(checkEdge('E_liveness', { toCheck: ['4', '5', '6', '7'], liveness, hosts })), /7/);
  assert.match(fails(checkEdge('E_liveness', { toCheck: ['4'], liveness: [{ ...liveness[0], http_status: 500 }], hosts })), /gone/);
  assert.match(fails(checkEdge('E_liveness', { toCheck: ['5'], liveness: [{ ...liveness[1], http_status: 404 }], hosts })), /live/);
  assert.match(fails(checkEdge('E_liveness', { toCheck: ['6'], liveness: [{ ...liveness[2], reason: '' }], hosts })), /reason/);
  assert.match(fails(checkEdge('E_liveness', { toCheck: ['5'], liveness: [{ ...liveness[1], url: 'https://evil.example/5' }], hosts })), /host/);
});

// ---- E_verdicts
test('E_verdicts: one verdict per claim, named check, supported quotes carry an offset', () => {
  const claims = [{ claim_id: 'c1', type: 'sponsorship' }, { claim_id: 'c2', type: 'pay' }];
  const verdicts = [{ claim_id: 'c1', verdict: 'supported', check: 'quote-grounding', offset: 120 }, { claim_id: 'c2', verdict: 'contradicted', check: 'pay' }];
  passes(checkEdge('E_verdicts', { claims, verdicts }));
  assert.match(fails(checkEdge('E_verdicts', { claims, verdicts: verdicts.slice(0, 1) })), /c2/);
  assert.match(fails(checkEdge('E_verdicts', { claims, verdicts: [{ ...verdicts[0], offset: undefined }, verdicts[1]] })), /offset/);
  assert.match(fails(checkEdge('E_verdicts', { claims, verdicts: [verdicts[0], { ...verdicts[1], verdict: 'probably' }] })), /verdict/);
});

// ---- E_commit
test('E_commit: version went up from the version read, hash valid, written by this run', () => {
  const after = memory({ version: 4, updated_by_run: 'r1' });
  passes(checkEdge('E_commit', { versionBefore: 3, memoryAfter: after, runId: 'r1' }));
  passes(checkEdge('E_commit', { versionBefore: 0, memoryAfter: memory({ version: 1, updated_by_run: 'r1' }), runId: 'r1' }));
  assert.match(fails(checkEdge('E_commit', { versionBefore: 4, memoryAfter: after, runId: 'r1' })), /version/);
  assert.match(fails(checkEdge('E_commit', { versionBefore: 3, memoryAfter: after, runId: 'r2' })), /run/);
  assert.match(fails(checkEdge('E_commit', { versionBefore: 3, memoryAfter: { ...after, content_hash: SHA }, runId: 'r1' })), /content_hash/);
});

// ---- E_summary and E_summary_checked
const counts = { listed: 3, added: 1, removed: 1, live_checked: 2, gone: 1, claims_total: 3, claims_supported: 2 };
test('E_summary: run id and every count present as a non-negative integer', () => {
  passes(checkEdge('E_summary', { summary: { run_id: 'r1', counts } }));
  assert.match(fails(checkEdge('E_summary', { summary: { run_id: 'r1', counts: { ...counts, gone: -1 } } })), /gone/);
  assert.match(fails(checkEdge('E_summary', { summary: { run_id: 'r1', counts: { ...counts, added: undefined } } })), /added/);
  assert.match(fails(checkEdge('E_summary', { summary: { counts } })), /run_id/);
});

test('E_summary_checked: the summary-vs-trace check passed with no mismatches', () => {
  passes(checkEdge('E_summary_checked', { check: { ok: true, mismatches: [] } }));
  assert.match(fails(checkEdge('E_summary_checked', { check: { ok: false, mismatches: [{ field: 'added', trace: 42, summary: 99 }] } })), /added.*42.*99/);
  fails(checkEdge('E_summary_checked', { check: { ok: true, mismatches: [{ field: 'x' }] } }));
});

// Fix 4c (PLAN.md Revision 1): gone only on a 404 from the single-posting endpoint.
test('E_liveness: absent-from-listing cannot produce gone; a listing URL cannot back live or gone', () => {
  const hosts = ['boards-api.greenhouse.io'];
  const listing = 'https://boards-api.greenhouse.io/v1/boards/a/jobs?content=true';
  const posting = 'https://boards-api.greenhouse.io/v1/boards/a/jobs/4';
  passes(checkEdge('E_liveness', { toCheck: ['4'], liveness: [{ id: '4', status: 'gone', http_status: 404, url: posting }], hosts }));
  assert.match(fails(checkEdge('E_liveness', { toCheck: ['4'], liveness: [{ id: '4', status: 'gone', http_status: null, reason: 'absent', url: posting }], hosts })), /gone/);
  assert.match(fails(checkEdge('E_liveness', { toCheck: ['4'], liveness: [{ id: '4', status: 'gone', http_status: 404, reason: 'absent', url: listing }], hosts })), /single-posting/);
  assert.match(fails(checkEdge('E_liveness', { toCheck: ['4'], liveness: [{ id: '4', status: 'live', http_status: 200, url: listing }], hosts })), /single-posting/);
  passes(checkEdge('E_liveness', { toCheck: ['4'], liveness: [{ id: '4', status: 'unconfirmed', http_status: null, reason: 'absent from listing; single-posting fetch refused', url: posting }], hosts }));
});

// Fix 4h (review #6, partial): no silent pass on an empty claims list or a missing hash.
test('E_claims: an empty claims[] for a non-empty shortlist fails; each shortlisted posting needs a claim', () => {
  assert.match(fails(checkEdge('E_claims', { shortlist: ['1'], claims: [] })), /no claims/);
  assert.match(fails(checkEdge('E_claims', { shortlist: ['1', '2'], claims: [{ claim_id: 'c1', posting_id: '1', type: 'location', method: 'rule', value: 'Remote' }] })), /2.*no claim/);
  passes(checkEdge('E_claims', { shortlist: [], claims: [] }));
});

test('E_raw_listing: a missing recorded sha256 fails instead of skipping the hash check', () => {
  const gh = rawFile(JSON.stringify({ jobs: [{ id: 101 }] }));
  assert.match(fails(checkEdge('E_raw_listing', { system: 'greenhouse', path: gh.path })), /sha256/);
  assert.match(fails(checkEdge('E_raw_listing', { system: 'greenhouse', path: gh.path, sha256: null })), /sha256/);
});
