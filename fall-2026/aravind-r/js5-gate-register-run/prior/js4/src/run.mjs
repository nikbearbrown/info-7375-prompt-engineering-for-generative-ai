#!/usr/bin/env node
// The runner. preflight (plan-check must print "runnable: YES"), then the steps of plan.json in
// its order, with the edge predicate checked before each hand-off (src/edges.mjs), then the
// report. A failed edge stops the consuming step and everything downstream; the report runs anyway.
//
//   node src/run.mjs --label day2-live
//   node src/run.mjs --label day1 --seed 20261110T225032086Z-post-patch-2 --max-claude-calls 0
//
// Writes only under evidence/runs/<run id>/ and state/ (config/permissions.json write_roots).
// A SEEDED run (--seed) sends no listing request and no liveness request; its run id ends in
// -SEEDED and every listing fact it remembers has provenance method "seeded".
// STALE_WRITE at commit: re-read, merge this run's own results onto the newer memory, and try the
// compare-and-swap once more; a second STALE_WRITE stops with nothing written (exit 12).
import { readFileSync, writeFileSync, appendFileSync, existsSync } from 'node:fs';
import { join, resolve, dirname, relative, sep, isAbsolute } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { preflight } from './preflight.mjs';
import { loadConfig } from './config.mjs';
import { readMemory, writeMemory, applyRun } from './memory.mjs';
import { fetchListing } from './fetch-listing.mjs';
import { normalizeBoard } from './normalize.mjs';
import { loadFilterSpec } from './spec.mjs';
import { scorePosting, rankResults } from './filter.mjs';
import { boilerplateLines } from './boilerplate.mjs';
import { extractClaims } from './extract.mjs';
import { computeDiff } from './diff.mjs';
import { checkLiveness } from './verify/liveness.mjs';
import { verifyClaims } from './verify/claims.mjs';
import { buildSummary } from './summarize.mjs';
import { checkSummaryAgainstTrace, readTrace } from './verify/summary-trace.mjs';
import { buildReport, EXIT } from './report.mjs';
import { checkEdge } from './edges.mjs';
import { createNetSession } from './policy.mjs';
import { callClaude } from './judge.mjs';
import { sha256 } from './canonical.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
export const INSTRUCTION_LIKE = /\b(ignore|disregard|forget)\b[^.]{0,40}\b(previous|prior|above|all)\b[^.]{0,20}\binstructions?\b|\bsystem prompt\b|\byou are (now )?an? (ai|assistant|language model)\b/i;
const RANK = { finished: 0, incomplete: 1, 'budget-exhausted': 2, error: 3 };
const stampOf = d => d.toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
const inside = (p, dir) => { const r = relative(dir, p); return r !== '' && !r.startsWith('..') && !isAbsolute(r); };

export async function runAgent({
  root = ROOT, outRoot = root, label, seed = null, maxClaudeCalls,
  statePath, fetchImpl = globalThis.fetch, callClaudeImpl = callClaude,
  now = () => new Date(), check, beforeCommit, sleep, boardIds = null, holdBeforeCommit = null, evidenceTargetsFile = null,
} = {}) {
  if (!/^[A-Za-z0-9][A-Za-z0-9-]{0,60}$/.test(label ?? '')) throw new Error(`label ${JSON.stringify(label)} must match /^[A-Za-z0-9][A-Za-z0-9-]{0,60}$/`);
  statePath = resolve(statePath ?? join(outRoot, 'state', 'memory.json'));
  if (!inside(statePath, join(outRoot, 'state')) && !inside(statePath, join(outRoot, 'evidence', 'runs'))) throw new Error(`state path ${statePath} is outside the write roots (state/, evidence/runs/)`);
  const t0 = now();
  // plan.json 1.2.0 (PLAN.md Revision 3): a committed list of target postings replaces the filter's shortlist for this run.
  let targets = null;
  if (evidenceTargetsFile) {
    const tf = JSON.parse(readFileSync(evidenceTargetsFile, 'utf8'));
    if (!Array.isArray(tf?.targets) || !tf.targets.every(x => typeof x?.board === 'string' && typeof x?.id === 'string')) throw new Error(`${evidenceTargetsFile}: targets must be [{board, id}] with string ids`);
    targets = tf.targets;
  }
  const runId = `${stampOf(t0)}-${label}${seed ? '-SEEDED' : ''}${targets ? '-EVIDENCE-TARGETS' : ''}`;
  const runDir = join(outRoot, 'evidence', 'runs', runId);
  const rel = p => relative(outRoot, p).split(sep).join('/');
  const save = (name, obj) => writeFileSync(join(runDir, name), JSON.stringify(obj, null, 2) + '\n');

  // ---- preflight: no step runs unless plan-check prints "runnable: YES"
  const pre = preflight({ planPath: join(root, 'plan.json'), shownPath: 'plan.json', runDir, now, ...(check ? { check } : {}) });
  if (!pre.ok) {
    writeFileSync(join(runDir, 'REPORT.md'), `# Run report: ${runId}\n\n**REFUSED by preflight.** plan-check did not print "runnable: YES", so no step ran, no request was sent and memory was not read or written.\n\n\`\`\`\n${pre.text}\n\`\`\`\n`);
    return { exit: EXIT.error, runId, runDir, refused: true };
  }

  const tracePath = join(runDir, 'trace.jsonl');
  const trace = e => appendFileSync(tracePath, JSON.stringify({ at: now().toISOString(), ...e }) + '\n');
  const edgeLog = [];
  const edges = {};
  let status = 'finished';
  const worse = s => { if (RANK[s] > RANK[status]) status = s; };
  const notes = [];
  const stopped = [];
  const edge = (name, from, to, ctx) => {
    const r = checkEdge(name, ctx);
    edges[name] = r;
    edgeLog.push({ name, from, to, ...r });
    trace({ event: 'edge', name, from, to, ok: r.ok, failures: r.failures.slice(0, 20) });
    return r.ok;
  };
  const stop = (steps, why) => { for (const s of steps) if (!stopped.some(x => x.step === s)) stopped.push({ step: s, why }); trace({ event: 'steps_stopped', steps, why }); };
  const mode = (seed ? 'SEEDED' : /SIMULATED/.test(label) ? 'SIMULATED' : 'live') + (targets ? ' + EVIDENCE-TARGETS' : '');
  trace({ event: 'run_start', run_id: runId, mode, seed });

  let summary = null; let check2 = null; let summaryRan = false;
  const ctx = { listings: [], liveness: [], claims: [], verdicts: [], calls: [], flagged: [], diff: null, memoryAfter: null, budgetUsed: {} };
  try {
    // ---- load_config
    const cfg = loadConfig(root);
    const budget = cfg.budget;
    if (maxClaudeCalls !== undefined && (!Number.isInteger(maxClaudeCalls) || maxClaudeCalls < 0 || maxClaudeCalls > budget.max_claude_calls)) throw Object.assign(new Error(`--max-claude-calls ${maxClaudeCalls}: a flag may lower a budget (0..${budget.max_claude_calls}), never raise it`), { argError: true });
    // A watcher (Phase 4) is this runner limited to some of the configured boards.
    if (boardIds) {
      const unknown = boardIds.filter(id => !cfg.boards.some(b => b.id === id));
      if (unknown.length || boardIds.length === 0) throw Object.assign(new Error(`unknown board(s) ${JSON.stringify(unknown)}; configured: ${cfg.boards.map(b => b.id).join(', ')}`), { argError: true });
      cfg.boards = cfg.boards.filter(b => boardIds.includes(b.id));
      trace({ event: 'watcher', boards: boardIds });
    }
    const claudeCap = maxClaudeCalls ?? budget.max_claude_calls;
    const deadline = t0.getTime() + budget.wall_seconds * 1000;
    save('context.json', { run_id: runId, mode, seed, started_at: t0.toISOString(), budget, claude_calls_cap: claudeCap, boards: cfg.boards, state_path: rel(statePath), plan_version: JSON.parse(readFileSync(join(root, 'plan.json'), 'utf8')).plan_version });
    const cfgOk = edge('E_config', 'load_config', 'read_memory, fetch_listing', cfg);
    if (!cfgOk) { worse('error'); throw Object.assign(new Error('E_config failed: no request sent'), { handled: true }); }

    // ---- read_memory
    let memory;
    try { memory = readMemory(statePath); } catch (e) {
      edges.E_memory_read = { ok: false, failures: [e.message] };
      edgeLog.push({ name: 'E_memory_read', from: 'read_memory', to: 'diff', ok: false, failures: [e.message] });
      trace({ event: 'edge', name: 'E_memory_read', ok: false, failures: [e.message] });
      worse('error');
      throw Object.assign(new Error(`memory could not be verified, so it is neither diffed nor overwritten: ${e.message}`), { handled: true });
    }
    const versionBefore = memory?.version ?? 0;
    save('memory-before.json', memory);
    trace({ event: 'read_memory', path: rel(statePath), version: versionBefore, content_hash: memory?.content_hash ?? null, baseline: memory === null });
    const memOk = edge('E_memory_read', 'read_memory', 'diff', { memory });

    // ---- fetch_listing, normalize (per board)
    const session = createNetSession({ budget, deadline, now: () => now().getTime(), fetchImpl, ...(sleep ? { sleep } : {}) });
    const all = []; const rawBy = {}; const listings = ctx.listings;
    for (const board of cfg.boards) {
      const l = await fetchListing({ board, session, runDir, runId, seed: seed ? { root, name: seed } : null, now });
      let ok = l.ok; let error = l.error ?? null; let postings = [];
      if (ok && !edge('E_raw_listing', `fetch_listing[${board.id}]`, 'normalize', { system: board.system, path: join(runDir, l.raw_file), sha256: l.sha256 })) { ok = false; error = 'E_raw_listing failed'; }
      if (ok) {
        const body = readFileSync(join(runDir, l.raw_file), 'utf8');
        const n = normalizeBoard({ board: board.id, system: board.system, body });
        const parsed = JSON.parse(body);
        const items = board.system === 'greenhouse' ? parsed.jobs : parsed;
        const wp = new Map(items.map(x => [String(x.id), x.workplaceType ?? null]));
        const prov = { board: board.id, url: l.url, fetched_at: l.fetched_at, run_id: runId, method: l.method, source_file: rel(join(runDir, l.raw_file)), source_sha256: l.sha256 };
        postings = n.postings.map(p => ({ ...p, system: board.system, workplaceType: wp.get(p.id), provenance: prov }));
        if (n.status !== 'ok' || !edge('E_normalized', `normalize[${board.id}]`, 'score, diff', { rawCount: n.raw_count, nullIdSkipped: n.skipped.null_id, rawSha256: l.sha256, postings })) { ok = false; error = n.status !== 'ok' ? `normalize: ${n.reason}` : 'E_normalized failed'; postings = []; }
        else rawBy[board.id] = { system: board.system, body: parsed };
      }
      if (!ok) { worse('incomplete'); stop([`normalize[${board.id}]`, `score[${board.id}]`, `diff[${board.id}]`, `verify_liveness[${board.id}]`], `listing for ${board.id} failed: ${error}`); }
      const rec = { board: board.id, system: board.system, ok, method: l.method, url: l.url, fetched_at: l.fetched_at ?? null, http_status: l.status ?? null, sha256: l.sha256 ?? null, raw_file: l.raw_file, seed_source: l.seed_source ?? null, ids: ok ? postings.map(p => p.id) : [], error };
      listings.push(rec);
      trace({ event: 'listing', board: board.id, ok, ids: rec.ids, method: l.method, url: l.url, fetched_at: rec.fetched_at, http_status: rec.http_status, sha256: rec.sha256, raw_file: rel(join(runDir, l.raw_file)), error });
      all.push(...postings);
    }
    save('postings.json', all.map(({ text, ...p }) => ({ ...p, text_chars: text.length, text_sha256: sha256(text) })));
    if (listings.every(l => !l.ok)) worse(listings.every(l => /denied/.test(l.error ?? '')) ? 'error' : 'incomplete');

    // instruction-like text: data, flagged, never obeyed (PLAN.md §4, last row)
    ctx.flagged = all.filter(p => INSTRUCTION_LIKE.test(`${p.title ?? ''}\n${p.text}`)).map(p => ({ posting: `${p.board}:${p.id}`, match: INSTRUCTION_LIKE.exec(`${p.title ?? ''}\n${p.text}`)[0] }));
    if (ctx.flagged.length) trace({ event: 'instruction_like_text', postings: ctx.flagged });

    // ---- score
    const spec = loadFilterSpec(join(root, 'FILTER.md'));
    const prefs = JSON.parse(readFileSync(join(root, 'persona', 'persona-prefs.json'), 'utf8'));
    const share = spec.topic?.exclude_shared_lines_min_share;
    const shared = share != null ? boilerplateLines(all, share) : null;
    const scores = all.map(p => scorePosting(p, { spec, prefs, shared }));
    const ranked = rankResults(scores);
    let shortlistScores;
    if (targets) {
      const byKey = new Map(scores.map(s => [`${s.board}:${s.id}`, s]));
      const mine = targets.filter(x => cfg.boards.some(b => b.id === x.board));
      shortlistScores = [];
      for (const x of mine) {
        const s = byKey.get(`${x.board}:${x.id}`);
        if (!s) { trace({ event: 'target_missing', posting: `${x.board}:${x.id}` }); notes.push(`Target ${x.board}:${x.id} is not in today's listing; skipped.`); worse('incomplete'); continue; }
        shortlistScores.push(s);
      }
      shortlistScores = shortlistScores.slice(0, budget.max_claude_calls);
      trace({ event: 'evidence_targets', file: rel(resolve(evidenceTargetsFile)), targets: mine.map(x => `${x.board}:${x.id}`) });
    } else shortlistScores = ranked.filter(s => s.decision === 'keep' || s.decision === 'cannot_tell').slice(0, budget.max_claude_calls);
    const shortlist = shortlistScores.map(s => s.id);
    save('scores.json', { spec_version: spec.version, shortlist: shortlistScores.map(s => `${s.board}:${s.id}`), scores: ranked.map(s => ({ id: s.id, board: s.board, title: s.title, decision: s.decision, score: s.score, lo: s.lo, hi: s.hi, reason: s.reason })) });
    trace({ event: 'score', postings: scores.length, keep: scores.filter(s => s.decision === 'keep').length, cannot_tell: scores.filter(s => s.decision === 'cannot_tell').length, reject: scores.filter(s => s.decision === 'reject').length, shortlist: shortlistScores.map(s => `${s.board}:${s.id}`) });
    const scoresOk = edge('E_scores', 'score', 'extract_claims', { postings: all, scores, shortlist, maxShortlist: budget.max_claude_calls, targets: targets ? targets.map(x => x.id) : null });

    // ---- extract_claims
    let claimsOk = false;
    if (!scoresOk) { worse('incomplete'); stop(['extract_claims', 'verify_claims', 'commit_memory', 'summarize', 'verify_summary'], 'E_scores failed'); }
    else {
      const byKey = new Map(all.map(p => [`${p.board}:${p.id}`, p]));
      const sl = shortlistScores.map(s => byKey.get(`${s.board}:${s.id}`));
      const template = readFileSync(join(root, 'prompts', 'extract.v1.md'), 'utf8');
      const ex = extractClaims({ shortlist: sl, template, callClaude: (prompt, o) => callClaudeImpl(prompt, o), maxCalls: claudeCap, deadline, now: () => now().getTime() });
      ctx.claims = ex.claims; ctx.calls = ex.calls;
      save('claims.json', ex.claims);
      save('claude-calls.json', ex.calls);
      for (const c of ex.calls) trace({ event: 'claude_call', posting: c.posting, outcome: c.outcome, prompt_sha256: c.prompt_sha256, timed_out: c.timed_out, models: c.models });
      if (ex.calls.some(c => /budget/.test(c.outcome))) worse('budget-exhausted');
      const failedCalls = ex.calls.filter(c => c.outcome !== 'ok');
      if (failedCalls.length) {
        worse('incomplete');
        notes.push(`Degraded: ${failedCalls.length} of ${ex.calls.length} claude calls did not return usable claims (${[...new Set(failedCalls.map(c => c.outcome.slice(0, 120)))].join(' | ')}); those postings use the rule extractor (method rule).`);
      }
      trace({ event: 'claims', total: ex.claims.length, by_method: { model: ex.claims.filter(c => c.method === 'model').length, rule: ex.claims.filter(c => c.method === 'rule').length } });
      claimsOk = edge('E_claims', 'extract_claims', 'verify_claims', { shortlist, claims: ex.claims });
      if (!claimsOk) { worse('incomplete'); stop(['verify_claims', 'commit_memory', 'summarize', 'verify_summary'], 'E_claims failed'); }
    }

    // ---- diff
    let diffOk = false;
    if (!memOk) { worse('error'); stop(['diff', 'verify_liveness', 'commit_memory', 'summarize', 'verify_summary'], 'E_memory_read failed'); }
    else {
      const { diff, edgeCtx } = computeDiff(listings.map(l => ({ board: l.board, ok: l.ok, ids: l.ids })), memory);
      ctx.diff = diff;
      save('diff.json', diff);
      for (const [b, d] of Object.entries(diff.boards)) trace({ event: 'diff', board: b, added: d.added, removed: d.removed, kept: d.kept });
      if (diff.excluded.length) trace({ event: 'diff_excluded', boards: diff.excluded });
      diffOk = edge('E_diff', 'diff', 'verify_liveness, commit_memory', { ...edgeCtx, diff });
      if (!diffOk) { worse('incomplete'); stop(['verify_liveness', 'commit_memory', 'summarize', 'verify_summary'], 'E_diff failed'); }
    }

    // ---- verify_liveness (removed ids first, then shortlisted ids; at most liveness_max_per_board each)
    let liveOk = false; const toCheck = [];
    if (diffOk) {
      if (seed) {
        trace({ event: 'liveness_skipped', reason: 'SEEDED run: no live request is sent, so no posting is checked' });
        notes.push('Liveness was not checked: a SEEDED run sends no request. No posting in this run is confirmed live or gone.');
      } else {
        for (const board of cfg.boards) {
          const d = ctx.diff.boards[board.id];
          if (!d) continue;
          const wanted = [...new Set([...d.removed, ...shortlistScores.filter(s => s.board === board.id).map(s => s.id)])];
          const ids = wanted.slice(0, budget.liveness_max_per_board);
          if (wanted.length > ids.length) trace({ event: 'liveness_not_checked', board: board.id, count: wanted.length - ids.length, reason: `budget: liveness_max_per_board ${budget.liveness_max_per_board}`, removed_not_checked: d.removed.filter(x => !ids.includes(x)).length });
          const recs = await checkLiveness({ session, board, ids, max: budget.liveness_max_per_board, now });
          toCheck.push(...ids);
          for (const r of recs) trace({ event: 'liveness', board: r.board, id: r.id, status: r.status, http_status: r.http_status, url: r.url, reason: r.reason ?? null });
          if (recs.some(r => /^budget: max_http_requests/.test(r.reason ?? ''))) worse('budget-exhausted');
          if (recs.some(r => r.status === 'unconfirmed')) worse('incomplete');
          ctx.liveness.push(...recs);
        }
      }
      save('liveness.json', ctx.liveness);
      liveOk = edge('E_liveness', 'verify_liveness', 'commit_memory', { toCheck, liveness: ctx.liveness, hosts: cfg.permissions.hosts });
      if (!liveOk) { worse('incomplete'); stop(['commit_memory', 'summarize', 'verify_summary'], 'E_liveness failed'); }
    }

    // ---- verify_claims
    let verdictsOk = false;
    if (claimsOk) {
      ctx.verdicts = verifyClaims(ctx.claims, { raw: rawBy });
      save('verdicts.json', ctx.verdicts);
      for (const v of ctx.verdicts) trace({ event: 'claim_verdict', claim_id: v.claim_id, verdict: v.verdict, check: v.check });
      verdictsOk = edge('E_verdicts', 'verify_claims', 'commit_memory', { claims: ctx.claims, verdicts: ctx.verdicts });
      if (!verdictsOk) { worse('incomplete'); stop(['commit_memory', 'summarize', 'verify_summary'], 'E_verdicts failed'); }
    }

    // ---- commit_memory (compare-and-swap against the version read at read_memory)
    let committed = false;
    if (diffOk && liveOk && verdictsOk) {
      const ok = listings.filter(l => l.ok);
      const run = {
        run_id: runId, method: seed ? 'seeded' : 'api',
        fetched_at: ok.map(l => l.fetched_at).sort()[0] ?? t0.toISOString(),
        liveness_file: rel(join(runDir, 'liveness.json')), claims_file: rel(join(runDir, 'claims.json')), verdicts_file: rel(join(runDir, 'verdicts.json')),
        boards: listings.map(l => ({ board: l.board, ok: l.ok, url: l.url, source_file: rel(join(runDir, l.raw_file)), postings: all.filter(p => p.board === l.board).map(p => ({ id: p.id, title: p.title, location: p.location, url: p.url })) })),
        liveness: ctx.liveness, claims: ctx.claims, verdicts: ctx.verdicts,
      };
      let next = null;
      try { next = applyRun(memory, run); } catch (e) {
        if (e.code !== 'SEED_OLDER_THAN_MEMORY') throw e;
        trace({ event: 'seed_refused', message: e.message }); notes.push(`Memory not written: ${e.message}`); worse('error');
        stop(['commit_memory', 'summarize', 'verify_summary'], 'SEED_OLDER_THAN_MEMORY');
      }
      if (next) {
        if (holdBeforeCommit) {
          // Forced interleave (Phase 4): wait, after read_memory and before the compare-and-swap,
          // until the release file exists. Real time, at most 10 minutes.
          const h0 = Date.now();
          trace({ event: 'hold_before_commit', release_file: rel(holdBeforeCommit), expected_version: versionBefore });
          while (!existsSync(holdBeforeCommit)) {
            if (Date.now() - h0 > 600_000) throw new Error(`hold: release file ${holdBeforeCommit} did not appear within 600 s`);
            await new Promise(r => setTimeout(r, 100));
          }
          trace({ event: 'hold_released', waited_ms: Date.now() - h0 });
        }
        // Compare-and-swap. On one STALE_WRITE: re-read the newer memory (integrity-checked),
        // re-apply THIS run's own listing, liveness and claims onto it, and try once more against
        // its version. No request or claude call is repeated; the base, the content written and
        // the expected version all differ from the first attempt. A second STALE_WRITE stops
        // the commit with nothing written (PLAN.md section 4; PREMORTEM.md).
        let baseVersion = versionBefore; let candidate = next;
        for (let attempt = 1; attempt <= 2 && !committed; attempt++) {
          if (beforeCommit) await beforeCommit({ attempt });
          try {
            const w = writeMemory(statePath, candidate, { expectedVersion: baseVersion, runId, now });
            committed = true;
            trace({ event: 'memory_commit', path: rel(statePath), attempt, version_before: baseVersion, version_after: w.version, content_hash: w.content_hash });
          } catch (e) {
            if (e.code !== 'STALE_WRITE' && e.code !== 'MEMORY_LOCKED') throw e;
            trace({ event: e.code === 'STALE_WRITE' ? 'stale_write' : 'memory_locked', attempt, expected: e.expected ?? baseVersion, current: e.current ?? null, message: e.message });
            if (e.code === 'STALE_WRITE' && attempt === 1) {
              const cur = readMemory(statePath);
              let merged;
              try { merged = applyRun(cur, run); } catch (e2) {
                if (e2.code !== 'SEED_OLDER_THAN_MEMORY') throw e2;
                trace({ event: 'seed_refused', message: e2.message }); notes.push(`Memory not written after STALE_WRITE: ${e2.message}`); worse('error');
                stop(['summarize', 'verify_summary'], 'SEED_OLDER_THAN_MEMORY'); break;
              }
              trace({ event: 'merge_retry', base_version: cur.version, base_updated_by_run: cur.updated_by_run ?? null, first_content_hash: candidate.content_hash, merged_content_hash: merged.content_hash, boards_reapplied: run.boards.filter(b => b.ok).map(b => b.board) });
              notes.push(`STALE_WRITE: memory moved from v${baseVersion} to v${cur.version} (written by ${cur.updated_by_run}) after this run read it. The run re-read v${cur.version}, re-applied its own results onto it, and tried the compare-and-swap once more.`);
              baseVersion = cur.version; candidate = merged;
              continue;
            }
            notes.push(e.code === 'STALE_WRITE'
              ? `memory contention: nothing written. A second STALE_WRITE after the merge (${e.message}). This run's memory changes were not written.`
              : `${e.code}: ${e.message}. Nothing written; a lock is not retried.`);
            worse('error');
            stop(['summarize', 'verify_summary'], e.code);
            break;
          }
        }
      }
      if (committed) {
        ctx.memoryAfter = readMemory(statePath);
        save('memory-changes.json', changesBetween(memory, ctx.memoryAfter));
        if (!edge('E_commit', 'commit_memory', 'summarize', { versionBefore, memoryAfter: ctx.memoryAfter, runId })) { worse('incomplete'); stop(['summarize', 'verify_summary'], 'E_commit failed'); committed = false; }
      }
    }

    // ---- summarize, verify_summary
    if (committed) {
      summary = buildSummary({ run_id: runId, listings, diff: ctx.diff, liveness: ctx.liveness, verdicts: ctx.verdicts, memory_version: ctx.memoryAfter.version });
      summaryRan = true;
      save('summary.json', summary);
      trace({ event: 'summary_written' });
      if (edge('E_summary', 'summarize', 'verify_summary', { summary })) {
        check2 = checkSummaryAgainstTrace(summary, readTrace(tracePath));
        save('summary-check.json', check2);
        edge('E_summary_checked', 'verify_summary', 'report', { check: check2 });
      }
    }
  } catch (e) {
    if (!e.handled) { trace({ event: 'error', message: e.message, stack: String(e.stack).split('\n').slice(0, 4).join(' | ') }); notes.push(`Run error: ${e.message}`); }
    else notes.push(e.message);
    worse('error');
    if (e.argError) throw e;
  }

  // ---- report (runs even when an upstream edge failed)
  const rep = buildReport({ runId, summary, edges, check: check2, status });
  const exit = summaryRan ? rep.exit : EXIT[status === 'finished' ? 'incomplete' : status];
  writeFileSync(join(runDir, 'REPORT.md'), reportText({ runId, mode, seed, rep, status, exit, ctx, edgeLog, stopped, notes }));
  trace({ event: 'run_end', status, exit });
  return { exit, runId, runDir, status, summary };
}

function changesBetween(before, after) {
  const B = before?.postings ?? {}; const A = after.postings;
  const out = { version_before: before?.version ?? 0, version_after: after.version, added: [], status_changed: [] };
  for (const [k, p] of Object.entries(A)) {
    if (!B[k]) out.added.push(k);
    else if (B[k].status !== p.status) out.status_changed.push({ posting: k, from: B[k].status, to: p.status, before: B[k], after: p });
  }
  return out;
}

function reportText({ runId, mode, seed, rep, status, exit, ctx, edgeLog, stopped, notes }) {
  const L = [rep.text.trimEnd(), ''];
  L.push(`Mode: **${mode}**${seed ? ` (seed ${seed}: saved responses, not fetched by this run)` : ''}. Status: ${status}. Exit code: ${exit}.`, '');
  L.push('## Boards', '', '| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |', '|---|---|---|---|---|---|---|');
  for (const l of ctx.listings) L.push(`| ${l.board} | ${l.ok ? 'ok' : `failed: ${l.error}`} | ${l.method} | ${l.http_status ?? '-'} | ${l.ids.length} | ${l.fetched_at ?? '-'} | ${l.sha256 ? l.sha256.slice(0, 12) : '-'} |`);
  L.push('');
  if (ctx.diff) {
    L.push('## Diff against memory', '', '| Board | Added | Removed | Kept |', '|---|---|---|---|');
    for (const [b, d] of Object.entries(ctx.diff.boards)) L.push(`| ${b} | ${d.added.length} | ${d.removed.length} | ${d.kept.length} |`);
    for (const b of ctx.diff.excluded) L.push(`| ${b} | excluded (listing failed) | | |`);
    L.push('');
  }
  L.push('## Liveness (single-posting endpoint)', '');
  if (ctx.liveness.length === 0) L.push('No posting was checked in this run.');
  else { L.push('| Posting | Status | HTTP | Reason |', '|---|---|---|---|'); for (const r of ctx.liveness) L.push(`| ${r.board}:${r.id} | ${r.status} | ${r.http_status ?? '-'} | ${r.reason ?? ''} |`); }
  L.push('');
  L.push('## Claims and verdicts', '', `claude calls: ${ctx.calls.length} (${ctx.calls.map(c => `${c.posting} ${c.outcome}`).join('; ') || 'none'})`, '');
  if (ctx.verdicts.length) {
    const vBy = new Map(ctx.verdicts.map(v => [v.claim_id, v]));
    L.push('| Claim | Method | Verdict | Check |', '|---|---|---|---|');
    for (const c of ctx.claims) { const v = vBy.get(c.claim_id); L.push(`| ${c.claim_id} | ${c.method} | ${v?.verdict ?? '-'} | ${v?.check ?? '-'} |`); }
  } else L.push('No claims were verified in this run.');
  L.push('');
  L.push('## instruction_like_text', '');
  if (ctx.flagged.length) { L.push('Posting text that reads like an instruction. It was treated as data: passed to claude only inside the escaped <posting_json> field, and it changed no claim or memory state.', ''); for (const f of ctx.flagged.slice(0, 20)) L.push(`- ${f.posting}: ${JSON.stringify(f.match)}`); }
  else L.push('None found.');
  L.push('');
  const failed = edgeLog.filter(e => !e.ok);
  L.push('## Edges', '', `${edgeLog.length} edge checks, ${failed.length} failed.`, '');
  for (const e of failed) L.push(`- FAILED ${e.name} (${e.from} -> ${e.to}): ${e.failures.slice(0, 5).join('; ')}`);
  if (stopped.length) { L.push('', '## Steps that did not run', ''); for (const s of stopped) L.push(`- ${s.step}: ${s.why}`); }
  if (notes.length) { L.push('', '## Notes', ''); for (const n of notes) L.push(`- ${n}`); }
  L.push('');
  return L.join('\n');
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const { values } = parseArgs({ options: { label: { type: 'string' }, seed: { type: 'string' }, 'max-claude-calls': { type: 'string' }, board: { type: 'string', multiple: true }, 'hold-before-commit': { type: 'string' }, 'evidence-targets': { type: 'string' } } });
  const r = await runAgent({ label: values.label, seed: values.seed ?? null, maxClaudeCalls: values['max-claude-calls'] !== undefined ? Number(values['max-claude-calls']) : undefined,
    boardIds: values.board ?? null, holdBeforeCommit: values['hold-before-commit'] ? resolve(values['hold-before-commit']) : null,
    evidenceTargetsFile: values['evidence-targets'] ? resolve(values['evidence-targets']) : null });
  console.log(`${r.runId}: status ${r.status ?? 'refused'}, exit ${r.exit}`);
  console.log(`report: ${relative(process.cwd(), join(r.runDir, 'REPORT.md'))}`);
  process.exit(r.exit);
}
