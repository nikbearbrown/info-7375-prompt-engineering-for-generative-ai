# Audit: my prediction (committed before any reviewer looked)

Drafted with Claude (claude.ai) on 2026-12-13 from the known weak points; adopted by Rithika before the review ran.

I predict the reviewer's most serious finding will be one of these, most likely the first:

1. **G1 is not a liveness check.** It only confirms a posting id is in the Dec 6 snapshot; nothing re-fetches
   a posting when an approval is given, so an approved posting could already be gone.
2. **A weak test.** `test_g4_sponsorship_refuse_escalate_silent_flag` screens CONSTRUCTED postings against the
   Dec 6 snapshot, so its whole-posting REFUSE could come from G1 rather than G4.
3. **The fingerprint covers build time.** Rebuilding the same postings at another time gives a new fingerprint
   (seen: run 1 vs run 2 of the controlled failure), so "same proposal" means "same build", not "same postings".

I do not expect the reviewer to find a way for a changed proposal to pass the gate.
