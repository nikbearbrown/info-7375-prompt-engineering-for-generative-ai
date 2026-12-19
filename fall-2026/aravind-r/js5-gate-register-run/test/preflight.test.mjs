// Step 5 of the review follow-up: no run starts unless plan-check prints "runnable: YES", and
// the plan-check output is saved in the run's folder either way.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { preflight } from '../src/preflight.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const fakePlan = { plan_version: 't', steps: [{ id: 'a' }], edges: [] };
const result = runnable => ({ acyclic: true, order: ['a'], cycle: null, runnable, worst_case: { http_requests: 0, claude_calls: 0 },
  problems: runnable ? [] : [{ kind: 'tool_missing', step: 'a', detail: 'tool src/a.mjs does not exist' }] });

test('a plan that is not runnable refuses the run (exit 12) and saves the plan-check output', () => {
  const runDir = mkdtempSync(join(tmpdir(), 'js4-run-'));
  const r = preflight({ planPath: 'plan.json', runDir, check: () => ({ plan: fakePlan, result: result(false) }) });
  assert.equal(r.ok, false);
  assert.equal(r.exit, 12);
  assert.match(r.text, /REFUSED/);
  const saved = readFileSync(join(runDir, 'plan-check.txt'), 'utf8');
  assert.match(saved, /runnable: NO/);
  assert.match(saved, /tool_missing/);
});

test('a runnable plan lets the run start and saves "runnable: YES"', () => {
  const runDir = mkdtempSync(join(tmpdir(), 'js4-run-'));
  const r = preflight({ planPath: 'plan.json', runDir, check: () => ({ plan: fakePlan, result: result(true) }) });
  assert.equal(r.ok, true);
  assert.match(readFileSync(join(runDir, 'plan-check.txt'), 'utf8'), /runnable: YES/);
});

test('a plan-check that cannot read the plan refuses too (no default to "go")', () => {
  const runDir = mkdtempSync(join(tmpdir(), 'js4-run-'));
  const r = preflight({ planPath: 'plan.json', runDir, check: () => { throw new Error('ENOENT plan.json'); } });
  assert.equal(r.ok, false);
  assert.equal(r.exit, 12);
  assert.ok(existsSync(join(runDir, 'plan-check.txt')));
});

// Until the pipeline tools existed (commit 4de246da and before) this test asserted the opposite:
// the real plan.json was refused because its tools were not built. With every tool present,
// plan-check prints runnable: YES and preflight lets the run start.
test('the real plan.json, with every tool built, passes preflight and the saved output says runnable: YES', () => {
  const runDir = mkdtempSync(join(tmpdir(), 'js4-run-'));
  const r = preflight({ planPath: join(ROOT, 'plan.json'), runDir });
  assert.equal(r.ok, true);
  assert.match(readFileSync(join(runDir, 'plan-check.txt'), 'utf8'), /acyclic: +YES[\s\S]*runnable: YES/);
});
