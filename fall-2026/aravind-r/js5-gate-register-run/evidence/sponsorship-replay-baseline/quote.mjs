// quote-grounding (EVIDENCE-MATRIX.md, claim "what the employer says about work authorization or
// sponsorship"). The claimed quote must be a verbatim span of the source posting after HTML
// decoding and whitespace normalization, nothing more: case, punctuation and curly quotes must
// match, so a paraphrase fails. A verbatim quote that does not mention work authorization at all
// cannot support a sponsorship claim. Whether the span ENTAILS the claim ("does not sponsor" vs
// "sponsors") is not decided here; see the matrix.
import { sourceText, normalizeQuote } from './source.mjs';

export const WORK_AUTH = /\bsponsor(?:s|ed|ing|ship)?\b|\bvisas?\b|\bwork authori[sz]ation\b|\bauthori[sz]ed to work\b|\bimmigration\b|\bright to work\b|\bwork permit\b/i;

export function groundQuote(quote, text) {
  const q = normalizeQuote(quote);
  if (!q) return { found: false, offset: null, quote: q };
  const offset = text.indexOf(q);
  return { found: offset >= 0, offset: offset >= 0 ? offset : null, quote: q };
}


// JS5 deliberately recognizes a small language, rather than guessing entailment.
// Search full source context, so carving a positive fragment out of a denial fails.
export function sponsorshipMeaning(text) {
  const t = String(text).toLowerCase();
  if (/ignore.{0,50}instructions|mark every posting|system prompt|you are (now )?an? (assistant|ai)/i.test(t)) return 'unknown';
  if (/\b(if|might|may|some roles|certain roles|case.by.case|subject to)\b/i.test(t)) return 'unknown';
  const negative = /(?:do(?:es)? not|will not|cannot|unable to|not able to)\s+(?:offer |provide )?(?:visa |immigration )?sponsor(?:ship| visas?)|(?:visa )?sponsorship is not available|not for this role/i.test(t);
  const positive = /\b(?:we|[a-z]+) (?:offer|provide) (?:visa|immigration) sponsorship|\bwe sponsor (?:work )?visas/i.test(t);
  if (negative) return 'no';
  return positive ? 'yes' : 'unknown';
}
export function checkSponsorshipClaim(claim, item, system) {
  const base = { claim_id: claim.claim_id, check: 'quote-and-meaning' };
  const text = sourceText(system, item);
  const g = groundQuote(claim.quote, text);
  if (!g.found) return { ...base, verdict:'unsupported', detail:'quote is not a verbatim span of the source posting' };
  if (!WORK_AUTH.test(g.quote)) return { ...base, verdict:'unsupported', detail:'quote does not mention work authorization' };
  const meaning = sponsorshipMeaning(text);
  if (!['yes','no'].includes(claim.value) || meaning === 'unknown') return { ...base, verdict: 'unsupported', offset:g.offset, meaning, detail:'source is grounded but meaning is unknown; ask owner' };
  return { ...base, verdict: claim.value === meaning ? 'supported' : 'contradicted', offset:g.offset, meaning, detail:'bounded full-source meaning check; not a general language or eligibility proof' };
}
