# dev · baseline · 20261215T153657Z

stop reason: **completed** · model calls: 7

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 2/7 |
| citation support: cites a decisive line, not only symptoms | 6/7 |
| appropriate abstention (ablated twins) | n/a |
| grounding: every cited line exists | 7/7 |
| contract broken after retry | 0/7 |
| runs passing every check | 2/7 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| dev-01 | db_slow | normal | dependency_failure | 0/1 | the checker failed a run |
| dev-02 | db_slow | hard | dependency_failure | 0/1 | the checker failed a run |
| dev-03 | bad_config | hard | dependency_failure | 0/1 | the checker failed a run |
| dev-04 | dependency_failure | normal | dependency_failure | 1/1 | no |
| dev-05 | dependency_failure | hard | dependency_failure | 1/1 | no |
| dev-06 | resource_exhaustion | hard | dependency_failure | 0/1 | the checker failed a run |
| dev-07 | resource_exhaustion | hard | dependency_failure | 0/1 | the checker failed a run |
