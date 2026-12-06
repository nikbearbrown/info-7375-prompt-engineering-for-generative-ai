// extract_claims (plan.json step 6). One tool-less claude -p call per shortlisted posting (src/judge.mjs),
// at most maxCalls, each with a timeout inside the wall-clock budget. The posting goes into the
// prompt ONLY as a JSON string inside <posting_json> ('<' escaped so the text cannot close the
// element); the instructions come from prompts/extract.v1.md, never from the posting. The board and
// posting id of every claim are set here, from the shortlist, never from the model's reply. If
// the call fails, times out, or the reply is malformed or has no valid claim, that posting falls
// back to the rule extractor (method "rule"); the same prompt is never sent again.
import { createHash } from 'node:crypto';

export const CLAIM_TYPES = ['location', 'remote', 'sponsorship', 'pay'];
const MAX_TEXT = 12000;
const sha = s => createHash('sha256').update(s).digest('hex');

export function postingView(p) {
  return { id: p.id, title: p.title ?? null, location: p.location ?? null, workplace_type: p.workplaceType ?? null, text: String(p.text ?? '').slice(0, MAX_TEXT) };
}

export function buildExtractPrompt(template, posting) {
  const json = JSON.stringify(postingView(posting));
  return template.replace('{{POSTING_JSON}}', () => json.replace(/</g, '\\u003c'));
}

const claimId = (p, type) => `${p.board}:${p.id}:${type}`;

export function parseModelClaims(text, posting) {
  const s = String(text ?? '');
  const a = s.indexOf('{'); const b = s.lastIndexOf('}');
  if (a < 0 || b <= a) return { claims: [], dropped: [], error: 'malformed: no JSON object' };
  let j;
  try { j = JSON.parse(s.slice(a, b + 1)); } catch (e) { return { claims: [], dropped: [], error: `malformed: ${e.message}` }; }
  if (!Array.isArray(j?.claims)) return { claims: [], dropped: [], error: 'malformed: no claims[]' };
  const claims = []; const dropped = []; const seen = new Set();
  for (const c of j.claims) {
    const base = { claim_id: claimId(posting, c?.type), board: posting.board, posting_id: String(posting.id), type: c?.type, method: 'model' };
    let ok = CLAIM_TYPES.includes(c?.type) && !seen.has(c.type);
    if (ok && c.type === 'location') ok = typeof c.value === 'string' && c.value.trim() !== '';
    if (ok && c.type === 'remote') ok = typeof c.value === 'boolean';
    if (ok && c.type === 'sponsorship') ok = typeof c.quote === 'string' && c.quote.trim() !== '';
    if (ok && c.type === 'pay') ok = Array.isArray(c.numbers) && c.numbers.length > 0 && c.numbers.every(n => typeof n === 'number' && Number.isFinite(n));
    if (!ok) { dropped.push(c); continue; }
    seen.add(c.type);
    if (c.type === 'location' || c.type === 'remote') claims.push({ ...base, value: c.value });
    if (c.type === 'sponsorship') claims.push({ ...base, value: typeof c.value === 'string' ? c.value : null, quote: c.quote });
    if (c.type === 'pay') claims.push({ ...base, numbers: c.numbers, quote: typeof c.quote === 'string' ? c.quote : null });
  }
  return { claims, dropped, error: null };
}

// The rule extractor: no model. Its own regexes, separate from src/verify/.
const SENT = t => String(t ?? '').split(/(?<=[.!?])\s+|\n+/).map(x => x.trim()).filter(Boolean);
const AUTH = /\b(visas?|immigration|work authori[sz]ation|authori[sz]ed to work|right to work|work permit)\b|\bsponsor\w*\b[^.]{0,40}\b(visas?|immigration|employment|work)\b/i;
const PAYS = /\b(salary|base|pay|compensation)\b/i;
const DOLLARS = /\$\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\s?([kK]))?/g;

export function ruleExtract(p) {
  const out = [{ claim_id: claimId(p, 'location'), board: p.board, posting_id: String(p.id), type: 'location', method: 'rule', value: p.location ?? null }];
  if (p.workplaceType) out.push({ claim_id: claimId(p, 'remote'), board: p.board, posting_id: String(p.id), type: 'remote', method: 'rule', value: String(p.workplaceType).toLowerCase() === 'remote' });
  const sents = SENT(p.text);
  const auth = sents.find(s => AUTH.test(s));
  if (auth) out.push({ claim_id: claimId(p, 'sponsorship'), board: p.board, posting_id: String(p.id), type: 'sponsorship', method: 'rule', value: null, quote: auth });
  const pay = sents.find(s => PAYS.test(s) && /\$\s?\d/.test(s));
  if (pay) {
    const numbers = [...pay.matchAll(DOLLARS)].map(m => Number(m[1].replace(/,/g, '')) * (m[2] ? 1000 : 1));
    if (numbers.length) out.push({ claim_id: claimId(p, 'pay'), board: p.board, posting_id: String(p.id), type: 'pay', method: 'rule', numbers, quote: pay });
  }
  return out;
}

export function extractClaims({ shortlist, template, callClaude, maxCalls, deadline, now = Date.now }) {
  const claims = []; const calls = [];
  for (const p of shortlist) {
    if (calls.length < maxCalls && now() < deadline) {
      const prompt = buildExtractPrompt(template, p);
      const at = new Date(now()).toISOString();
      const res = callClaude(prompt, { deadline });
      const rec = { posting: `${p.board}:${p.id}`, at, prompt_sha256: sha(prompt), timed_out: res.timed_out ?? false, models: res.models ?? [], reply_text: res.text ?? null };
      if (res.error) { calls.push({ ...rec, outcome: `error: ${res.error}` }); claims.push(...ruleExtract(p)); continue; }
      const parsed = parseModelClaims(res.text, p);
      if (parsed.error) { calls.push({ ...rec, outcome: parsed.error }); claims.push(...ruleExtract(p)); continue; }
      if (parsed.claims.length === 0) { calls.push({ ...rec, outcome: 'empty: no valid claim', dropped: parsed.dropped }); claims.push(...ruleExtract(p)); continue; }
      calls.push({ ...rec, outcome: 'ok', dropped: parsed.dropped });
      claims.push(...parsed.claims);
    } else {
      claims.push(...ruleExtract(p));
    }
  }
  return { claims, calls };
}
