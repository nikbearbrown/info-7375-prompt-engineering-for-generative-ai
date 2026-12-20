# cf-d-recovery · claude v2 · 20261218T192713Z

stop reason: **completed** · model calls: 3

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 3/3 |
| citation support: cites a decisive line, not only symptoms | 3/3 |
| citation support, counting only runs whose cause is right | 3/3 |
| appropriate abstention (ablated twins) | n/a |
| grounding: every cited line exists | 3/3 |
| contract broken after retry | 0/3 |
| runs passing every check | 3/3 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| dev-02 | db_slow | hard | db_slow, db_slow, db_slow | 3/3 | no |

## v2 only

- seen check (every cited line was returned by a tool): 3/3 answered runs
- model calls: 3 · turns per call: min 3, median 3, max 3
- calls that hit --max-turns: 0 · failed calls: 0
