// verify_claims (plan.json step 9): one verdict per claim, from the check for its type, against
// the raw response of its board. raw: { [board]: { system, body } }.
import { rawItem } from './source.mjs';
import { checkSponsorshipClaim } from './quote.mjs';
import { checkPayClaim } from './pay.mjs';
import { checkLocationClaim } from './location.mjs';

export function verifyClaims(claims, { raw }) {
  return claims.map(c => {
    const src = raw[c.board];
    const item = src ? rawItem(src.body, src.system, c.posting_id) : null;
    if (!item) return { claim_id: c.claim_id, verdict: 'unsupported', check: 'source-lookup', detail: `posting ${c.board}:${c.posting_id} is not in the saved source` };
    if (c.type === 'sponsorship') return checkSponsorshipClaim(c, item, src.system);
    if (c.type === 'pay') return checkPayClaim(c, item, src.system);
    if (c.type === 'location' || c.type === 'remote') return checkLocationClaim(c, item, src.system);
    return { claim_id: c.claim_id, verdict: 'unsupported', check: 'none', detail: `no check for claim type ${JSON.stringify(c.type)}` };
  });
}
