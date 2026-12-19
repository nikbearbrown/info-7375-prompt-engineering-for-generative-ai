// pay (EVIDENCE-MATRIX.md, claim "pay"). Every number in a pay claim must equal a number parsed
// from a pay sentence of the source text (a sentence that says salary/base/pay/compensation/
// wage/range). "$20M in annual volume" is not pay. Figures: $ £ € followed by digits with
// optional thousands separators, decimals, and K.
import { sourceText } from './source.mjs';

const PAY_WORDS = /\b(salary|salaries|base|pay|compensation|wage|wages|range|OTE)\b/i;
const MONEY = /[$£€]\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s?([kK])?(?![\w])/g;

export function payNumbers(text) {
  const out = [];
  for (const s of String(text).split(/(?<=[.!?])\s+|\n+/)) {
    if (!PAY_WORDS.test(s)) continue;
    for (const m of s.matchAll(MONEY)) {
      let n = Number(m[1].replace(/,/g, '') + (m[2] ?? ''));
      if (m[3]) n *= 1000;
      out.push(Math.round(n));
    }
  }
  return out;
}

export function checkPayClaim(claim, item, system) {
  const base = { claim_id: claim.claim_id, check: 'pay' };
  if (!Array.isArray(claim.numbers) || !claim.numbers.length || !claim.numbers.every(Number.isFinite)) return { ...base, verdict: 'unsupported', detail: 'nonempty finite pay numbers required' };
  const src = payNumbers(sourceText(system, item));
  if (src.length === 0) return { ...base, verdict: 'unsupported', detail: 'no pay figure in the source posting', source_numbers: [] };
  const missing = (claim.numbers ?? []).filter(n => !src.includes(n));
  if (missing.length) return { ...base, verdict: 'contradicted', detail: `claimed ${JSON.stringify(claim.numbers)}, source has ${JSON.stringify(src)}; not in source: ${missing.join(', ')}`, source_numbers: src };
  return { ...base, verdict: 'supported', detail: `every claimed number is in the source ${JSON.stringify(src)}`, source_numbers: src };
}
