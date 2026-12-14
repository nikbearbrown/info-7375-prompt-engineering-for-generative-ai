# Proposal run-20261214-recovery-keep-r1

- fingerprint `c9f2b0532e8adf3fd6bc1dad67a07f96b90715052baf64d330a607f6e816a26a`
- proposer `heuristic+revised-by-atharva`; loop exit `revised` (revision 1 of run-20261214-recovery-keep by atharva)
- dev faults caught 6/8; **not caught: D03, D06**
- dev data sha256 `6809c24842fbd7cd…`; dev catalogue sha256 `ba1679d99f106171…`

Counts are failing rows: on the clean dev slice, then on each dev-faulted copy. A test fails when the count is above its `error_if`.

| test | type | error_if | clean | D01 | D02 | D03 | D04 | D05 | D06 | D07 | D08 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `vendorid_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `vendorid_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `tpep_pickup_datetime_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `tpep_dropoff_datetime_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `passenger_count_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `trip_distance_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `trip_distance_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **30** | 0 |
| `ratecodeid_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `store_and_fwd_flag_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `pulocationid_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `pulocationid_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | **30** | 0 | 0 | 0 |
| `dolocationid_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `dolocationid_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `payment_type_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `payment_type_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | **30** | 0 | 0 | 0 | 0 |
| `fare_amount_not_null` | not_null | 0 | 0 | **50** | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `fare_amount_range` | range | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **17** |
| `extra_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `mta_tax_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `mta_tax_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `tip_amount_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `tolls_amount_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `improvement_surcharge_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `improvement_surcharge_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `total_amount_not_null` | not_null | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `congestion_surcharge_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `airport_fee_values` | accepted_values | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `no_duplicate_rows` | unique_rows | 0 | 0 | 0 | **40** | 0 | 0 | 0 | 0 | 0 | 0 |
| `row_count_band` | row_count | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Each test as SQL

**vendorid_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "VendorID" is null
```

**vendorid_values**: 3 distinct values in the dev profile

```sql
select count(*) from trips where "VendorID" is not null and "VendorID" not in (1, 2, 6, 7)
```

**tpep_pickup_datetime_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "tpep_pickup_datetime" is null
```

**tpep_dropoff_datetime_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "tpep_dropoff_datetime" is null
```

**passenger_count_values**: 7 distinct values in the dev profile

```sql
select count(*) from trips where "passenger_count" is not null and "passenger_count" not in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9)
```

**trip_distance_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "trip_distance" is null
```

**trip_distance_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "trip_distance" is not null and ("trip_distance" < 0.0 or "trip_distance" > 57.2)
```

**ratecodeid_values**: 6 distinct values in the dev profile

```sql
select count(*) from trips where "RatecodeID" is not null and "RatecodeID" not in (1, 2, 3, 4, 5, 6, 99)
```

**store_and_fwd_flag_values**: 2 distinct values in the dev profile

```sql
select count(*) from trips where "store_and_fwd_flag" is not null and "store_and_fwd_flag" not in ('N', 'Y')
```

**pulocationid_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "PULocationID" is null
```

**pulocationid_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "PULocationID" is not null and ("PULocationID" < 1 or "PULocationID" > 265)
```

**dolocationid_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "DOLocationID" is null
```

**dolocationid_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "DOLocationID" is not null and ("DOLocationID" < 1 or "DOLocationID" > 265)
```

**payment_type_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "payment_type" is null
```

**payment_type_values**: 5 distinct values in the dev profile

```sql
select count(*) from trips where "payment_type" is not null and "payment_type" not in (0, 1, 2, 3, 4, 5, 6)
```

**fare_amount_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "fare_amount" is null
```

**fare_amount_range**: observed min and max in the dev profile

```sql
select count(*) from trips where "fare_amount" is not null and ("fare_amount" < -100 or "fare_amount" > 1000)
```

**extra_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "extra" is null
```

**mta_tax_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "mta_tax" is null
```

**mta_tax_values**: 3 distinct values in the dev profile

```sql
select count(*) from trips where "mta_tax" is not null and "mta_tax" not in (0.5, -0.5, 0.0)
```

**tip_amount_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "tip_amount" is null
```

**tolls_amount_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "tolls_amount" is null
```

**improvement_surcharge_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "improvement_surcharge" is null
```

**improvement_surcharge_values**: 3 distinct values in the dev profile

```sql
select count(*) from trips where "improvement_surcharge" is not null and "improvement_surcharge" not in (1.0, -1.0, 0.3)
```

**total_amount_not_null**: no nulls in the dev profile

```sql
select count(*) from trips where "total_amount" is null
```

**congestion_surcharge_values**: 3 distinct values in the dev profile

```sql
select count(*) from trips where "congestion_surcharge" is not null and "congestion_surcharge" not in (2.5, 0.0, -2.5)
```

**airport_fee_values**: 3 distinct values in the dev profile

```sql
select count(*) from trips where "Airport_fee" is not null and "Airport_fee" not in (0.0, 1.75, -1.75)
```

**no_duplicate_rows**: dev has no duplicate rows

```sql
select (select count(*) from trips) - (select count(*) from (select distinct * from trips) as d)
```

**row_count_band**: dev row count +-10%

```sql
select case when count(*) < 4500 or count(*) > 5500 then 1 else 0 end from trips
```
