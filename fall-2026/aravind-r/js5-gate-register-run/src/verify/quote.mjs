// Ground a proposed quote in the raw posting, then check bounded role-specific meaning.
import { sourceText, normalizeQuote } from './source.mjs';

export const WORK_AUTH = /\bsponsor(?:s|ed|ing|ship)?\b|\bvisas?\b|\bwork authori[sz]ation\b|\bauthori[sz]ed to work\b|\bimmigration\b|\bright to work\b|\bwork permit\b/i;

export function groundQuote(quote, text) {
  const q = normalizeQuote(quote);
  if (!q) return { found: false, offset: null, quote: q };
  const offset = text.indexOf(q);
  return { found: offset >= 0, offset: offset >= 0 ? offset : null, quote: q };
}


// Distinguish a complete employment statement from a mention of visas in marketing,
// a quoted substring of a refusal, or an offer limited to another role.
const positive = /^we (?:offer|provide) (?:visa|immigration) sponsorship for this (?:role|position)\.?$/i;
const negative = /^(?:we|stripe|spotify) (?:do(?:es)? not|will not|cannot|never) (?:offer |provide )?(?:(?:visa|immigration) sponsorship|sponsor (?:work )?visas?) for this (?:role|position)\.?$/i;

export function sponsorshipMeaning(text) {
  if (typeof text !== 'string' || /ignore.{0,50}instructions|mark every posting|system prompt|you are (now )?an? (assistant|ai)/i.test(text)) return 'unknown';
  const statements = text.split(/(?<=[.!?])\s+|\n+/).map(s => s.trim()).filter(s => WORK_AUTH.test(s));
  if (statements.length === 0) return 'unknown';
  if (statements.every(s => positive.test(s))) return 'yes';
  if (statements.every(s => negative.test(s) || /^(?:we are|stripe is|spotify is) unable to sponsor (?:work )?visas(?: for this (?:role|position))?\.?$/i.test(s))) return 'no';
  return 'unknown';
}

export function checkSponsorshipClaim(claim, item, system) {
  const base = { claim_id: claim.claim_id, check: 'quote-and-meaning' };
  const text = sourceText(system, item);
  const g = groundQuote(claim.quote, text);
  if (!g.found) return { ...base, verdict:'unsupported', detail:'quote is not a verbatim span of the source posting' };
  if (!WORK_AUTH.test(g.quote)) return { ...base, verdict:'unsupported', detail:'quote does not mention work authorization' };
  const meaning = sponsorshipMeaning(text);
  if (!['yes','no'].includes(claim.value) || meaning === 'unknown' || sponsorshipMeaning(g.quote) !== meaning) return { ...base, verdict: 'unsupported', offset:g.offset, meaning, detail:'source is grounded but meaning is unknown; ask owner' };
  return { ...base, verdict: claim.value === meaning ? 'supported' : 'contradicted', offset:g.offset, meaning, detail:'bounded full-source meaning check; not a general language or eligibility proof' };
}
