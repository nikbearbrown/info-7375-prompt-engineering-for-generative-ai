// summary-vs-trace: every number in the summary is recomputed from the trace events. Includes the
// PLANTED case (a labeled fixture): the trace lists 42 postings, the summary claims 99.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkSummaryAgainstTrace, readTrace } from '../src/verify/summary-trace.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const PLANTED = join(ROOT, 'test', 'fixtures', 'PLANTED-summary-99-vs-trace-42');
const ids = n => Array.from({ length: n }, (_, i) => String(1000 + i));
const events = [
  { event: 'run_start', run_id: 'r1' },
  { event: 'listing', board: 'gh-a', ok: true, ids: ids(5) },
  { event: 'listing', board: 'lv-b', ok: false, ids: [] },
  { event: 'diff', board: 'gh-a', added: ['1000'], removed: ['9'], kept: ['1001', '1002', '1003', '1004'] },
  { event: 'liveness', board: 'gh-a', id: '9', status: 'gone', http_status: 404 },
  { event: 'liveness', board: 'gh-a', id: '1000', status: 'live', http_status: 200 },
  { event: 'claim_verdict', claim_id: 'c1', verdict: 'supported' },
  { event: 'claim_verdict', claim_id: 'c2', verdict: 'unsupported' },
  { event: 'memory_commit', version_before: 1, version_after: 2 },
];
const good = { run_id: 'r1', memory_version: 2, counts: { listed: 5, added: 1, removed: 1, live_checked: 2, gone: 1, claims_total: 2, claims_supported: 1 } };

test('a summary that matches the trace passes with no mismatches', () => {
  const r = checkSummaryAgainstTrace(good, events);
  assert.deepEqual(r.mismatches, []);
  assert.equal(r.ok, true);
});

test('each count is recomputed from the events (a failed listing contributes nothing)', () => {
  const r = checkSummaryAgainstTrace({ ...good, counts: { ...good.counts, listed: 5, gone: 0 }, memory_version: 3 }, events);
  assert.equal(r.ok, false);
  assert.deepEqual(r.mismatches.map(m => m.field).sort(), ['counts.gone', 'memory_version']);
});

test('a count missing from the summary is a mismatch, not a pass', () => {
  const { claims_total, ...rest } = good.counts;
  const r = checkSummaryAgainstTrace({ ...good, counts: rest }, events);
  assert.ok(r.mismatches.some(m => m.field === 'counts.claims_total' && m.summary === null));
});

test('PLANTED: trace has 42 listed postings, the summary claims 99; the check catches it', () => {
  const trace = readTrace(join(PLANTED, 'trace.jsonl'));
  const summary = JSON.parse(readFileSync(join(PLANTED, 'summary.json'), 'utf8'));
  assert.match(summary._label, /PLANTED/);
  const r = checkSummaryAgainstTrace(summary, trace);
  assert.equal(r.ok, false);
  assert.deepEqual(r.mismatches, [{ field: 'counts.listed', trace: 42, summary: 99 }]);
});

test('summary-trace.mjs does not import the summarizer', () => {
  const src = readFileSync(join(ROOT, 'src', 'verify', 'summary-trace.mjs'), 'utf8');
  assert.doesNotMatch(src, /summarize/);
});
