// Versioned shared memory (Phase 3): compare-and-swap, atomic write, provenance on every fact,
// integrity on read, and the review #8 seed guard. Postings are SYNTHETIC.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync, existsSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { readMemory, writeMemory, applyRun, emptyMemory, liveIds } from '../src/memory.mjs';
import { checkEdge } from '../src/edges.mjs';

const dir = () => mkdtempSync(join(tmpdir(), 'js4-mem-'));
const prov = (o = {}) => ({ fact: 'status', board: 'gh-a', url: 'https://boards-api.greenhouse.io/v1/boards/a/jobs?content=true', fetched_at: '2026-12-06T12:00:00.000Z', run_id: 'r1', method: 'api', source_file: 'evidence/runs/r1/raw/gh-a.json', ...o });
const posting = (id, o = {}) => ({ board: 'gh-a', id, status: 'live', provenance: [prov()], ...o });
const mem = (postings, o = {}) => ({ ...emptyMemory(), postings, ...o });

test('absent memory reads as null (a baseline)', () => {
  assert.equal(readMemory(join(dir(), 'memory.json')), null);
});

test('first write with expectedVersion 0 creates version 1 with a valid hash and a version copy; no temp file is left', () => {
  const d = dir(); const p = join(d, 'memory.json');
  const r = writeMemory(p, mem({ 'gh-a:1': posting('1') }), { expectedVersion: 0, runId: 'r1' });
  assert.equal(r.version, 1);
  const m = readMemory(p);
  assert.equal(m.version, 1);
  assert.equal(checkEdge('E_memory_read', { memory: m }).ok, true);
  assert.ok(existsSync(join(d, 'versions', 'v1.json')));
  assert.deepEqual(readdirSync(d).filter(f => f.includes('tmp') || f.endsWith('.lock')), []);
});

test('STALE_WRITE: a write whose expectedVersion is not the version on disk throws and writes nothing', () => {
  const d = dir(); const p = join(d, 'memory.json');
  writeMemory(p, mem({ 'gh-a:1': posting('1') }), { expectedVersion: 0, runId: 'r1' });
  const before = readFileSync(p, 'utf8');
  assert.throws(() => writeMemory(p, mem({ 'gh-a:2': posting('2') }), { expectedVersion: 0, runId: 'r2' }),
    e => e.code === 'STALE_WRITE' && e.expected === 0 && e.current === 1);
  assert.equal(readFileSync(p, 'utf8'), before);
  assert.ok(!existsSync(join(d, 'versions', 'v2.json')));
});

test('two writers that both read version 1: the first wins, the second gets STALE_WRITE (no lost update)', () => {
  const d = dir(); const p = join(d, 'memory.json');
  writeMemory(p, mem({ 'gh-a:1': posting('1') }), { expectedVersion: 0, runId: 'r0' });
  const a = readMemory(p); const b = readMemory(p);
  writeMemory(p, mem({ ...a.postings, 'gh-a:2': posting('2') }), { expectedVersion: a.version, runId: 'A' });
  assert.throws(() => writeMemory(p, mem({ ...b.postings, 'lv-b:x': posting('x', { board: 'lv-b' }) }), { expectedVersion: b.version, runId: 'B' }), e => e.code === 'STALE_WRITE');
  assert.deepEqual(Object.keys(readMemory(p).postings).sort(), ['gh-a:1', 'gh-a:2']);
});

test('a tampered memory file is refused on read (MEMORY_INTEGRITY), never trusted', () => {
  const d = dir(); const p = join(d, 'memory.json');
  writeMemory(p, mem({ 'gh-a:1': posting('1') }), { expectedVersion: 0, runId: 'r1' });
  const j = JSON.parse(readFileSync(p, 'utf8'));
  j.postings['gh-a:1'].status = 'gone';
  writeFileSync(p, JSON.stringify(j));
  assert.throws(() => readMemory(p), e => e.code === 'MEMORY_INTEGRITY');
});

test('a failure between the temp write and the rename leaves the old memory intact and no temp file', () => {
  const d = dir(); const p = join(d, 'memory.json');
  writeMemory(p, mem({ 'gh-a:1': posting('1') }), { expectedVersion: 0, runId: 'r1' });
  const before = readFileSync(p, 'utf8');
  assert.throws(() => writeMemory(p, mem({ 'gh-a:2': posting('2') }), { expectedVersion: 1, runId: 'r2', _beforeRename: () => { throw new Error('crash'); } }), /crash/);
  assert.equal(readFileSync(p, 'utf8'), before);
  assert.deepEqual(readdirSync(d).filter(f => f.includes('tmp') || f.endsWith('.lock')), []);
});

test('a write is refused when another writer holds the lock (MEMORY_LOCKED); nothing is written', () => {
  const d = dir(); const p = join(d, 'memory.json');
  writeFileSync(`${p}.lock`, 'other');
  assert.throws(() => writeMemory(p, mem({ 'gh-a:1': posting('1') }), { expectedVersion: 0, runId: 'r1' }), e => e.code === 'MEMORY_LOCKED');
  assert.ok(!existsSync(p));
});

test('a posting without provenance, or with an unknown method, is refused before anything is written', () => {
  const d = dir(); const p = join(d, 'memory.json');
  assert.throws(() => writeMemory(p, mem({ 'gh-a:1': posting('1', { provenance: [] }) }), { expectedVersion: 0, runId: 'r1' }), e => e.code === 'MEMORY_INTEGRITY');
  assert.throws(() => writeMemory(p, mem({ 'gh-a:1': posting('1', { provenance: [prov({ method: 'guess' })] }) }), { expectedVersion: 0, runId: 'r1' }), e => e.code === 'MEMORY_INTEGRITY');
  assert.ok(!existsSync(p));
});

// ---- applyRun: what one run does to memory (pure)
const runOf = o => ({
  run_id: 'r2', method: 'api', fetched_at: '2026-12-06T20:00:00.000Z',
  boards: [{ board: 'gh-a', ok: true, url: 'https://boards-api.greenhouse.io/v1/boards/a/jobs?content=true', source_file: 'raw/gh-a.json',
    postings: [{ id: '1', title: 'PM 1', location: 'SF' }, { id: '3', title: 'PM 3', location: 'NYC' }] }],
  liveness: [{ board: 'gh-a', id: '2', status: 'gone', http_status: 404, url: 'https://boards-api.greenhouse.io/v1/boards/a/jobs/2', checked_at: '2026-12-06T20:01:00.000Z' }],
  ...o,
});
const day1 = () => mem({ 'gh-a:1': posting('1'), 'gh-a:2': posting('2'), 'lv-b:x': posting('x', { board: 'lv-b' }) }, { version: 1 });

test('applyRun: a listed posting is live with the run\'s method; a removed posting with a single-posting 404 becomes gone with check provenance', () => {
  const next = applyRun(day1(), runOf());
  assert.equal(next.postings['gh-a:3'].status, 'live');
  assert.equal(next.postings['gh-a:3'].provenance.find(p => p.fact === 'status').method, 'api');
  assert.equal(next.postings['gh-a:2'].status, 'gone');
  const gp = next.postings['gh-a:2'].provenance.find(p => p.fact === 'status');
  assert.equal(gp.method, 'check');
  assert.equal(gp.url, 'https://boards-api.greenhouse.io/v1/boards/a/jobs/2');
  assert.deepEqual(liveIds(next, 'gh-a').sort(), ['1', '3']);
});

test('applyRun: a removed posting whose liveness is unconfirmed (or unchecked) is unconfirmed, never gone or live', () => {
  const next = applyRun(day1(), runOf({ liveness: [{ board: 'gh-a', id: '2', status: 'unconfirmed', http_status: 500, url: 'https://boards-api.greenhouse.io/v1/boards/a/jobs/2', reason: 'http 500', checked_at: '2026-12-06T20:01:00.000Z' }] }));
  assert.equal(next.postings['gh-a:2'].status, 'unconfirmed');
  const unchecked = applyRun(day1(), runOf({ liveness: [] }));
  assert.equal(unchecked.postings['gh-a:2'].status, 'unconfirmed');
});

test('applyRun: a board whose listing failed is left exactly as it was', () => {
  const next = applyRun(day1(), runOf({ boards: [...runOf().boards, { board: 'lv-b', ok: false, postings: [] }] }));
  assert.deepEqual(next.postings['lv-b:x'], day1().postings['lv-b:x']);
});

test('applyRun: every remembered fact carries provenance with the six fields', () => {
  const next = applyRun(day1(), runOf());
  for (const [k, p] of Object.entries(next.postings)) {
    assert.ok(p.provenance.length > 0, k);
    for (const pr of p.provenance) for (const f of ['board', 'url', 'fetched_at', 'run_id', 'method', 'source_file']) assert.ok(pr[f], `${k} ${pr.fact} ${f}`);
  }
});

// ---- review #8: a seeded run never overwrites newer memory
test('SEED_OLDER_THAN_MEMORY: a seeded run whose data is older than what memory already holds for that board is refused', () => {
  const m = mem({ 'gh-a:1': posting('1', { provenance: [prov({ fetched_at: '2026-12-06T12:00:00.000Z', method: 'api' })] }) }, { version: 2 });
  assert.throws(() => applyRun(m, runOf({ method: 'seeded', fetched_at: '2026-11-10T22:50:32.000Z' })), e => e.code === 'SEED_OLDER_THAN_MEMORY');
});

test('a seeded run onto empty memory is allowed and every fact is labeled seeded', () => {
  const next = applyRun(emptyMemory(), runOf({ method: 'seeded', fetched_at: '2026-11-10T22:50:32.000Z', liveness: [] }));
  for (const p of Object.values(next.postings)) assert.ok(p.provenance.every(x => x.method === 'seeded'));
});
