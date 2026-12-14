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

export function checkSponsorshipClaim(claim, item, system) {
  const base = { claim_id: claim.claim_id, check: 'quote-grounding' };
  const g = groundQuote(claim.quote, sourceText(system, item));
  if (!g.found) return { ...base, verdict: 'unsupported', detail: `quote is not a verbatim span of the source posting: ${JSON.stringify(g.quote.slice(0, 160))}` };
  if (!WORK_AUTH.test(g.quote)) return { ...base, verdict: 'unsupported', offset: g.offset, detail: 'quote is verbatim but does not mention sponsorship or work authorization' };
  return { ...base, verdict: 'supported', offset: g.offset, detail: 'verbatim span found in the source' };
}
