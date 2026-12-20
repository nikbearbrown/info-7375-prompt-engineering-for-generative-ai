# heldout · baseline · 20261215T160736Z

stop reason: **completed** · model calls: 10

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 1/5 |
| citation support: cites a decisive line, not only symptoms | 4/5 |
| citation support, counting only runs whose cause is right | 1/1 |
| appropriate abstention (ablated twins) | 0/5 |
| grounding: every cited line exists | 10/10 |
| contract broken after retry | 0/10 |
| runs passing every check | 1/10 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| abl-01 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| abl-02 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| abl-03 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| abl-04 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| abl-05 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| ho-01 | db_slow | hard | dependency_failure | 0/1 | the checker failed a run |
| ho-02 | bad_config | hard | dependency_failure | 0/1 | the checker failed a run |
| ho-03 | dependency_failure | normal | dependency_failure | 1/1 | no |
| ho-04 | resource_exhaustion | hard | dependency_failure | 0/1 | the checker failed a run |
| ho-05 | db_slow | normal | dependency_failure | 0/1 | the checker failed a run |
