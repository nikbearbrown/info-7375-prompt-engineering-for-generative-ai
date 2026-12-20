# heldout2 · claude v2 · 20261218T154508Z

stop reason: **completed** · model calls: 30

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 15/15 |
| citation support: cites a decisive line, not only symptoms | 15/15 |
| citation support, counting only runs whose cause is right | 15/15 |
| appropriate abstention (ablated twins) | 14/15 |
| grounding: every cited line exists | 30/30 |
| contract broken after retry | 0/30 |
| runs passing every check | 29/30 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| abl-06 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| abl-07 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, bad_config | 2/3 | the checker failed a run; a run said not enough evidence; the runs disagree on the cause |
| abl-08 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| abl-09 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| abl-10 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| ho-06 | db_slow | hard | db_slow, db_slow, db_slow | 3/3 | no |
| ho-07 | bad_config | hard | bad_config, bad_config, bad_config | 3/3 | no |
| ho-08 | dependency_failure | normal | dependency_failure, dependency_failure, dependency_failure | 3/3 | no |
| ho-09 | resource_exhaustion | hard | resource_exhaustion, resource_exhaustion, resource_exhaustion | 3/3 | no |
| ho-10 | db_slow | normal | db_slow, db_slow, db_slow | 3/3 | no |

## v2 only

- seen check (every cited line was returned by a tool): 30/30 answered runs
- model calls: 30 · turns per call: min 3, median 3, max 5
- calls that hit --max-turns: 0 · failed calls: 0
