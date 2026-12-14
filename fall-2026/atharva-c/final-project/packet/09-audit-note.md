# 09 · Audit note

The full audit note is [AUDIT_NOTE.md](../AUDIT_NOTE.md). It holds the predictions before critique, the reviewer's 8 findings with what was done about each, the rulings (Atharva's, still open), the failed cases and the Gap Account.

- **Predictions:** [review/PREDICTIONS.md](../review/PREDICTIONS.md), committed `8957e8a`, before the review.
- **Findings, verbatim:** [review/findings.md](../review/findings.md), committed `905392b`, before any fix.
- **Regression tests:** committed failing at `c7a14d2`, then fixed. 34/34 after.
- **The one high finding:** a model-written `rationale` could inject SQL into the exported dbt tests. It was not predicted by Claude. It is fixed and tested.
