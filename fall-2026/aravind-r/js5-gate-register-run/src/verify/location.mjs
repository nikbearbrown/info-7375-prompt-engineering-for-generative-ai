// location / remote (EVIDENCE-MATRIX.md). Checked against the STRUCTURED fields of the raw
// posting (Greenhouse location.name; Lever categories.location, categories.allLocations,
// workplaceType), not against prose. A Greenhouse location that does not say "remote" cannot
// confirm or deny a remote claim: unsupported.
import { structured } from './source.mjs';

const norm = s => String(s ?? '').trim().toLowerCase().replace(/\s+/g, ' ');

export function checkLocationClaim(claim, item, system) {
  const st = structured(system, item);
  const base = { claim_id: claim.claim_id, check: claim.type === 'remote' ? 'remote-structured' : 'location-structured' };
  if (claim.type === 'location') {
    if (st.allLocations.length === 0) return { ...base, verdict: 'unsupported', detail: 'no structured location in the source' };
    const ok = st.allLocations.some(l => norm(l) === norm(claim.value));
    return { ...base, verdict: ok ? 'supported' : 'contradicted', detail: `claimed ${JSON.stringify(claim.value)}; structured ${JSON.stringify(st.allLocations)}` };
  }
  if (claim.type === 'remote') {
    let signal = null;
    if (st.workplaceType) signal = st.workplaceType.toLowerCase() === 'remote';
    else if (st.allLocations.some(l => /\bremote\b/i.test(l))) signal = true;
    if (signal === null) return { ...base, verdict: 'unsupported', detail: `no structured remote signal (locations ${JSON.stringify(st.allLocations)})` };
    return { ...base, verdict: signal === Boolean(claim.value) ? 'supported' : 'contradicted', detail: `claimed remote=${Boolean(claim.value)}; structured ${st.workplaceType ? `workplaceType=${st.workplaceType}` : JSON.stringify(st.allLocations)}` };
  }
  return { ...base, verdict: 'unsupported', detail: `not a location claim (${claim.type})` };
}
