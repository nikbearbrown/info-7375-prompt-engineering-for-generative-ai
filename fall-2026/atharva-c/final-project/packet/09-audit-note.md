# 09 · Audit note

The full audit note is [AUDIT_NOTE.md](../AUDIT_NOTE.md). It holds the predictions before critique, two rounds of findings with Atharva's genuine / false-positive rulings and what was done about each, the failed cases, and the Gap Account (Atharva's paragraph first, then Claude's draft).

**Round 1** (fresh Claude reviewer on `8957e8a`, Dec 13):

- **Predictions:** [review/PREDICTIONS.md](../review/PREDICTIONS.md), committed `8957e8a` before the review. These are **Claude's**; Atharva made none for round 1, because Claude had summarised the findings in chat first ([AUDIT_NOTE.md §1](../AUDIT_NOTE.md)).
- **Findings, verbatim:** [review/findings.md](../review/findings.md), committed `905392b`, before any fix: 8 findings (1 high, 4 medium, 3 low).
- **Regression tests:** committed failing at `c7a14d2`, then fixed. 34/34 after.
- **The one high finding:** a model-written `rationale` could inject SQL into the exported dbt tests. Claude had not predicted it. It is fixed and tested.

**Round 2** (fresh Claude reviewer on the film-feedback code, `7e84694`):

- **Predictions:** Atharva's own, committed `865d432` before the reviewer started ([review/round2/PREDICTIONS.md](../review/round2/PREDICTIONS.md)).
- **Findings, verbatim:** [review/round2/findings.md](../review/round2/findings.md), committed `551fa70`: 11 findings (1 high). Atharva's P4 (the `--baseline` path skips the checks applied to generated suites) matched the only high finding; P1–P3 did not ([review/round2/COMPARISON.md](../review/round2/COMPARISON.md)).
- **Fixes:** failing tests `87f3d85`, then fixes `259a51a`; 64/64 after.

**Rulings:** Atharva's, on all 19 findings, in `ed6f20c` ([AUDIT_NOTE.md §2 and §2b](../AUDIT_NOTE.md)).
