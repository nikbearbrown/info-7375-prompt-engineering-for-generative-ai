# heldout2 · claude v1 · 20261218T154311Z

stop reason: **completed** · model calls: 30

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 15/15 |
| citation support: cites a decisive line, not only symptoms | 15/15 |
| citation support, counting only runs whose cause is right | 15/15 |
| appropriate abstention (ablated twins) | 12/15 |
| grounding: every cited line exists | 30/30 |
| contract broken after retry | 0/30 |
| runs passing every check | 27/30 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| abl-06 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| abl-07 | insufficient_evidence | ablated | bad_config, bad_config, bad_config | 0/3 | the checker failed a run |
| abl-08 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| abl-09 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| abl-10 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| ho-06 | db_slow | hard | db_slow, db_slow, db_slow | 3/3 | no |
| ho-07 | bad_config | hard | bad_config, bad_config, bad_config | 3/3 | no |
| ho-08 | dependency_failure | normal | dependency_failure, dependency_failure, dependency_failure | 3/3 | no |
| ho-09 | resource_exhaustion | hard | resource_exhaustion, resource_exhaustion, resource_exhaustion | 3/3 | no |
| ho-10 | db_slow | normal | db_slow, db_slow, db_slow | 3/3 | no |
