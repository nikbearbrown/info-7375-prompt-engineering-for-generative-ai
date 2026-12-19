// Fix 4d (review #2): the policy takes its limits from budget.json (read-only), allows no
// identical repeat, and plan-check's worst case counts retries. No request leaves the machine:
// fetch is a stub.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadBudget, createNetSession, PolicyError } from '../src/policy.mjs';
import { checkPlan } from '../src/plan-check.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const GOOD = { max_http_requests: 3, max_claude_calls: 1, wall_seconds: 60, liveness_max_per_board: 1, max_retries: 0 };
const budgetFile = obj => { const d = mkdtempSync(join(tmpdir(), 'js4-budget-')); const p = join(d, 'budget.json'); writeFileSync(p, JSON.stringify(obj)); return p; };
const stub = status => { const f = async url => { f.calls.push(url); return { status, headers: new Headers(), text: async () => '{"jobs":[]}' }; }; f.calls = []; return f; };
const session = (fetchImpl, budget, extra = {}) => createNetSession({ budget, deadline: 1e15, now: () => 1000, fetchImpl, sleep: async () => {}, setTimer: () => 0, clearTimer: () => {}, ...extra });
const gh = id => ({ method: 'GET', url: `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/${id}`, headers: { accept: 'application/json' } });

test('loadBudget reads the committed budget.json', () => {
  const b = loadBudget(join(ROOT, 'budget.json'));
  const file = JSON.parse(readFileSync(join(ROOT, 'budget.json'), 'utf8'));
  assert.equal(b.max_http_requests, file.max_http_requests);
  assert.equal(b.max_retries, 0);
  assert.ok(Object.isFrozen(b));
});

test('loadBudget refuses max_retries other than 0 and a missing field', () => {
  assert.throws(() => loadBudget(budgetFile({ ...GOOD, max_retries: 1 })), PolicyError);
  const { wall_seconds, ...missing } = GOOD;
  assert.throws(() => loadBudget(budgetFile(missing)), /wall_seconds/);
});

test('the request cap comes from budget.json, not a hard-coded limit', async () => {
  const f = stub(200);
  const s = session(f, GOOD);
  for (const id of [1, 2, 3]) assert.equal((await s.get(gh(id))).kind, 'ok');
  const fourth = await s.get(gh(4));
  assert.equal(fourth.kind, 'budget');
  assert.equal(f.calls.length, 3);
});

test('a budget above the old JS2 cap of 8 is accepted (12 in budget.json)', () => {
  assert.doesNotThrow(() => session(stub(200), { ...GOOD, max_http_requests: 12 }));
});

test('a flag may lower the request cap for one run, never raise it', async () => {
  assert.throws(() => session(stub(200), GOOD, { maxRequests: 4 }), /never raise|exceeds/);
  const f = stub(200);
  const s = session(f, GOOD, { maxRequests: 1 });
  await s.get(gh(1));
  assert.equal((await s.get(gh(2))).kind, 'budget');
});

test('no identical retry: a 5xx is not re-sent', async () => {
  const f = stub(503);
  const r = await session(f, GOOD).get(gh(1));
  assert.equal(f.calls.length, 1);
  assert.equal(r.attempts.length, 1);
  assert.equal(r.retry.retry, false);
});

test('no identical repeat: the same request twice in one run is refused the second time', async () => {
  const f = stub(200);
  const s = session(f, GOOD);
  await s.get(gh(1));
  const again = await s.get(gh(1));
  assert.equal(again.kind, 'denied');
  assert.match(again.reason, /repeat/);
  assert.equal(f.calls.length, 1);
});

test('src/policy.mjs only reads files: it imports no write function', () => {
  const src = readFileSync(join(ROOT, 'src', 'policy.mjs'), 'utf8');
  const fsImport = /import\s*\{([^}]*)\}\s*from\s*'node:fs'/.exec(src)?.[1] ?? '';
  assert.doesNotMatch(fsImport, /write|append|rename|unlink|rm|copy|mkdir/i);
});

test("plan-check's worst-case request count includes retries", () => {
  const plan = {
    preexisting: [], artifacts: { raw: 'out/raw.json' },
    steps: [{ id: 'a', tool: 'src/a.mjs', binaries: [], depends_on: [], inputs: [], outputs: ['raw'],
      permissions: { network: ['boards-api.greenhouse.io'], requests: ['https://boards-api.greenhouse.io/v1/boards/{token}/jobs/{id}'], writes: ['out/raw.json'], claude: false },
      cost: { http_per_board: 3 } }],
    edges: [],
  };
  const opts = budget => ({ budget, permissions: { hosts: ['boards-api.greenhouse.io'], write_roots: ['out/'], protected: [], claude_allowed: false },
    boards: [{ id: 'gh-a', system: 'greenhouse', token: 'a' }], predicates: new Set(), fileExists: () => true, binaryExists: () => true });
  const zero = checkPlan(plan, opts({ ...GOOD, max_http_requests: 3, max_retries: 0 }));
  assert.equal(zero.worst_case.http_requests, 3);
  assert.equal(zero.runnable, true, JSON.stringify(zero.problems));
  const one = checkPlan(plan, opts({ ...GOOD, max_http_requests: 5, max_retries: 1 }));
  assert.equal(one.worst_case.http_requests, 6);
  assert.match(one.problems.map(p => p.detail).join(' '), /6 > budget.max_http_requests 5/);
});
