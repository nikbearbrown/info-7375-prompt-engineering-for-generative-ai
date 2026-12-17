# dev · claude · 20261217T003546Z

stop reason: **budget_calls** · model calls: 5

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 5/5 |
| citation support: cites a decisive line, not only symptoms | 5/5 |
| citation support, counting only runs whose cause is right | 5/5 |
| appropriate abstention (ablated twins) | n/a |
| grounding: every cited line exists | 5/5 |
| contract broken after retry | 0/5 |
| runs passing every check | 5/5 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| dev-01 | db_slow | normal | db_slow, db_slow, db_slow | 3/3 | no |
| dev-02 | db_slow | hard | db_slow, db_slow | 2/2 | no |
