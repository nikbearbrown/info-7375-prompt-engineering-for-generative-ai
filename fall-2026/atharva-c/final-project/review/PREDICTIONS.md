# Predictions before critique

*Written by Claude (Opus 5.5), 2026-12-13, and committed before the reviewer subagent was started. **Atharva: add your own predictions in the second section before you read `review/findings.md`.** Mine were made by the same model that wrote the code, so they share its blind spots.*

## Claude's predictions: what a fresh reviewer will find

- **A.** The `expression` allow-list can be abused with valid tokens. For example, an expression that is always false fails every row (it is caught as noisy), or an expression with heavy arithmetic is slow. I expect no file access, because external access is off.
- **B.** `sf.approve` does not prove who is typing. The `--approver` flag is self-asserted. Already listed under SIGNOFF "Not checked".
- **C.** E3 compares the scorecard by exact equality. A DuckDB version change that alters float rounding or `quantile_cont` could refuse a legitimate export. (The profile is not in the fingerprint, so `quantile_cont` itself would not cause this; only the counts matter.)
- **D.** `sf.revise` writes to `out/` without an approval, and the revised suite is checked on dev only. A reviewer may say a revision can quietly remove tests. It can, but the change is recorded and must pass the gate again.
- **E.** The "redundant" rule, which drops tests that catch no new dev fault, is a design choice that overfits to the dev catalogue. The evaluation already shows this.
- **F.** `simulated` approvals are written to `approvals/approvals.jsonl` when `--file` is not given. Export refuses them, but they clutter the human log.

## Atharva's predictions (write before reading the findings)

None recorded for round 1: Claude had summarised the findings in chat before Atharva wrote any, so they could not be independent ([AUDIT_NOTE.md §1](../AUDIT_NOTE.md)). Atharva's independent predictions are for round 2: [round2/PREDICTIONS.md](round2/PREDICTIONS.md) (`865d432`).
