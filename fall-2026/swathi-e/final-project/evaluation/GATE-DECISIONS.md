# Gate decisions (HELDOUT-1)

**Date:** Dec 17, 2026

My three real-clock gate decisions on HELDOUT-1 review proposals (packet/GATES.md
section 7). Each was made by me through `agent/review_cli.py` after seeing the full
proposal and typing its full SHA-256 fingerprint. Every receipt has
`decision_source: "human"` and approver role `owner`; timestamps are the actual
system clock in UTC. Reasons are copied exactly as stored in the receipts.

## HELDOUT-1-017: APPROVE

| Field | Value |
|---|---|
| Employer | Brex |
| Posting title | Technical Consultant I |
| Pre-gate classification | ambiguous |
| Decision | APPROVE |
| decision_source | human |
| Role | owner |
| Timestamp (UTC) | 2026-12-17T22:51:15.049614+00:00 |
| Receipt ID | `1e55905f011a4c7f91ecc60224aef48f` |
| Proposal fingerprint | `20d31d4d34b1038c0f3c5dedc9a4bbedb4818e43215853b4c8b1b1ae6fff6fcc` |
| Status change | pending → approved |

Reason (as stored, including its quotation marks):

```text
"I accept the ambiguous classification because the posting does not identify which Brex legal entity is the employer."
```

## HELDOUT-1-022: DEFER

| Field | Value |
|---|---|
| Employer | Qualtrics |
| Posting title | Associate Instructional Designer |
| Pre-gate classification | ambiguous |
| Decision | DEFER |
| decision_source | human |
| Role | owner |
| Timestamp (UTC) | 2026-12-17T22:54:20.586634+00:00 |
| Receipt ID | `3346e1d618884de291d5f4aee9c39519` |
| Proposal fingerprint | `ed8f4105e3b48ee27be5c09fa2864a2361e622101853fe9000fd609d00060a9d` |
| Status change | pending → pending |

Reason (as stored):

```text
The displayed filings do not match the instructional designer role, but the evidence is truncated. I need to review the remaining filings before making a final decision.
```

## HELDOUT-1-031: REFUSE

| Field | Value |
|---|---|
| Employer | Amplify |
| Posting title | Summer 2027: Software Engineering Intern |
| Pre-gate classification | ambiguous |
| Decision | REFUSE |
| decision_source | human |
| Role | owner |
| Timestamp (UTC) | 2026-12-17T22:56:03.020237+00:00 |
| Receipt ID | `c3edac261242413883c1e25bacbc75e1` |
| Proposal fingerprint | `ca9aebb2382c7e84c456323fe399557ecad4ae4e60372392342ed61c91f10a82` |
| Status change | pending → refused |

Reason (as stored):

```text
I do not accept the combined evidence for local use because the cited filings belong to different legal entities and the actual employer has not been established.
```

## Integrity and queue

- `gate.check_integrity` on the HELDOUT-1 receipt store: `{"ok": true, "problems": []}`
  (all three receipts indexed, present and unedited; no unindexed receipt files).
- No rejected decision attempts were logged (`logs/gate-errors.jsonl` does not exist).
- HELDOUT-1-022 stays pending after DEFER; the DEFER receipt is bound to its current
  fingerprint, and a new explicit decision is required (GATES.md section 3).
- 7 of the 10 HELDOUT-1 proposals remain without a decision: HELDOUT-1-009, -013,
  -015, -021, -024, -035 and -039.
- The receipts stay outside the repository in the run folder
  (`~/INFO7375/data/final-project/runs/HELDOUT-1/receipts/`, indexed in
  `state/receipt-index.json`).

## Scores unchanged

The scores in HELDOUT-1-RESULTS.md were sealed before these decisions: the scorer
wrote `score.json` once at 2026-12-17T22:23:43Z, and the first decision was made at
22:51:15Z. The scorer never reads gate receipts, and `score.json` still has
SHA-256 `e3a65880dddf069ea97b04ed18d3d274ae26a09574c9f5a9caaa1e53ed6114bb`. These
decisions do not change the pre-gate classifications or the evaluation scores
(packet/PLAN.md section 7.7, packet/GATES.md section 8.5), and they are reported
separately from them (GATES.md section 5).
