# 8. Artifact

**What the agent produced:** a fingerprinted proposal of 7 postings, from 4,259 evaluated across 14 boards. Atharva decided every one of them in three sittings.
- **The proposal:** [proposal.md](../runs/2026-12-06T220746Z_proposal/proposal.md) — says: "Proposal 2026-12-06T220746Z_proposal"
- **The decisions, without personal fields:** [decisions.json](../runs/2026-12-06T224233Z_redacted/decisions.json) — says: ""approve": 5"

**What an approval means:** the posting goes into Riley's tracker to be read in full. It isn't an application and isn't a sponsorship claim: [gate.py](../gate.py) — says: "for Riley to read in full; not an application, not a sponsorship claim"

**How to read it honestly:**
- **Every offer was sponsorship-unknown.** For Riley, "offered" means "worth reading", never "will sponsor": [eval/FINDINGS.md](../eval/FINDINGS.md) — says: "Every offered posting has sponsorship "unknown"."
- **Every approval has now expired,** 24 hours after its board's fetch: [FAILURE.md](../FAILURE.md) — says: "Addendum: expiry (observed 2026-12-07)"
- **One approved posting asks for "4+ years",** which the filter and the gate both missed: [CLAIMS.md](../CLAIMS.md) — says: "A "4+ years" requirement got past the filter and the gate (Coinbase)"
- **Atharva approved it anyway,** and also approved two postings that Atharva's evaluation labels marked "refuse". "Approve" means "worth reading", but the human review didn't catch these role-fit misses: [audit-note.md](audit-note.md) — says: "My live approvals conflict with earlier role-fit refusal labels."

**Earlier artifacts:** [JS3 SHORTLIST.md](../../js3-filter-tool-score/SHORTLIST.md) — says: "source-grounded claims for kept postings"
