# Proposal run-20261213-heuristic

- fingerprint `a58a79328f785cf47b5b9dd41284769f7d565dd3a10dfa430d2729d03c84583c`
- proposer `heuristic`; loop exit `plateau` (2 iterations without a new catch)
- dev faults caught 2/8; **not caught: D01, D02, D03, D04, D05, D08**
- dev data sha256 `6809c24842fbd7cd…`; dev catalogue sha256 `ba1679d99f106171…`

Counts are failing rows: on the clean dev slice, then on each dev-faulted copy. A test fails when the count is above its `error_if`.

| test | type | error_if | clean | D01 | D02 | D03 | D04 | D05 | D06 | D07 | D08 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `tpep_pickup_datetime_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **25** | 0 | 0 |
| `trip_distance_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **30** | 0 |

## Each test as SQL

**tpep_pickup_datetime_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "tpep_pickup_datetime" is not null and ("tpep_pickup_datetime" < TIMESTAMP '2024-01-01 00:04:58' or "tpep_pickup_datetime" > TIMESTAMP '2024-01-10 23:47:37')
```

**trip_distance_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "trip_distance" is not null and ("trip_distance" < 0.0 or "trip_distance" > 57.2)
```
