// plan-check: acyclic and runnable are reported separately (PLAN.md, "Is this order executable?").
// Every plan here is SYNTHETIC (built for a test), except where a test says it reads plan.json.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { topoSort, checkRunnable, checkPlan } from '../src/plan-check.mjs';
import { checkRequest } from '../src/policy.mjs';

const BUDGET = { max_http_requests: 10, max_claude_calls: 2, wall_seconds: 60, liveness_max_per_board: 3, max_retries: 0 };
const PERMS = { hosts: ['boards-api.greenhouse.io'], write_roots: ['out/'], protected: ['budget.json', 'plan.json'], claude_allowed: true };
const BOARDS = [{ id: 'gh-a', system: 'greenhouse', token: 'a' }];
const PREDICATES = new Set(['P_ab', 'P_bc']);

// a -> b -> c, all evidence present, every tool and binary exists.
function goodPlan() {
  return {
    preexisting: [{ artifact: 'cfg', path: 'budget.json' }],
    artifacts: { cfg: 'budget.json', raw: 'out/raw.json', norm: 'out/norm.json', rep: 'out/rep.json' },
    steps: [
      { id: 'a', tool: 'src/a.mjs', binaries: ['node'], depends_on: [], inputs: ['cfg'], outputs: ['raw'],
        permissions: { network: ['boards-api.greenhouse.io'], requests: ['https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true'], writes: ['out/raw.json'], claude: false }, cost: { http_per_board: 1 } },
      { id: 'b', tool: 'src/b.mjs', binaries: ['node'], depends_on: ['a'], inputs: ['raw'], outputs: ['norm'],
        permissions: { network: [], writes: ['out/norm.json'], claude: false }, cost: { http_per_board: 'budget.liveness_max_per_board' } },
      { id: 'c', tool: 'src/c.mjs', binaries: ['node', 'claude'], depends_on: ['b'], inputs: ['norm'], outputs: ['rep'],
        permissions: { network: [], writes: ['out/rep.json'], claude: true }, cost: { claude_per_run: 'budget.max_claude_calls' } },
    ],
    edges: [{ from: 'a', to: 'b', predicate: 'P_ab' }, { from: 'b', to: 'c', predicate: 'P_bc' }],
  };
}
const opts = over => ({ budget: BUDGET, permissions: PERMS, boards: BOARDS, predicates: PREDICATES,
  fileExists: () => true, binaryExists: () => true, ...over });
const kinds = r => r.problems.map(p => p.kind).sort();

test('topoSort orders a chain and reports it acyclic', () => {
  const r = topoSort(goodPlan().steps);
  assert.equal(r.acyclic, true);
  assert.deepEqual(r.order, ['a', 'b', 'c']);
  assert.equal(r.cycle, null);
});

test('topoSort finds a cycle and names the steps on it', () => {
  const p = goodPlan();
  p.steps[0].depends_on = ['c'];
  const r = topoSort(p.steps);
  assert.equal(r.acyclic, false);
  assert.equal(r.order, null);
  assert.deepEqual([...r.cycle].sort(), ['a', 'b', 'c']);
});

test('the good plan is acyclic AND runnable', () => {
  const r = checkPlan(goodPlan(), opts());
  assert.equal(r.acyclic, true);
  assert.equal(r.runnable, true, JSON.stringify(r.problems));
  assert.deepEqual(r.problems, []);
});

test('a cyclic plan is reported not acyclic and not runnable', () => {
  const p = goodPlan();
  p.steps[0].depends_on = ['c'];
  p.edges.push({ from: 'c', to: 'a', predicate: 'P_ab' });
  const r = checkPlan(p, opts());
  assert.equal(r.acyclic, false);
  assert.equal(r.runnable, false);
  assert.ok(kinds(r).includes('cycle'));
});

// The required case: acyclic is not the same as runnable.
test('ACYCLIC BUT NOT RUNNABLE: an input is produced by a step that is not upstream', () => {
  const p = goodPlan();
  // c now also needs `extra`, produced by d. d hangs off a, so a topological order exists,
  // but nothing makes d finish before c: the order is not guaranteed.
  p.artifacts.extra = 'out/extra.json';
  p.steps.push({ id: 'd', tool: 'src/d.mjs', binaries: ['node'], depends_on: ['a'], inputs: ['raw'], outputs: ['extra'],
    permissions: { network: [], writes: ['out/extra.json'], claude: false }, cost: {} });
  p.edges.push({ from: 'a', to: 'd', predicate: 'P_ab' });
  p.steps[2].inputs.push('extra');
  const r = checkPlan(p, opts());
  assert.equal(r.acyclic, true);
  assert.equal(r.runnable, false);
  assert.deepEqual(kinds(r), ['input_not_upstream']);
  assert.match(r.problems[0].detail, /extra.*d/);
});

test('acyclic but not runnable: an input nobody produces and that does not exist before the run', () => {
  const p = goodPlan();
  p.steps[1].inputs.push('ghost');
  p.artifacts.ghost = 'out/ghost.json';
  const r = checkPlan(p, opts());
  assert.equal(r.acyclic, true);
  assert.deepEqual(kinds(r), ['input_missing']);
});

test('acyclic but not runnable: a pre-existing input file is absent (optional ones may be absent)', () => {
  const p = goodPlan();
  p.preexisting.push({ artifact: 'mem', path: 'state/memory.json', optional: true });
  p.artifacts.mem = 'state/memory.json';
  p.steps[0].inputs.push('mem');
  assert.equal(checkPlan(p, opts({ fileExists: f => f !== 'state/memory.json' })).runnable, true);
  const r = checkPlan(p, opts({ fileExists: f => f !== 'budget.json' }));
  assert.equal(r.acyclic, true);
  assert.deepEqual(kinds(r), ['input_missing']);
});

test('acyclic but not runnable: a network host not on the allow-list', () => {
  const p = goodPlan();
  p.steps[0].permissions.network = ['example.com'];
  const r = checkPlan(p, opts());
  assert.equal(r.acyclic, true);
  // Since fix 4b the step's declared request shape (on a host it no longer declares) is reported too.
  assert.deepEqual([...new Set(kinds(r))], ['host_not_allowed']);
});

test('acyclic but not runnable: a write outside the write roots, to a protected file, or undeclared', () => {
  const p = goodPlan();
  p.steps[0].permissions.writes.push('budget.json');
  p.steps[1].permissions.writes = ['elsewhere/norm.json'];
  const r = checkPlan(p, opts({ permissions: { ...PERMS, write_roots: ['out/', ''] } }));
  assert.equal(r.acyclic, true);
  assert.ok(kinds(r).includes('write_not_permitted'), JSON.stringify(r.problems));
  assert.ok(kinds(r).includes('undeclared_write'), JSON.stringify(r.problems));
  assert.ok(r.problems.some(x => x.kind === 'write_not_permitted' && /budget\.json/.test(x.detail)));
});

test('acyclic but not runnable: a claude step when claude is not allowed', () => {
  const r = checkPlan(goodPlan(), opts({ permissions: { ...PERMS, claude_allowed: false } }));
  assert.equal(r.acyclic, true);
  assert.deepEqual(kinds(r), ['claude_not_allowed']);
});

test('acyclic but not runnable: a missing tool file and a missing binary', () => {
  const r = checkPlan(goodPlan(), opts({ fileExists: f => f !== 'src/b.mjs', binaryExists: b => b !== 'claude' }));
  assert.equal(r.acyclic, true);
  assert.deepEqual(kinds(r), ['binary_missing', 'tool_missing']);
});

test('acyclic but not runnable: worst-case requests exceed the budget', () => {
  // a: 1 per board, b: liveness_max_per_board (3) per board; 2 boards -> 8 > 5.
  const r = checkPlan(goodPlan(), opts({ boards: [...BOARDS, { id: 'gh-b', system: 'greenhouse', token: 'b' }], budget: { ...BUDGET, max_http_requests: 5 } }));
  assert.equal(r.acyclic, true);
  assert.deepEqual(kinds(r), ['budget_infeasible']);
  assert.match(r.problems[0].detail, /8.*5/);
});

test('acyclic but not runnable: worst-case claude calls exceed the budget', () => {
  const p = goodPlan();
  p.steps[2].cost.claude_per_run = 3;
  const r = checkPlan(p, opts());
  assert.deepEqual(kinds(r), ['budget_infeasible']);
});

test('acyclic but not runnable: a dependency edge with no evidence predicate, or one not implemented', () => {
  const p = goodPlan();
  p.edges = [{ from: 'a', to: 'b', predicate: 'P_nope' }];
  const r = checkPlan(p, opts());
  assert.equal(r.acyclic, true);
  assert.deepEqual(kinds(r), ['edge_without_evidence', 'predicate_not_implemented']);
});

test('an edge listed in plan.edges that is not a dependency is reported', () => {
  const p = goodPlan();
  p.edges.push({ from: 'a', to: 'c', predicate: 'P_ab' });
  assert.deepEqual(kinds(checkPlan(p, opts())), ['edge_not_in_graph']);
});

test('an unknown dependency id and a duplicate producer are reported', () => {
  const p = goodPlan();
  p.steps[1].depends_on.push('zzz');
  p.steps[2].outputs.push('raw');
  p.steps[2].permissions.writes.push('out/raw.json');
  assert.deepEqual(kinds(checkPlan(p, opts())), ['multiple_producers', 'unknown_dependency']);
});

test('checkRunnable never mutates the plan', () => {
  const p = goodPlan();
  const before = JSON.stringify(p);
  checkRunnable(p, opts());
  assert.equal(JSON.stringify(p), before);
});

// Fix 4b (PLAN.md Revision 1): request path shapes are checked against the policy, not just hosts.
test('ACYCLIC BUT NOT RUNNABLE: a step needs a request path the policy denies', () => {
  const p = goodPlan();
  p.steps[0].permissions.requests.push('https://boards-api.greenhouse.io/v1/boards/{token}/jobs/{id}/questions');
  const r = checkPlan(p, opts());
  assert.equal(r.acyclic, true);
  assert.equal(r.runnable, false);
  assert.deepEqual(kinds(r), ['request_not_permitted']);
  assert.match(r.problems[0].detail, /jobs\/123456\/questions.*path not on the allow-list/);
});

test('a single-posting liveness request is runnable under the JS4 policy', () => {
  const p = goodPlan();
  p.steps[0].permissions.requests.push('https://boards-api.greenhouse.io/v1/boards/{token}/jobs/{id}');
  assert.equal(checkPlan(p, opts()).runnable, true);
});

test('review counterexample #1 reproduced: under a listing-only policy the liveness request is not runnable', () => {
  const p = goodPlan();
  p.steps[0].permissions.requests.push('https://boards-api.greenhouse.io/v1/boards/{token}/jobs/{id}');
  const listingOnly = req => { const r = checkRequest(req); return r.decision === 'allow' && r.kind !== 'listing' ? { decision: 'deny', reason: 'path not on the allow-list' } : r; };
  const r = checkPlan(p, opts({ checkRequest: listingOnly }));
  assert.equal(r.acyclic, true);
  assert.deepEqual(kinds(r), ['request_not_permitted']);
});

test('a step with network hosts but no declared request shapes is not runnable', () => {
  const p = goodPlan();
  delete p.steps[0].permissions.requests;
  assert.deepEqual(kinds(checkPlan(p, opts())), ['request_not_declared']);
});

test('a request to a host the step did not declare is reported', () => {
  const p = goodPlan();
  p.steps[0].permissions.requests.push('https://api.lever.co/v0/postings/{token}?mode=json');
  assert.ok(kinds(checkPlan(p, opts({ permissions: { ...PERMS, hosts: [...PERMS.hosts, 'api.lever.co'] } }))).includes('host_not_allowed'));
});
