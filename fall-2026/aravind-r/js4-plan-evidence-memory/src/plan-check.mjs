#!/usr/bin/env node
// plan-check (PLAN.md, "Is this order actually executable?"). Two separate questions:
//   acyclic   - the dependency graph has a topological order (Kahn's algorithm)
//   runnable  - that order can actually run: every input is produced by an UPSTREAM step
//               (an ancestor, not merely an earlier one in some order) or exists before the
//               run; every network host is on the allow-list; every write is under a write
//               root and not a protected file, and covers the step's outputs; claude is
//               allowed where a step calls it; every tool file and binary exists; the
//               worst-case request and claude-call totals fit the budget; and every
//               dependency edge carries an implemented evidence predicate.
// A cyclic plan is never runnable. Nothing here runs a step, sends a request, or writes a file.
//
//   node src/plan-check.mjs [--plan plan.json]
// Exit 0 acyclic and runnable, 3 acyclic but not runnable, 4 cyclic, 2 usage/read error.
import { readFileSync, existsSync, statSync } from 'node:fs';
import { join, resolve, dirname, delimiter, normalize } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { PREDICATES, SYSTEM_HOST } from './edges.mjs';
import { checkRequest as policyCheckRequest } from './policy.mjs';

// Sample ids that satisfy the policy's id patterns, used only to instantiate {id} in a
// declared request shape. Nothing is sent.
const SAMPLE_ID = { greenhouse: '123456', lever: '00000000-0000-4000-8000-000000000000' };

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');

export function topoSort(steps) {
  const ids = new Set(steps.map(s => s.id));
  const indeg = new Map(steps.map(s => [s.id, 0]));
  const next = new Map(steps.map(s => [s.id, []]));
  for (const s of steps) for (const d of s.depends_on ?? []) {
    if (!ids.has(d)) continue; // unknown ids are a runnability problem, reported there
    indeg.set(s.id, indeg.get(s.id) + 1);
    next.get(d).push(s.id);
  }
  const queue = steps.filter(s => indeg.get(s.id) === 0).map(s => s.id); // plan order breaks ties
  const order = [];
  while (queue.length) {
    const id = queue.shift();
    order.push(id);
    for (const n of next.get(id)) { indeg.set(n, indeg.get(n) - 1); if (indeg.get(n) === 0) queue.push(n); }
  }
  if (order.length === steps.length) return { acyclic: true, order, cycle: null };
  // Steps left with indegree > 0 are on a cycle or downstream of one; walk back to a cycle.
  const left = new Set(steps.map(s => s.id).filter(id => !order.includes(id)));
  const dep = new Map(steps.map(s => [s.id, (s.depends_on ?? []).filter(d => left.has(d))]));
  let cur = [...left][0];
  const seen = [];
  while (!seen.includes(cur)) { seen.push(cur); cur = dep.get(cur)[0]; }
  return { acyclic: false, order: null, cycle: seen.slice(seen.indexOf(cur)) };
}

function ancestors(steps) {
  const dep = new Map(steps.map(s => [s.id, s.depends_on ?? []]));
  const memo = new Map();
  const visit = (id, stack = new Set()) => {
    if (memo.has(id)) return memo.get(id);
    const out = new Set();
    if (stack.has(id)) return out; // cycle: topoSort reports it
    stack.add(id);
    for (const d of dep.get(id) ?? []) { if (!dep.has(d)) continue; out.add(d); for (const a of visit(d, stack)) out.add(a); }
    stack.delete(id);
    memo.set(id, out);
    return out;
  };
  return new Map(steps.map(s => [s.id, visit(s.id)]));
}

const norm = p => normalize(p).replace(/\\/g, '/');
const under = (path, root) => root === '' || norm(path) === norm(root).replace(/\/$/, '') || norm(path).startsWith(norm(root).replace(/\/?$/, '/'));

function resolveCost(v, budget, where, problems) {
  if (v === undefined) return 0;
  if (Number.isInteger(v) && v >= 0) return v;
  const m = typeof v === 'string' && /^budget\.([a-z_]+)$/.exec(v);
  if (m && Number.isInteger(budget?.[m[1]])) return budget[m[1]];
  problems.push({ kind: 'budget_infeasible', step: where, detail: `cost ${JSON.stringify(v)} does not resolve to a budget integer` });
  return 0;
}

export function checkRunnable(plan, { budget, permissions, boards, predicates, fileExists, binaryExists, checkRequest = policyCheckRequest }) {
  const problems = [];
  const add = (kind, step, detail) => problems.push({ kind, step, detail });
  const steps = plan.steps ?? [];
  const ids = new Set(steps.map(s => s.id));
  const anc = ancestors(steps);
  const artifacts = plan.artifacts ?? {};

  const producer = new Map();
  for (const s of steps) for (const o of s.outputs ?? []) {
    if (producer.has(o)) add('multiple_producers', s.id, `artifact ${o} is produced by both ${producer.get(o)} and ${s.id}`);
    else producer.set(o, s.id);
  }
  const pre = new Map((plan.preexisting ?? []).map(p => [p.artifact, p]));
  for (const [a, p] of pre) {
    if (!p.optional && !fileExists(p.path)) add('input_missing', null, `pre-existing ${a} (${p.path}) does not exist`);
  }

  const hosts = new Set(permissions?.hosts ?? []);
  const roots = permissions?.write_roots ?? [];
  const protectedPaths = permissions?.protected ?? [];
  let http = 0;
  let claude = 0;
  const nBoards = (boards ?? []).length;

  for (const s of steps) {
    for (const d of s.depends_on ?? []) if (!ids.has(d)) add('unknown_dependency', s.id, `depends on unknown step ${d}`);
    for (const i of s.inputs ?? []) {
      if (pre.has(i)) continue;
      const by = producer.get(i);
      if (by === undefined) add('input_missing', s.id, `input ${i} is produced by no step and does not exist before the run`);
      else if (by === s.id) add('input_not_upstream', s.id, `input ${i} is its own output`);
      else if (!anc.get(s.id).has(by)) add('input_not_upstream', s.id, `input ${i} is produced by ${by}, which is not upstream of ${s.id}: no dependency path makes ${by} finish first`);
    }
    const perm = s.permissions ?? {};
    for (const h of perm.network ?? []) if (!hosts.has(h)) add('host_not_allowed', s.id, `network host ${h} is not on the allow-list`);
    // Fix 4b (PLAN.md Revision 1): every request shape a step declares is instantiated for each
    // board on that host and put through the same checkRequest the run uses. Hosts alone are not enough.
    const reqs = perm.requests ?? [];
    if ((perm.network ?? []).length > 0 && reqs.length === 0) add('request_not_declared', s.id, 'step has network hosts but declares no request shapes');
    for (const tpl of reqs) {
      let host;
      try { host = new URL(tpl.replace(/\{token\}|\{id\}/g, 'x')).hostname; } catch { add('request_not_permitted', s.id, `request shape ${tpl} is not a URL`); continue; }
      if (!(perm.network ?? []).includes(host) || !hosts.has(host)) add('host_not_allowed', s.id, `request shape ${tpl} uses host ${host}, not declared by the step or not on the allow-list`);
      const onHost = (boards ?? []).filter(b => SYSTEM_HOST[b.system] === host);
      for (const b of onHost) {
        const url = tpl.replaceAll('{token}', b.token).replaceAll('{id}', SAMPLE_ID[b.system]);
        const d = checkRequest({ method: 'GET', url, headers: { accept: 'application/json' } });
        if (d.decision !== 'allow') add('request_not_permitted', s.id, `${url} (board ${b.id}) is denied by the policy: ${d.reason}`);
      }
    }
    const writes = perm.writes ?? [];
    for (const w of writes) {
      const prot = protectedPaths.find(p => under(w, p));
      if (prot !== undefined) add('write_not_permitted', s.id, `writes ${w}, which is protected (${prot}): only Aravind changes it, by a commit`);
      else if (!roots.some(r => under(w, r))) add('write_not_permitted', s.id, `writes ${w}, outside the write roots ${roots.join(', ')}`);
    }
    for (const o of s.outputs ?? []) {
      const path = artifacts[o];
      if (path === undefined) add('undeclared_write', s.id, `output ${o} has no path in plan.artifacts`);
      else if (!writes.some(w => under(path, w))) add('undeclared_write', s.id, `output ${o} (${path}) is not covered by the step's declared writes`);
    }
    if (perm.claude && !permissions?.claude_allowed) add('claude_not_allowed', s.id, 'step calls claude -p, but permissions.claude_allowed is false');
    if (s.tool && !fileExists(s.tool)) add('tool_missing', s.id, `tool ${s.tool} does not exist`);
    for (const b of s.binaries ?? []) if (!binaryExists(b)) add('binary_missing', s.id, `binary ${b} is not on the PATH`);
    // Fix 4d: each request may be retried budget.max_retries times, so the worst case counts them.
    http += resolveCost(s.cost?.http_per_board, budget, s.id, problems) * nBoards * (1 + (budget?.max_retries ?? 0));
    claude += resolveCost(s.cost?.claude_per_run, budget, s.id, problems);
  }
  if (http > (budget?.max_http_requests ?? 0)) add('budget_infeasible', null, `worst-case HTTP requests ${http} > budget.max_http_requests ${budget?.max_http_requests}`);
  if (claude > (budget?.max_claude_calls ?? 0)) add('budget_infeasible', null, `worst-case claude calls ${claude} > budget.max_claude_calls ${budget?.max_claude_calls}`);

  // Evidence on every edge: each dependency pair has a plan.edges entry whose predicate exists.
  const edgeKey = (f, t) => `${f}->${t}`;
  const declared = new Map((plan.edges ?? []).map(e => [edgeKey(e.from, e.to), e]));
  const deps = new Set();
  for (const s of steps) for (const d of s.depends_on ?? []) {
    if (!ids.has(d)) continue;
    deps.add(edgeKey(d, s.id));
    const e = declared.get(edgeKey(d, s.id));
    if (!e || !e.predicate) add('edge_without_evidence', s.id, `edge ${d} -> ${s.id} has no evidence predicate`);
  }
  for (const [k, e] of declared) {
    if (!deps.has(k)) add('edge_not_in_graph', e.to, `plan.edges lists ${k}, which is not a dependency`);
    else if (!predicates.has(e.predicate)) add('predicate_not_implemented', e.to, `edge ${k}: predicate ${e.predicate} is not implemented in src/edges.mjs`);
  }
  return { runnable: problems.length === 0, problems, worst_case: { http_requests: http, claude_calls: claude } };
}

export function checkPlan(plan, opts) {
  const t = topoSort(plan.steps ?? []);
  const r = checkRunnable(plan, opts);
  const problems = t.acyclic ? r.problems : [{ kind: 'cycle', step: null, detail: `cycle: ${t.cycle.join(' -> ')} -> ${t.cycle[0]}` }, ...r.problems];
  return { acyclic: t.acyclic, order: t.order, cycle: t.cycle, runnable: t.acyclic && r.runnable, problems, worst_case: r.worst_case };
}

function onPath(bin, pathEnv = process.env.PATH ?? '') {
  return pathEnv.split(delimiter).filter(Boolean).some(d => { try { return statSync(join(d, bin)).isFile(); } catch { return false; } });
}

export function loadAndCheck(planPath, root = dirname(planPath)) {
  const plan = JSON.parse(readFileSync(planPath, 'utf8'));
  const read = p => JSON.parse(readFileSync(join(root, p), 'utf8'));
  const opts = {
    budget: read(plan.config.budget),
    permissions: read(plan.config.permissions),
    boards: read(plan.config.boards),
    predicates: new Set(Object.keys(PREDICATES)),
    fileExists: p => existsSync(join(root, p)),
    binaryExists: b => onPath(b),
  };
  return { plan, result: checkPlan(plan, opts) };
}

// One text form of a result, used by the CLI and by src/preflight.mjs, so the saved output is
// the same thing a person would see.
export function formatResult(plan, r, label = 'plan.json') {
  const out = [`plan: ${label} (plan_version ${plan.plan_version}), ${plan.steps.length} steps, ${(plan.edges ?? []).length} edges`];
  out.push(`acyclic:  ${r.acyclic ? 'YES' : 'NO'}${r.acyclic ? `  order: ${r.order.join(' -> ')}` : `  cycle: ${r.cycle.join(' -> ')}`}`);
  out.push(`runnable: ${r.runnable ? 'YES' : 'NO'}  worst case: ${r.worst_case.http_requests} HTTP requests, ${r.worst_case.claude_calls} claude calls`);
  for (const p of r.problems) out.push(`  - ${p.kind}${p.step ? ` [${p.step}]` : ''}: ${p.detail}`);
  return out.join('\n');
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const { values } = parseArgs({ options: { plan: { type: 'string', default: join(ROOT, 'plan.json') } } });
  let out;
  try { out = loadAndCheck(resolve(values.plan)); } catch (e) { console.error(`plan-check: ${e.message}`); process.exit(2); }
  const { plan, result: r } = out;
  console.log(formatResult(plan, r, values.plan.replace(ROOT + '/', '')));
  process.exit(!r.acyclic ? 4 : r.runnable ? 0 : 3);
}
