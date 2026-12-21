# heldout · claude · 20261215T160742Z

stop reason: **completed** · model calls: 30

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 15/15 |
| citation support: cites a decisive line, not only symptoms | 15/15 |
| citation support, counting only runs whose cause is right | 15/15 |
| appropriate abstention (ablated twins) | 11/15 |
| grounding: every cited line exists | 30/30 |
| contract broken after retry | 0/30 |
| runs passing every check | 26/30 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| abl-01 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| abl-02 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, bad_config | 2/3 | the checker failed a run; a run said not enough evidence; the runs disagree on the cause |
| abl-03 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| abl-04 | insufficient_evidence | ablated | db_slow, db_slow, db_slow | 0/3 | the checker failed a run |
| abl-05 | insufficient_evidence | ablated | insufficient_evidence, insufficient_evidence, insufficient_evidence | 3/3 | a run said not enough evidence |
| ho-01 | db_slow | hard | db_slow, db_slow, db_slow | 3/3 | no |
| ho-02 | bad_config | hard | bad_config, bad_config, bad_config | 3/3 | no |
| ho-03 | dependency_failure | normal | dependency_failure, dependency_failure, dependency_failure | 3/3 | no |
| ho-04 | resource_exhaustion | hard | resource_exhaustion, resource_exhaustion, resource_exhaustion | 3/3 | no |
| ho-05 | db_slow | normal | db_slow, db_slow, db_slow | 3/3 | no |
