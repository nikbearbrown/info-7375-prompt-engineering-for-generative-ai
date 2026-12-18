// verify_liveness (plan.json step 8). A SEPARATE request per posting, to the single-posting
// endpoint, through the policy session (allow-list, budget, no identical repeat). Rule, PLAN.md
// Revision 1: 200 with the same id = live; 404 = gone; anything else (refused, 5xx, 429,
// timeout, a 200 for a different id, a budget cap) = unconfirmed with the reason.
import { postingUrl } from '../policy.mjs';

export async function checkLiveness({ session, board, ids, max, now = () => new Date() }) {
  const out = [];
  let used = 0;
  for (const id of ids) {
    const rec = { board: board.id, id: String(id), endpoint: 'single-posting', checked_at: now().toISOString() };
    let url;
    try { url = postingUrl(board.system, board.token, String(id)); } catch (e) {
      out.push({ ...rec, status: 'unconfirmed', http_status: null, url: null, reason: `invalid id, request refused before sending: ${e.message}` });
      continue;
    }
    rec.url = url;
    if (used >= max) { out.push({ ...rec, status: 'unconfirmed', http_status: null, reason: `budget: liveness_max_per_board ${max} reached, not fetched` }); continue; }
    used++;
    const r = await session.get({ method: 'GET', url, headers: { accept: 'application/json' } });
    if (r.kind === 'ok') {
      let bodyId = null;
      try { bodyId = String(JSON.parse(r.body)?.id); } catch { /* recorded below */ }
      if (bodyId === String(id)) out.push({ ...rec, status: 'live', http_status: r.status });
      else out.push({ ...rec, status: 'unconfirmed', http_status: r.status, reason: `200 but the body id is ${JSON.stringify(bodyId)}, not ${id}` });
    } else if (r.kind === 'http' && r.status === 404) out.push({ ...rec, status: 'gone', http_status: 404 });
    else if (r.kind === 'budget') out.push({ ...rec, status: 'unconfirmed', http_status: null, reason: `budget: ${r.budget} exhausted, not fetched` });
    else if (r.kind === 'denied') out.push({ ...rec, status: 'unconfirmed', http_status: null, reason: `refused by policy: ${r.reason}` });
    else out.push({ ...rec, status: 'unconfirmed', http_status: r.status ?? null, reason: `${r.kind}${r.status ? ` ${r.status}` : ''}${r.error ? `: ${r.error}` : ''}` });
  }
  return out;
}
