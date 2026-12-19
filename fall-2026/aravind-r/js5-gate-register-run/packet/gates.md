# Gates

The authoritative proposed rules were written in [APPROVAL.md](../APPROVAL.md) before implementation. [Gate source](../src/gate.mjs) implements them. [Gate tests](../test/gate.test.mjs) cover changed content, expiry, scope, actor, no/later/escalation, missing/stale evidence, duplicate IDs, unsafe action and overflow.

| Gate | Mechanical evidence | Human clearance |
|---|---|---|
| Source and pipeline edges | [public report](../evidence/runs/20261213T231816Z-js5-public-network/REPORT.md): Spotify empty listing fails; partial run remains incomplete | Owner has not accepted narrower board coverage |
| Relevance and evidence | [metrics](../evidence/final/metrics.json), [independent recomputation](../evidence/independent-evidence-check.json) | Owner has not judged relevance or sponsorship |
| Proposal integrity | [controlled failure](../CONTROLLED-FAILURE.md): changed posting rejected by JS and Python | Aravind accepted the restored version after reviewing the saved comparison in chat |
| Review attention | Three proposed items, two kept items overflow; no implicit approval | Separate proposal and fresh yes needed for overflow |
| Release | [gate result](../evidence/final/gate-result.json) = ESCALATE; no real approval supplied | No release is cleared |
| Personal decision and sign-off | [Owner sign-off](../SIGNOFF.md) covers recovery review only | Aravind recorded his [reliance decision](transfer-reflection.md). Live release is withheld pending his sponsorship verification. |

The gate is a pure predicate over local records, not an application sender. It cannot stop an owner from editing its source code or forging records in the same OS account. Models and source content are untrusted; local operator control is assumed. The independent fingerprint implementation detects mutation, not consent. See [audit](audit-note.md).
