// Evidence on the edges (PLAN.md, "Evidence on the edges"; plan.json "edges"). Each predicate
// takes the hand-off from one step to the next and returns { ok, failures }. A failure names
// the value it saw, so a stranger can re-run the same test on the same files. The runner calls
// checkEdge() before a step consumes its inputs; a failed edge stops that step and everything
// downstream of it (PLAN.md, "Stop conditions").
import { existsSync, readFileSync } from 'node:fs';
import { sha256, contentHash } from './canonical.mjs';
import { checkRequest, BUDGET_RANGES } from './policy.mjs';

// The policy's own reading of a URL: 'posting', 'listing', or null if it would be refused.
const endpointKind = url => { const d = checkRequest({ method: 'GET', url }); return d.decision === 'allow' ? d.kind : null; };

const GH_ID = /^[1-9]\d*$/;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const SHA256 = /^[0-9a-f]{64}$/;
const ISO = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$/;
export const SYSTEM_HOST = { greenhouse: 'boards-api.greenhouse.io', lever: 'api.lever.co' };
export const METHODS = ['api', 'seeded', 'model', 'check'];
export const CLAIM_TYPES = ['location', 'remote', 'sponsorship', 'pay'];
export const CLAIM_METHODS = ['model', 'rule'];
export const DECISIONS = ['keep', 'cannot_tell', 'reject'];
export const LIVENESS = ['live', 'gone', 'unconfirmed'];
export const VERDICTS = ['supported', 'contradicted', 'unsupported'];
export const SUMMARY_COUNTS = ['listed', 'added', 'removed', 'live_checked', 'gone', 'claims_total', 'claims_supported'];
export const PROVENANCE_KEYS = ['board', 'url', 'fetched_at', 'run_id', 'method', 'source_file'];

const isInt = (v, lo, hi) => Number.isInteger(v) && v >= lo && v <= hi;
const show = v => JSON.stringify(v);
const setEq = (a, b) => a.size === b.size && [...a].every(x => b.has(x));
const minus = (a, b) => [...a].filter(x => !b.has(x));
function hostOf(url) { try { return new URL(url).hostname; } catch { return null; } }
function dupes(xs) { const s = new Set(); const d = new Set(); for (const x of xs) (s.has(x) ? d : s).add(x); return [...d]; }

export function provenanceFailures(p, where) {
  const f = [];
  if (!p || typeof p !== 'object') return [`${where}: provenance is not an object`];
  for (const k of PROVENANCE_KEYS) if (typeof p[k] !== 'string' || !p[k]) f.push(`${where}: provenance.${k} missing`);
  if (p.method !== undefined && !METHODS.includes(p.method)) f.push(`${where}: provenance.method ${show(p.method)} not in ${METHODS.join('|')}`);
  if (typeof p.fetched_at === 'string' && !ISO.test(p.fetched_at)) f.push(`${where}: provenance.fetched_at ${show(p.fetched_at)} is not ISO-8601 UTC`);
  return f;
}

// Memory shape shared by E_memory_read and E_commit.
function memoryFailures(m) {
  const f = [];
  if (!m || typeof m !== 'object') return ['memory is not an object'];
  if (!isInt(m.version, 1, Number.MAX_SAFE_INTEGER)) f.push(`memory version ${show(m.version)} is not an integer >= 1`);
  if (!m.postings || typeof m.postings !== 'object' || Array.isArray(m.postings)) return [...f, 'memory has no postings object'];
  if (m.content_hash !== contentHash(m.postings)) f.push(`memory content_hash ${show(m.content_hash)} != sha256(canonical postings) ${contentHash(m.postings)}`);
  for (const [key, p] of Object.entries(m.postings)) {
    if (!Array.isArray(p?.provenance) || p.provenance.length === 0) { f.push(`${key}: no provenance`); continue; }
    p.provenance.forEach((x, i) => f.push(...provenanceFailures(x, `${key} provenance[${i}]`)));
  }
  return f;
}

export const PREDICATES = {
  // load_config -> fetch_listing, read_memory
  E_config({ budget, permissions, boards }) {
    const f = [];
    for (const [k, [lo, hi]] of Object.entries(BUDGET_RANGES)) {
      if (!isInt(budget?.[k], lo, hi)) f.push(`budget.${k} ${show(budget?.[k])} is not an integer in ${lo}..${hi}`);
    }
    const hosts = new Set(permissions?.hosts ?? []);
    if (hosts.size === 0) f.push('permissions.hosts is empty');
    if (!Array.isArray(boards) || boards.length === 0) f.push('no boards configured');
    for (const b of boards ?? []) {
      const h = SYSTEM_HOST[b?.system];
      if (!h) f.push(`board ${show(b?.id)}: unknown system ${show(b?.system)}`);
      else if (!hosts.has(h)) f.push(`board ${b.id}: host ${h} not on the allow-list`);
      if (!/^[a-z0-9-]{1,64}$/.test(b?.token ?? '')) f.push(`board ${show(b?.id)}: token ${show(b?.token)} is not a plain token`);
    }
    return f;
  },

  // fetch_listing -> normalize
  E_raw_listing({ system, path, sha256: expected }) {
    if (!path || !existsSync(path)) return [`raw file ${show(path)} does not exist`];
    const buf = readFileSync(path);
    const f = [];
    // Fix 4h: a missing recorded hash is a failure, not a skipped check.
    if (typeof expected !== 'string' || !SHA256.test(expected)) f.push(`no recorded sha256 for the raw file (got ${show(expected)})`);
    else if (sha256(buf) !== expected) f.push(`raw file sha256 ${sha256(buf)} != recorded ${expected}`);
    let j;
    try { j = JSON.parse(buf.toString('utf8')); } catch { return [...f, 'raw file does not parse as JSON']; }
    const jobs = system === 'greenhouse' ? j?.jobs : system === 'lever' ? j : undefined;
    if (!Array.isArray(jobs)) return [...f, `${system}: no ${system === 'greenhouse' ? 'jobs[]' : 'postings array'}`];
    if (jobs.length < 1) f.push(`${system}: N >= 1 required, got N = 0`);
    const ids = jobs.map(x => (typeof x?.id === 'number' ? String(x.id) : x?.id));
    const re = system === 'greenhouse' ? GH_ID : UUID;
    const bad = jobs.filter(x => !(typeof x?.id === 'string' || typeof x?.id === 'number') || !re.test(String(x.id)) || (system === 'lever' && typeof x.id !== 'string'));
    if (bad.length) f.push(`${bad.length} id(s) fail ${re}, e.g. ${show(bad[0]?.id)}`);
    const d = dupes(ids);
    if (d.length) f.push(`duplicate id(s) ${d.slice(0, 3).map(show).join(', ')}`);
    return f;
  },

  // read_memory -> diff
  E_memory_read({ memory }) {
    if (memory === null) return []; // absent file: first run, a baseline
    return memoryFailures(memory);
  },

  // normalize -> score, diff, verify_claims
  E_normalized({ rawCount, nullIdSkipped, rawSha256, postings }) {
    const f = [];
    if (!Array.isArray(postings)) return ['postings is not an array'];
    if (postings.length !== rawCount - nullIdSkipped) f.push(`count ${postings.length} != raw ${rawCount} - skipped null ids ${nullIdSkipped}`);
    const d = dupes(postings.map(p => p.id));
    if (d.length) f.push(`duplicate posting id(s) ${d.slice(0, 3).map(show).join(', ')}`);
    for (const p of postings) {
      if (typeof p.id !== 'string' || !p.id) f.push(`posting id ${show(p.id)} is not a non-empty string`);
      if (typeof p.board !== 'string' || !p.board) f.push(`posting ${p.id}: board missing`);
      if (typeof p.url !== 'string' || !p.url.startsWith('https://')) f.push(`posting ${p.id}: url ${show(p.url)} is not https`);
      if (p.provenance?.source_sha256 !== rawSha256) f.push(`posting ${p.id}: provenance.source_sha256 ${show(p.provenance?.source_sha256)} != raw ${rawSha256}`);
    }
    return f;
  },

  // score -> extract_claims
  E_scores({ postings, scores, shortlist, maxShortlist, targets = null }) {
    const f = [];
    const ids = new Set(postings.map(p => p.id));
    const scored = new Map(scores.map(s => [s.id, s]));
    const missing = minus(ids, new Set(scored.keys()));
    const extra = minus(new Set(scored.keys()), ids);
    if (missing.length) f.push(`no score for posting(s) ${missing.slice(0, 5).join(', ')}`);
    if (extra.length) f.push(`score(s) for unknown posting(s) ${extra.slice(0, 5).join(', ')}`);
    if (scored.size !== scores.length) f.push('more than one score for a posting');
    for (const s of scores) if (!DECISIONS.includes(s.decision)) f.push(`posting ${s.id}: decision ${show(s.decision)} not in ${DECISIONS.join('|')}`);
    for (const id of shortlist) {
      if (targets) {
        // plan.json 1.2.0, --evidence-targets: any decision, but only committed targets in today's postings
        if (!targets.includes(id)) f.push(`shortlisted ${id} is not in the targets file`);
        if (!ids.has(id)) f.push(`shortlisted target ${id} is not in today's postings`);
        continue;
      }
      const d = scored.get(id)?.decision;
      if (d !== 'keep' && d !== 'cannot_tell') f.push(`shortlisted ${id} has decision ${show(d)}; only keep or cannot_tell may be shortlisted (a reject is not)`);
    }
    if (shortlist.length > maxShortlist) f.push(`shortlist ${shortlist.length} exceeds the budget ${maxShortlist}`);
    return f;
  },

  // extract_claims -> verify_claims
  E_claims({ shortlist, claims }) {
    const f = [];
    const sl = new Set(shortlist);
    const d = dupes(claims.map(c => c.claim_id));
    if (d.length) f.push(`duplicate claim_id(s) ${d.map(show).join(', ')}`);
    // Fix 4h: no silent pass. Every shortlisted posting has at least one claim (the rule extractor
    // always yields a location claim, so an empty list means extraction did not happen).
    if (shortlist.length > 0 && claims.length === 0) f.push(`no claims for a shortlist of ${shortlist.length}`);
    else for (const id of shortlist) if (!claims.some(c => c.posting_id === id)) f.push(`shortlisted posting ${id} has no claim`);
    for (const c of claims) {
      const w = `claim ${show(c.claim_id)}`;
      if (typeof c.claim_id !== 'string' || !c.claim_id) f.push('claim without claim_id');
      if (!sl.has(c.posting_id)) f.push(`${w}: posting ${show(c.posting_id)} is not on the shortlist`);
      if (!CLAIM_TYPES.includes(c.type)) f.push(`${w}: type ${show(c.type)} not in ${CLAIM_TYPES.join('|')}`);
      if (!CLAIM_METHODS.includes(c.method)) f.push(`${w}: method ${show(c.method)} not in ${CLAIM_METHODS.join('|')}`);
      if (c.type === 'sponsorship' && (typeof c.quote !== 'string' || !c.quote.trim())) f.push(`${w}: a sponsorship claim needs a non-empty quote`);
      if (c.type === 'pay' && (!Array.isArray(c.numbers) || c.numbers.length === 0 || !c.numbers.every(Number.isFinite))) f.push(`${w}: a pay claim needs numbers[] of finite numbers`);
    }
    return f;
  },

  // diff -> verify_liveness, commit_memory. Fix 4e (review #3): scoped per board. A board whose
  // listing failed is excluded from both sides: its remembered ids are neither removed nor kept.
  E_diff({ boards, diff }) {
    const f = [];
    if (!Array.isArray(boards) || boards.length === 0) return ['no boards given to recompute the diff'];
    const got = diff?.boards ?? {};
    const excluded = new Set(diff?.excluded ?? []);
    const known = new Set(boards.map(b => b.board));
    for (const k of Object.keys(got)) if (!known.has(k)) f.push(`diff has unknown board ${k}`);
    for (const x of excluded) if (!known.has(x)) f.push(`diff excludes unknown board ${x}`);
    for (const b of boards) {
      if (b.listing_ok !== true) {
        if (got[b.board] !== undefined) f.push(`${b.board}: listing failed, so it must not appear in the diff (no removed, no kept), but it does`);
        if (!excluded.has(b.board)) f.push(`${b.board}: listing failed, so it must be listed in diff.excluded`);
        continue;
      }
      if (excluded.has(b.board)) f.push(`${b.board}: listing succeeded but the board is excluded`);
      const L = new Set(b.listingIds);
      const M = new Set(b.memoryLiveIds);
      const want = { added: new Set(minus(L, M)), removed: new Set(minus(M, L)), kept: new Set([...L].filter(x => M.has(x))) };
      for (const k of Object.keys(want)) {
        const arr = got[b.board]?.[k] ?? [];
        const g = new Set(arr);
        if (!setEq(g, want[k]) || arr.length !== g.size) f.push(`${b.board} ${k}: got ${g.size} id(s), recomputed ${want[k].size} (missing ${minus(want[k], g).slice(0, 3).join(',') || '-'}, extra ${minus(g, want[k]).slice(0, 3).join(',') || '-'})`);
      }
    }
    return f;
  },

  // verify_liveness -> commit_memory
  E_liveness({ toCheck, liveness, hosts }) {
    const f = [];
    const H = new Set(hosts);
    const by = new Map();
    for (const r of liveness) by.set(r.id, [...(by.get(r.id) ?? []), r]);
    for (const id of toCheck) {
      const rs = by.get(id) ?? [];
      if (rs.length !== 1) { f.push(`id ${id}: ${rs.length} liveness record(s), need exactly 1`); continue; }
      const r = rs[0];
      if (!LIVENESS.includes(r.status)) f.push(`id ${id}: status ${show(r.status)} not in ${LIVENESS.join('|')}`);
      // Revision 1: gone only on a 404, live only on a 200, each from the single-posting endpoint.
      // Absence from the listing ("absent") or a refused/failed fetch can only be unconfirmed.
      if (r.status === 'gone' && r.http_status !== 404) f.push(`id ${id}: gone needs HTTP 404 from the single-posting endpoint, got ${show(r.http_status)}${r.reason ? ` (reason ${show(r.reason)})` : ''}`);
      if (r.status === 'live' && r.http_status !== 200) f.push(`id ${id}: live needs HTTP 200, got ${show(r.http_status)}`);
      if ((r.status === 'gone' || r.status === 'live') && endpointKind(r.url) !== 'posting') f.push(`id ${id}: ${r.status} must come from the single-posting endpoint, url ${show(r.url)} is not one`);
      if (r.status === 'unconfirmed' && (typeof r.reason !== 'string' || !r.reason)) f.push(`id ${id}: unconfirmed needs a reason`);
      if (!H.has(hostOf(r.url))) f.push(`id ${id}: url host ${show(hostOf(r.url))} not on the allow-list`);
    }
    return f;
  },

  // verify_claims -> commit_memory
  E_verdicts({ claims, verdicts }) {
    const f = [];
    const by = new Map();
    for (const v of verdicts) by.set(v.claim_id, [...(by.get(v.claim_id) ?? []), v]);
    for (const c of claims) {
      const vs = by.get(c.claim_id) ?? [];
      if (vs.length !== 1) { f.push(`claim ${c.claim_id}: ${vs.length} verdict(s), need exactly 1`); continue; }
      const v = vs[0];
      if (!VERDICTS.includes(v.verdict)) f.push(`claim ${c.claim_id}: verdict ${show(v.verdict)} not in ${VERDICTS.join('|')}`);
      if (typeof v.check !== 'string' || !v.check) f.push(`claim ${c.claim_id}: verdict has no named check`);
      if (c.type === 'sponsorship' && v.verdict === 'supported' && !Number.isInteger(v.offset)) f.push(`claim ${c.claim_id}: a supported quote needs its offset in the source`);
    }
    return f;
  },

  // commit_memory -> summarize
  E_commit({ versionBefore, memoryAfter, runId }) {
    const f = memoryFailures(memoryAfter);
    if (!(memoryAfter?.version > versionBefore)) f.push(`version after ${show(memoryAfter?.version)} is not greater than the version read ${versionBefore}`);
    if (memoryAfter?.updated_by_run !== runId) f.push(`memory updated_by_run ${show(memoryAfter?.updated_by_run)} != this run ${show(runId)}`);
    return f;
  },

  // summarize -> verify_summary
  E_summary({ summary }) {
    const f = [];
    if (typeof summary?.run_id !== 'string' || !summary.run_id) f.push('summary has no run_id');
    for (const k of SUMMARY_COUNTS) if (!isInt(summary?.counts?.[k], 0, Number.MAX_SAFE_INTEGER)) f.push(`summary count ${k} ${show(summary?.counts?.[k])} is not a non-negative integer`);
    return f;
  },

  // verify_summary -> report
  E_summary_checked({ check }) {
    const f = [];
    const mm = Array.isArray(check?.mismatches) ? check.mismatches : null;
    if (mm === null) f.push('check has no mismatches[]');
    for (const m of mm ?? []) f.push(`summary-vs-trace mismatch: ${m.field} trace ${show(m.trace)} summary ${show(m.summary)}`);
    if (check?.ok !== true) f.push('check.ok is not true');
    return f;
  },
};

export function checkEdge(name, ctx) {
  const fn = PREDICATES[name];
  if (typeof fn !== 'function') return { ok: false, failures: [`no predicate named ${show(name)}`] };
  let failures;
  try { failures = fn(ctx ?? {}); } catch (e) { failures = [`predicate ${name} threw: ${e.message}`]; }
  return { ok: failures.length === 0, failures };
}
