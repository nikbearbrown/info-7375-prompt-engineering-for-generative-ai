# pre-mortem — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Two dated
pre-mortems already exist and stay unedited: JS4's ([PREMORTEM.md](../PREMORTEM.md#premortem--job-search-agent-4-two-worker-run-chapter-12))
and JS5's controlled-failure prediction ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md#controlled-failure--job-search-agent-5)).
This page maps Chapter 15's failure kinds onto them. **It was written after the runs**, so it is an index
of predictions made earlier, not a new prediction.

| Failure kind | Where it was predicted | Detection | Owner | Response | Residual risk / what happened |
|---|---|---|---|---|---|
| Stale state | [CONTROLLED-FAILURE: "Prediction"](../CONTROLLED-FAILURE.md#controlled-failure--job-search-agent-5) (2026-12-12, before the trigger) | the fresh fingerprint at apply; per-job GETs | Nishant U | refuse, then a new proposal and review | Happened: faire:8610263002 gone, refusal `fingerprint`, reviewed recovery ([Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| Lost update (stale write) | [PREMORTEM: Failure 1](../PREMORTEM.md#failure-1-lost-update) | version check in a lock | the run | reject, keep the proposal for review | Happened as predicted in a sandbox replay ([Results](../PREMORTEM.md#failure-1-lost-update-r2-runs2026-11-29-r2-replay-replay)) |
| Injection | [PREMORTEM: Failure 2](../PREMORTEM.md#failure-2-injection-in-notes) | verdicts compared with and without a constructed posting | the run | notes are data; no model reads them | Held in a seeded run. Covers only rule code ([PREMORTEM: "The control depends on no model ever reading notes."](../PREMORTEM.md#failure-2-injection-in-notes)) |
| Invalid calls | [PLAN: Refusals](../PLAN.md#stop-conditions-and-refusal-paths) | allow-list before any request | code | refuse before the network | Tested offline only |
| Duplicate actions | [APPROVAL: "single use, consumed atomically with the write"](../APPROVAL.md#the-approval-predicate) | exclusive create of `approved/<id>.md` | the gate | second apply refused `used` | Tested ([CLAIMS](../CLAIMS.md#the-graph), row C2). **Not predicted:** duplicate *postings* (same title, same requisition id) both on the shortlist ([FINAL-REPORT: Duplicate titles](../FINAL-REPORT.md#duplicate-titles)) |
| Privacy exposure | [REGISTER: Data](../REGISTER.md#data) (the Faire contact) | none automated | Nishant U | verbatim bodies only; never extracted | The contact is still in committed public bodies. That is a policy choice, not a control. |
| Misleading success | JS2's finished wrong answer ([FINISHED-WRONG](../FINISHED-WRONG.md#the-independent-check-that-caught-it)); [CONTROLLED-FAILURE: "A refusal alone therefore does not confirm my prediction."](../CONTROLLED-FAILURE.md) | evidence separate from the refusal (diff, 404) | Nishant U | report the evidence, not the refusal | The 7/12 skip rate is on 12 hand-picked cases ([EVALUATION](../EVALUATION.md#skip-rate)) |
| Correlated checks | [PREMORTEM: Failure 3](../PREMORTEM.md#failure-3-correlated-workers) | none from inside | Nishant U | hand audit | The same sponsorship false friend shows on every faire entry ([FINAL-REPORT](../FINAL-REPORT.md#the-approved-shortlist)) |
| Not predicted: an unlogged refusal | — | found while writing the Results | Nishant U | fixed: every apply is logged | d-01's refusal is not backfilled ([CLAIMS](../CLAIMS.md#the-graph), row C11) |

The audit note will test these against what a reviewer finds ([audit-note.md](audit-note.md)).
