// fetch_listing (plan.json step 3), per board. Live: one GET of the public listing through the
// policy session (allow-list, budget, no identical repeat). SEEDED: copy the saved response named
// in data/seed/SEED-MANIFEST.json (sha256 verified), send nothing, and label it method "seeded"
// with the original fetched_at. Either way the raw body is saved and its sha256 recorded.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { boardUrl } from './policy.mjs';

const sha = b => createHash('sha256').update(b).digest('hex');

function idsOf(system, body) {
  let j;
  try { j = JSON.parse(body); } catch { return { error: 'malformed: body is not JSON' }; }
  const items = system === 'greenhouse' ? j?.jobs : system === 'lever' ? j : null;
  if (!Array.isArray(items)) return { error: `malformed: no ${system === 'greenhouse' ? 'jobs[]' : 'postings array'}` };
  const nullIds = items.filter(x => x?.id === null || x?.id === undefined).length;
  return { ids: items.filter(x => x?.id !== null && x?.id !== undefined).map(x => String(x.id)), raw_count: items.length, null_ids: nullIds };
}

export async function fetchListing({ board, session, runDir, runId, seed = null, now = () => new Date() }) {
  const url = boardUrl(board.system, board.token);
  const raw_file = join('raw', `${board.id}.json`);
  mkdirSync(join(runDir, 'raw'), { recursive: true });
  const base = { board: board.id, system: board.system, url, run_id: runId, raw_file };
  let body, method, fetched_at, status = null;
  if (seed) {
    const manifest = JSON.parse(readFileSync(join(seed.root, 'data', 'seed', 'SEED-MANIFEST.json'), 'utf8'));
    const entry = manifest.raw.find(r => r.board === board.id && r.path.includes(`/${seed.name}/`));
    if (!entry) return { ...base, ok: false, method: 'seeded', ids: [], error: `no seeded response for ${board.id} in ${seed.name}` };
    const buf = readFileSync(join(seed.root, entry.path));
    if (sha(buf) !== entry.sha256) return { ...base, ok: false, method: 'seeded', ids: [], error: `seed file sha256 does not match SEED-MANIFEST` };
    body = buf.toString('utf8'); method = 'seeded'; fetched_at = entry.fetched_at;
    base.seed_source = entry.path;
  } else {
    fetched_at = now().toISOString();
    const r = await session.get({ method: 'GET', url, headers: { accept: 'application/json' } });
    status = r.status ?? null;
    if (r.kind !== 'ok') return { ...base, ok: false, method: 'api', fetched_at, status, ids: [], error: `${r.kind}${r.status ? ` ${r.status}` : ''}${r.reason ? `: ${r.reason}` : ''}${r.budget ? `: ${r.budget}` : ''}` };
    body = r.body; method = 'api';
  }
  writeFileSync(join(runDir, raw_file), body);
  const parsed = idsOf(board.system, body);
  if (parsed.error) return { ...base, ok: false, method, fetched_at, status, sha256: sha(body), ids: [], error: parsed.error };
  return { ...base, ok: true, method, fetched_at, status, sha256: sha(body), ...parsed };
}
