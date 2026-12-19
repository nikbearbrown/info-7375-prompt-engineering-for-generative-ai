// The real plan.json (not a synthetic one): its structure must hold even before every step's
// tool is built. Problems allowed at the time of writing are only "not built yet" ones.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadAndCheck } from '../src/plan-check.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const NOT_BUILT_YET = new Set(['tool_missing', 'input_missing']);

test('plan.json is acyclic', () => {
  const { result } = loadAndCheck(join(ROOT, 'plan.json'), ROOT);
  assert.equal(result.acyclic, true, JSON.stringify(result.cycle));
});

test('plan.json: every dependency edge has an implemented predicate; hosts, writes, budget, inputs-upstream all hold', () => {
  const { result } = loadAndCheck(join(ROOT, 'plan.json'), ROOT);
  const structural = result.problems.filter(p => !NOT_BUILT_YET.has(p.kind));
  assert.deepEqual(structural, []);
});

test('plan.json: no step writes budget.json, plan.json, or config/', () => {
  const plan = JSON.parse(readFileSync(join(ROOT, 'plan.json'), 'utf8'));
  for (const s of plan.steps) for (const w of s.permissions.writes) {
    assert.ok(!/^(budget\.json|plan\.json|config\/)/.test(w), `${s.id} writes ${w}`);
  }
});

test('budget.json allows no identical retries (max_retries 0)', () => {
  const b = JSON.parse(readFileSync(join(ROOT, 'budget.json'), 'utf8'));
  assert.equal(b.max_retries, 0);
});
