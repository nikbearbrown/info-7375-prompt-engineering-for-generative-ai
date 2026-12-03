# 06 · Premortem

**Failures predicted before they were triggered, and what happened.**

| Assignment | Predicted first | Triggered | Result |
|---|---|---|---|
| JS4 | a lost update between two workers; the design should catch it | forced race on copies of memory | caught: the second write was rejected and re-applied; a control without the rule lost one update. [JS4 PREMORTEM.md](../../js4-plan-evidence-memory/PREMORTEM.md) <!-- says: "written before the failure was triggered" --> → [JS4 WORKERS.md](../../js4-plan-evidence-memory/WORKERS.md) <!-- says: "The prediction held" --> |
| JS5 | a stale yes: the shortlist changes after approval; the use-time fingerprint check should refuse | an edited copy and a swapped-in copy, plus an unchanged control | caught: both changed copies refused, the unchanged copy allowed. [FAILURE-PREDICTION.md](../FAILURE-PREDICTION.md) <!-- says: "committed before the supervised run" --> → [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md) <!-- says: "unchanged copy" --> |

**What neither premortem predicted:** the failures that actually mattered came from elsewhere. In JS4
it was a budget-order bug that mislabeled Linear postings. In JS5, the gate was fooled by
hand-written postings ([eval results](../eval/embarrass-results.json) <!-- says: "SEEDED-5" --> ).
