// The shared, versioned memory of seen postings (plan.json steps read_memory and commit_memory).
//
//   readMemory(path)             null if absent (baseline); otherwise the memory, after checking
//                                schema, version, content hash and provenance (MEMORY_INTEGRITY)
//   writeMemory(path, m, {expectedVersion, runId})
//                                compare-and-swap: under a lock file, if the version on disk is
//                                not expectedVersion, throw STALE_WRITE and write nothing; else
//                                write version expectedVersion + 1 to a temp file and rename it
//                                over the old one (atomic on one filesystem), and keep a copy as
//                                versions/v<N>.json
//   applyRun(memory, run)        pure: what one run's listing, liveness and verdicts do to memory
//
// Every remembered fact carries provenance: {fact, board, url, fetched_at, run_id, method, source_file},
// method in api | seeded | model | check. A seeded run may not overwrite newer memory (review #8).
import { readFileSync, writeFileSync, renameSync, existsSync, mkdirSync, openSync, closeSync, unlinkSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { contentHash } from './canonical.mjs';
import { checkEdge } from './edges.mjs';

export const SCHEMA = 'js4-memory/1';

function err(code, message, extra = {}) {
  const e = new Error(`${code}: ${message}`);
  Object.assign(e, { code }, extra);
  return e;
}

export function emptyMemory() {
  return { schema: SCHEMA, version: 0, content_hash: contentHash({}), postings: {} };
}

function integrity(m, where) {
  if (m?.schema !== SCHEMA) throw err('MEMORY_INTEGRITY', `${where}: schema ${JSON.stringify(m?.schema)} is not ${SCHEMA}`);
  const r = checkEdge('E_memory_read', { memory: m });
  if (!r.ok) throw err('MEMORY_INTEGRITY', `${where}: ${r.failures.join('; ')}`, { failures: r.failures });
}

export function readMemory(path) {
  if (!existsSync(path)) return null;
  let m;
  try { m = JSON.parse(readFileSync(path, 'utf8')); } catch (e) { throw err('MEMORY_INTEGRITY', `${path} does not parse: ${e.message}`); }
  integrity(m, path);
  return m;
}

export function writeMemory(path, next, { expectedVersion, runId, now = () => new Date(), _beforeRename } = {}) {
  if (!Number.isInteger(expectedVersion) || expectedVersion < 0) throw err('MEMORY_INTEGRITY', `expectedVersion ${JSON.stringify(expectedVersion)} is not an integer >= 0`);
  const postings = next.postings ?? {};
  const candidate = {
    schema: SCHEMA,
    version: expectedVersion + 1,
    updated_by_run: runId,
    updated_at: now().toISOString(),
    content_hash: contentHash(postings),
    postings,
  };
  integrity(candidate, 'refusing to write'); // nothing touched yet

  mkdirSync(dirname(path), { recursive: true });
  const lock = `${path}.lock`;
  let fd;
  try { fd = openSync(lock, 'wx'); } catch (e) {
    if (e.code === 'EEXIST') throw err('MEMORY_LOCKED', `${lock} exists: another writer is committing`);
    throw e;
  }
  const tmp = `${path}.tmp-${process.pid}-${Math.random().toString(36).slice(2)}`;
  try {
    const current = existsSync(path) ? readMemory(path).version : 0;
    if (current !== expectedVersion) throw err('STALE_WRITE', `memory is at version ${current}, the writer expected ${expectedVersion}; nothing written`, { expected: expectedVersion, current });
    const text = JSON.stringify(candidate, null, 2) + '\n';
    writeFileSync(tmp, text);
    if (_beforeRename) _beforeRename();
    renameSync(tmp, path);
    const vdir = join(dirname(path), 'versions');
    mkdirSync(vdir, { recursive: true });
    const vtmp = join(vdir, `.v${candidate.version}.tmp-${process.pid}`);
    writeFileSync(vtmp, text);
    renameSync(vtmp, join(vdir, `v${candidate.version}.json`));
    return { version: candidate.version, content_hash: candidate.content_hash };
  } finally {
    if (existsSync(tmp)) unlinkSync(tmp);
    closeSync(fd);
    unlinkSync(lock);
  }
}

export function liveIds(memory, board) {
  return Object.values(memory?.postings ?? {}).filter(p => p.board === board && p.status === 'live').map(p => p.id);
}

const newestFetch = (memory, board) => Object.values(memory.postings).filter(p => p.board === board)
  .flatMap(p => p.provenance.map(x => x.fetched_at)).sort().pop() ?? null;

// Replace the provenance records for the given facts, keep the others.
function withFacts(prev, facts) {
  const names = new Set(facts.map(f => f.fact));
  return [...(prev ?? []).filter(p => !names.has(p.fact)), ...facts];
}

// run: { run_id, method: 'api'|'seeded', fetched_at, liveness_file?, claims_file?,
//        boards: [{ board, ok, url, source_file, postings: [{ id, title, location, url }] }],
//        liveness: [{ board, id, status, http_status, url, checked_at, reason? }],
//        claims: [...], verdicts: [...] }
function applyRunUnordered(memory, run) {
  const m = structuredClone(memory ?? emptyMemory());
  if (run.method === 'seeded') {
    for (const b of run.boards.filter(x => x.ok)) {
      const newest = newestFetch(m, b.board);
      if (newest && newest > run.fetched_at) throw err('SEED_OLDER_THAN_MEMORY', `seeded data for ${b.board} was fetched ${run.fetched_at}, but memory already holds facts fetched ${newest}; a seeded run may not overwrite newer memory`);
    }
  }
  const P = m.postings;
  const liveBy = new Map((run.liveness ?? []).map(r => [`${r.board}:${r.id}`, r]));
  for (const b of run.boards) {
    if (!b.ok) continue; // a failed listing is not evidence about any posting
    const base = { board: b.board, url: b.url, fetched_at: run.fetched_at, run_id: run.run_id, method: run.method, source_file: b.source_file };
    const listed = new Set();
    for (const x of b.postings) {
      const key = `${b.board}:${x.id}`;
      listed.add(key);
      const prev = P[key];
      P[key] = {
        board: b.board, id: String(x.id), title: x.title ?? null, location: x.location ?? null, url: x.url ?? null,
        status: 'live', first_seen_run: prev?.first_seen_run ?? run.run_id, last_seen_run: run.run_id,
        ...(prev?.claims ? { claims: prev.claims } : {}),
        provenance: withFacts(prev?.provenance, [{ fact: 'status', ...base, note: 'in the listing' }, { fact: 'title', ...base }, { fact: 'location', ...base }]),
      };
    }
    // Remembered as live, absent from today's listing: the liveness check decides.
    for (const [key, p] of Object.entries(P)) {
      if (p.board !== b.board || listed.has(key) || p.status !== 'live') continue;
      const r = liveBy.get(key);
      const check = r ? { fact: 'status', board: b.board, url: r.url ?? b.url, fetched_at: r.checked_at, run_id: run.run_id, method: 'check', source_file: run.liveness_file ?? 'liveness.json' } : null;
      if (r?.status === 'gone') P[key] = { ...p, status: 'gone', gone_since_run: run.run_id, provenance: withFacts(p.provenance, [{ ...check, note: `single-posting HTTP ${r.http_status}` }]) };
      else if (r?.status === 'live') P[key] = { ...p, status: 'live', provenance: withFacts(p.provenance, [{ ...check, note: 'absent from listing, single-posting HTTP 200' }]) };
      else P[key] = { ...p, status: 'unconfirmed', provenance: withFacts(p.provenance, [r ? { ...check, note: `absent from listing; liveness unconfirmed: ${r.reason ?? 'no reason'}` } : { fact: 'status', ...base, note: 'absent from listing; not checked (liveness budget)' }]) };
    }
  }
  // Liveness of postings that ARE listed: a 200 adds check provenance; anything else is recorded, never overrides the listing.
  for (const r of run.liveness ?? []) {
    const key = `${r.board}:${r.id}`;
    const p = P[key];
    if (!p || p.last_seen_run !== run.run_id || p.status !== 'live') continue;
    const fact = { fact: 'status_check', board: r.board, url: r.url, fetched_at: r.checked_at, run_id: run.run_id, method: 'check', source_file: run.liveness_file ?? 'liveness.json', note: `${r.status}${r.http_status ? ` (HTTP ${r.http_status})` : ''}${r.reason ? `: ${r.reason}` : ''}` };
    P[key] = { ...p, ...(r.status === 'gone' ? { status: 'unconfirmed' } : {}), provenance: withFacts(p.provenance, [fact]) };
  }
  // Claims and their verdicts, each with its own provenance (model/rule for the claim, check for the verdict).
  const vBy = new Map((run.verdicts ?? []).map(v => [v.claim_id, v]));
  for (const c of run.claims ?? []) {
    const key = `${c.board}:${c.posting_id}`;
    const p = P[key];
    if (!p) continue;
    const v = vBy.get(c.claim_id);
    const claim = { claim_id: c.claim_id, type: c.type, value: c.value ?? null, quote: c.quote ?? null, numbers: c.numbers ?? null, method: c.method, verdict: v?.verdict ?? 'unsupported', check: v?.check ?? null };
    const src = run.boards.find(b => b.board === c.board);
    P[key] = {
      ...p,
      claims: [...(p.claims ?? []).filter(x => x.type !== c.type), claim],
      provenance: withFacts(p.provenance, [
        { fact: `claim:${c.type}`, board: c.board, url: src?.url ?? p.url ?? 'unknown', fetched_at: run.fetched_at, run_id: run.run_id, method: c.method === 'model' ? 'model' : run.method, source_file: run.claims_file ?? 'claims.json', note: `extracted by ${c.method}` },
        { fact: `verdict:${c.type}`, board: c.board, url: src?.url ?? p.url ?? 'unknown', fetched_at: run.fetched_at, run_id: run.run_id, method: 'check', source_file: run.verdicts_file ?? 'verdicts.json', note: `${claim.verdict} by ${claim.check}` },
      ]),
    };
  }
  m.content_hash = contentHash(P);
  return m;
}

// JS5: merging a run is not permission to overwrite a later observation.
// Preserve a complete newer posting, including its title, claims and provenance.
export function applyRun(memory, run) {
  const before = memory ?? emptyMemory();
  const merged = applyRunUnordered(memory, run);
  for (const [key, prev] of Object.entries(before.postings)) {
    const checks = (run.liveness ?? []).filter(r => `${r.board}:${r.id}` === key);
    const oldTime = Math.max(...prev.provenance.map(p => Date.parse(p.fetched_at)));
    const newTime = Math.max(Date.parse(run.fetched_at), ...checks.map(r => Date.parse(r.checked_at)));
    const newer200 = checks.some(r => r.status === 'live' && r.http_status === 200 && Date.parse(r.checked_at) > oldTime);
    if (!Number.isFinite(oldTime) || !Number.isFinite(newTime)) throw err('MEMORY_INTEGRITY', 'invalid observation timestamp');
    if (newTime <= oldTime || (prev.status === 'gone' && !newer200)) merged.postings[key] = structuredClone(prev);
  }
  merged.content_hash = contentHash(merged.postings);
  return merged;
}
