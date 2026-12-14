// Fix 4g (review #5): the report step runs even after an upstream edge failure, so the
// withheld-summary path (exit 13) is reachable. Summaries here are SYNTHETIC.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildReport, EXIT } from '../src/report.mjs';
import { checkEdge } from '../src/edges.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const counts = { listed: 3, added: 1, removed: 1, live_checked: 2, gone: 1, claims_total: 3, claims_supported: 2 };

test('a failing E_summary produces the withheld report and exit 13', () => {
  const summary = { run_id: 'r1', counts: { ...counts, gone: -1 } };
  const e = checkEdge('E_summary', { summary });
  assert.equal(e.ok, false);
  const r = buildReport({ runId: 'r1', summary, edges: { E_summary: e }, check: null });
  assert.equal(r.exit, 13);
  assert.equal(EXIT['summary-withheld'], 13);
  assert.equal(r.withheld, true);
  assert.match(r.text, /SUMMARY WITHHELD/);
  assert.match(r.text, /gone/);
  assert.doesNotMatch(r.text, /\| listed \| 3 \|/); // the counts are not shown as fact
});

test('a summary-vs-trace mismatch produces the withheld report, the mismatch, and exit 13', () => {
  const summary = { run_id: 'r1', counts: { ...counts, added: 99 } };
  const check = { ok: false, mismatches: [{ field: 'added', trace: 42, summary: 99 }] };
  const r = buildReport({ runId: 'r1', summary, edges: { E_summary: checkEdge('E_summary', { summary }), E_summary_checked: checkEdge('E_summary_checked', { check }) }, check });
  assert.equal(r.exit, 13);
  assert.match(r.text, /added.*42.*99/);
});

test('a checked summary is reported with its counts and the run status exit code', () => {
  const summary = { run_id: 'r1', counts };
  const check = { ok: true, mismatches: [] };
  const r = buildReport({ runId: 'r1', summary, edges: { E_summary: checkEdge('E_summary', { summary }), E_summary_checked: checkEdge('E_summary_checked', { check }) }, check, status: 'incomplete' });
  assert.equal(r.withheld, false);
  assert.equal(r.exit, EXIT.incomplete);
  assert.match(r.text, /\| listed \| 3 \|/);
});

test('a missing check (verify_summary never ran) withholds; it is never a silent pass', () => {
  const summary = { run_id: 'r1', counts };
  const r = buildReport({ runId: 'r1', summary, edges: { E_summary: checkEdge('E_summary', { summary }) }, check: null });
  assert.equal(r.exit, 13);
});

test('plan.json marks the report step as running on upstream failure', () => {
  const plan = JSON.parse(readFileSync(join(ROOT, 'plan.json'), 'utf8'));
  assert.equal(plan.steps.find(s => s.id === 'report').runs_on_upstream_failure, true);
  assert.ok(plan.steps.filter(s => s.runs_on_upstream_failure).every(s => s.id === 'report'));
});
