# pre-mortem — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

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

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

Predictions made before the final-project runs (this page indexes them; it was written afterwards):

| Failure kind | Where it was predicted, and when | What happened |
|---|---|---|
| Stale state: an approved posting closes before apply | CONTRACT-FINAL item 1 (expected behaviour, 2026-12-17); controlled-failure prediction by Nishant U (committed `ce9e32eb` before the trigger): at least one approved job will have closed, caught by the live re-check | triggered 2026-12-18: nothing had closed, apply approved, prediction wrong; refusal shown only SIMULATED ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md#results-written-after-the-trigger)) |
| Misleading success on the held-out set | CONTRACT-FINAL item 4: "the agent disagrees with me on 2 of 20" | 0 of 20; all labels "not fit", and 16 of 20 were F1 rejects ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)) |
| Known gaps kept | [DELIBERATE-FAILURES.md](../DELIBERATE-FAILURES.md): F6, F8, F9 expected to be wrongly kept, before the run | kept, as expected (7 of 10 cases matched their expected result) |
| Not predicted: a false "changed" at the re-check | none | found by the dry run on 2026-12-18 (trailing space in a title); fixed test-first (`da8b26a1`, `a39506ca`) |
| Not predicted: a replayed re-check could satisfy a real-root apply | none | found by the final audit (A5, 2026-12-18); now every replayed apply is labelled SIMULATED (`55aaffc2` tests, `f2d3dad7` code) |
| Not predicted: a default 8-entry, Greenhouse-heavy batch exceeds the re-check budget (6 per-job checks) and is always refused `unverified` | none | found by the final audit (C1); acknowledged, not fixed; the real runs passed only with budget 2 and 1 |
| Not predicted: approving a posting whose title duplicates a refused one | none | raised by the final audit (A3); judged a false positive by Nishant U: the page showed "3+ years" vs "5+ years" |
| Privacy exposure | REGISTER (JS5) | the Faire address is redacted in this folder; older branches still hold it ([REDACTION.md](../REDACTION.md)) |
