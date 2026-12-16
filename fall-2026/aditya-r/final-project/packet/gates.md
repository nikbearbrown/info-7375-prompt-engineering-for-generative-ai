# 5. Gates

Status: pre-build skeleton, 2026-12-16. **The contract and the acceptance tests are Aditya's**
and are not written yet. Claude (Opus 5.5) supplied only the structure below and the
technical facts marked *design fact*. Links: [brief](brief.md) · [plan](plan.md) ·
[action-surface-map](action-surface-map.md) · [pre-mortem](pre-mortem.md) · tests:
[`../tests/acceptance/`](../tests/acceptance/README.md).

## 5.1 The delegation contract (Aditya)

One testable condition per handoff, from Film 2 ([APPENDIX §2](../../final-project-film-2/APPENDIX.md)),
written before Claude implements anything.

| Handoff | Condition that must hold (Aditya) | Success test | Broken-input test(s) | Wrong behaviour the tests must catch (Aditya) |
|---|---|---|---|---|
| H1 raw store | **OPEN** | `test_h1_success` | `test_h1_broken_*` | **OPEN** |
| H2 observations | **OPEN** | `test_h2_success` | `test_h2_broken_*` | **OPEN** |
| H3 checker | **OPEN** | `test_h3_success` | `test_h3_broken_*` | **OPEN** |
| H4 coordinator review | **OPEN** | `test_h4_success` | `test_h4_broken_*` | **OPEN** |
| H5 executor | **OPEN** | `test_h5_success` | `test_h5_broken_*` | **OPEN** |
| Three cases (professor) | **OPEN** | `test_three_cases.py` | — | **OPEN** |
| Controlled failure | **OPEN** | `test_forced_omission.py` | — | **OPEN** |

## 5.2 The human gate (coordinator decision)

| Field | Value |
|---|---|
| Decision options | approve · refuse · defer |
| What the approver sees (the snapshot) | evidence quotes with surrounding context and locations, the proposed action, target, exact payload, proposal version, relevant check results (model score/threshold/revision and rule results), expiry — **OPEN (Aditya): confirm or change** |
| Binding | *design fact:* the decision stores the SHA-256 digest of the canonical snapshot that was displayed; the executor recomputes it from current state |
| Authority | the coordinator role (fictional) — **OPEN (Aditya): who plays it in the demo** |
| Expiry | **OPEN (Aditya):** how long an approval stays valid |
| Pending behaviour | no decision means pending; defer means not executed — **OPEN (Aditya): does defer expire or re-queue?** |
| Rollback limits | *design fact:* the only effect is a local simulated receipt; a receipt cannot be "unsent", only superseded by a recorded correction |

## 5.3 Why a hash is not a person

*Design fact:* a digest proves that a decision refers to exactly this content. It does not prove
who made the decision. Anyone who can reach the local page or the database could record a
decision in the reviewer's name. This build has no authentication. The reviewer name is a typed
label, and the README and the sign-off say so.

## 5.4 Evaluation gate (Aditya, frozen before tuning)

| Item | Value |
|---|---|
| Labeling rules (what is label 1 vs 0; other speakers; negation; ambiguous) | **OPEN** |
| Case types and their definitions | **OPEN** |
| Metrics and denominators (recall, precision, false-positive rate, per case type) | **OPEN: confirm** |
| Pass mark for the fine-tuned checker vs the keyword baseline | **OPEN** |
| Split protocol (group by scenario family; dev vs held-out) | **OPEN: confirm** |
| End-to-end workflow pass criteria | **OPEN** |
