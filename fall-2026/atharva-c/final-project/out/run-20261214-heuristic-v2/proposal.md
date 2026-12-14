# Proposal run-20261214-heuristic-v2

- fingerprint `91c1a337205648d63ad9f039c9b0771b5bccbe908113fe1dd13fb3029adfde07`
- proposer `heuristic`; loop exit `plateau` (2 iterations without a new catch)
- dev faults caught 7/8; **not caught: D03**
- dev data sha256 `6809c24842fbd7cd…`; dev catalogue sha256 `ba1679d99f106171…`

Counts are failing rows: on the clean dev slice, then on each dev-faulted copy. A test fails when the count is above its `error_if`.

| test | type | error_if | clean | D01 | D02 | D03 | D04 | D05 | D06 | D07 | D08 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `tpep_pickup_datetime_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **25** | 0 | 0 |
| `trip_distance_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **30** | 0 |
| `pulocationid_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | **30** | 0 | 0 | 0 |
| `payment_type_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | **30** | 0 | 0 | 0 | 0 |
| `fare_amount_not_null` | not_null | 0 | 0 | **50** | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `fare_amount_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **29** |
| `no_duplicate_rows` | unique_rows | 0 | 0 | 0 | **40** | 0 | 0 | 0 | 0 | 0 | 0 |

## Each test as SQL

**tpep_pickup_datetime_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "tpep_pickup_datetime" is not null and ("tpep_pickup_datetime" < TIMESTAMP '2024-01-01 00:04:58' or "tpep_pickup_datetime" > TIMESTAMP '2024-01-10 23:47:37')
```

**trip_distance_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "trip_distance" is not null and ("trip_distance" < 0.0 or "trip_distance" > 57.2)
```

**pulocationid_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "PULocationID" is not null and ("PULocationID" < 4 or "PULocationID" > 265)
```

**payment_type_values**: 5 distinct values in the dev profile

```sql
select count(*) from trips where "payment_type" is not null and "payment_type" not in (1, 2, 0, 4, 3)
```

**fare_amount_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "fare_amount" is null
```

**fare_amount_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "fare_amount" is not null and ("fare_amount" < -80.0 or "fare_amount" > 303.3)
```

**no_duplicate_rows**: dev has no duplicate rows

```sql
select (select count(*) from trips) - (select count(*) from (select distinct * from trips) as d)
```
