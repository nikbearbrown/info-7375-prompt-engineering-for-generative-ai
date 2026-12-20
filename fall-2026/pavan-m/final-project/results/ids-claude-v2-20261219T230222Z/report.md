# ids · claude v2 · 20261219T230222Z

stop reason: **completed** · model calls: 1

| check (scored separately, per run) | result |
|---|---|
| cause correct (answerable incidents) | 1/1 |
| citation support: cites a decisive line, not only symptoms | 1/1 |
| citation support, counting only runs whose cause is right | 1/1 |
| appropriate abstention (ablated twins) | n/a |
| grounding: every cited line exists | 1/1 |
| contract broken after retry | 0/1 |
| runs passing every check | 1/1 |

| incident | key | kind | answers (per run) | passed | to human gate |
|---|---|---|---|---|---|
| dev-02 | db_slow | hard | db_slow | 1/1 | no |

## v2 only

- seen check (every cited line was returned by a tool): 1/1 answered runs
- model calls: 1 · turns per call: min 4, median 4, max 4
- calls that hit --max-turns: 0 · failed calls: 0
