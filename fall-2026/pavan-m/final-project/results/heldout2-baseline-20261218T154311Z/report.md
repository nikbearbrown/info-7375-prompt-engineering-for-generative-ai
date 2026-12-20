# heldout2 · baseline v1 · 20261218T154311Z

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
| abl-06 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| abl-07 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| abl-08 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| abl-09 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| abl-10 | insufficient_evidence | ablated | dependency_failure | 0/1 | the checker failed a run |
| ho-06 | db_slow | hard | dependency_failure | 0/1 | the checker failed a run |
| ho-07 | bad_config | hard | dependency_failure | 0/1 | the checker failed a run |
| ho-08 | dependency_failure | normal | dependency_failure | 1/1 | no |
| ho-09 | resource_exhaustion | hard | dependency_failure | 0/1 | the checker failed a run |
| ho-10 | db_slow | normal | dependency_failure | 0/1 | the checker failed a run |
