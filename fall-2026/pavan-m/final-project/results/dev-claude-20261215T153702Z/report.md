# dev · claude · 20261215T153702Z

stop reason: **completed** · model calls: 21

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 18/21 |
| citation support: cites a decisive line, not only symptoms | 18/21 |
| appropriate abstention (ablated twins) | n/a |
| grounding: every cited line exists | 21/21 |
| contract broken after retry | 0/21 |
| runs passing every check | 18/21 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| dev-01 | db_slow | normal | db_slow, db_slow, db_slow | 3/3 | no |
| dev-02 | db_slow | hard | db_slow, db_slow, db_slow | 3/3 | no |
| dev-03 | bad_config | hard | bad_config, bad_config, bad_config | 3/3 | no |
| dev-04 | dependency_failure | normal | dependency_failure, dependency_failure, dependency_failure | 3/3 | no |
| dev-05 | dependency_failure | hard | dependency_failure, dependency_failure, dependency_failure | 3/3 | no |
| dev-06 | resource_exhaustion | hard | resource_exhaustion, resource_exhaustion, resource_exhaustion | 3/3 | no |
| dev-07 | resource_exhaustion | hard | db_slow, db_slow, db_slow | 0/3 | the checker failed a run |
