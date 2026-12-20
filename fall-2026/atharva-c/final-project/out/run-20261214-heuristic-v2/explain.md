# Worked examples: one clean row, the faulted row, and the check that fails (run-20261214-heuristic-v2)

Dev faults are shown on the dev slice (Jan 1-10), held-out faults on the held-out slice (Jan 11-20). The oracle is a simple check written for each fault to prove it is detectable; it is not part of any suite.

## D01 · null_burst · on dev

*A loader drops a field: fare_amount is never null in the slices.*

Row `_rid=8` (one of 50 changed rows; the oracle flags this row); changed: `fare_amount`.

| | fare_amount | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 24.0 | 2024-01-01 00:26:18 |
| **faulted** | **NULL** | 2024-01-01 00:26:18 |

Oracle `o_d01` (error_if 0): failing rows clean **0**, faulted **50** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "fare_amount" is null
```

Suite tests that catch it: `fare_amount_not_null`.

## D02 · duplicate_rows · on dev

*A retried batch is appended twice.*

Rows: 5000 clean → **5040** faulted (exact copies appended). One duplicated trip picked up at 2024-01-01 04:12:04.

Oracle `o_d02` (error_if 0): failing rows clean **0**, faulted **40** → passes clean, fails faulted: **detectable**.

```sql
select (select count(*) from trips) - (select count(*) from (select distinct * from trips) as d)
```

Suite tests that catch it: `no_duplicate_rows`.

## D03 · swap_columns · on dev

*Pickup and dropoff written to each other's columns.*

Row `_rid=228` (one of 30 changed rows; the oracle flags this row); changed: `tpep_pickup_datetime`, `tpep_dropoff_datetime`.

| | tpep_pickup_datetime | tpep_dropoff_datetime |
| :--- | :--- | :--- |
| clean | 2024-01-01 12:18:30 | 2024-01-01 12:36:09 |
| **faulted** | **2024-01-01 12:36:09** | **2024-01-01 12:18:30** |

Oracle `o_d03` (error_if 5): failing rows clean **1**, faulted **31** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where not coalesce((tpep_dropoff_datetime >= tpep_pickup_datetime), true)
```

Suite tests that catch it: **none**.

## D04 · set_value · on dev

*A code outside the TLC dictionary (0-6).*

Row `_rid=212` (one of 30 changed rows; the oracle flags this row); changed: `payment_type`.

| | payment_type | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 1 | 2024-01-01 11:18:43 |
| **faulted** | **9** | 2024-01-01 11:18:43 |

Oracle `o_d04` (error_if 0): failing rows clean **0**, faulted **30** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "payment_type" is not null and "payment_type" not in (0, 1, 2, 3, 4, 5, 6)
```

Suite tests that catch it: `payment_type_values`.

## D05 · set_value · on dev

*A zone id outside 1-265.*

Row `_rid=51` (one of 30 changed rows; the oracle flags this row); changed: `PULocationID`.

| | PULocationID | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 142 | 2024-01-01 01:25:50 |
| **faulted** | **300** | 2024-01-01 01:25:50 |

Oracle `o_d05` (error_if 0): failing rows clean **0**, faulted **30** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "PULocationID" is not null and ("PULocationID" < 1 or "PULocationID" > 265)
```

Suite tests that catch it: `pulocationid_range`.

## D06 · shift_time · on dev

*Pickup about 7 years in the future (bad clock / epoch bug).*

Row `_rid=302` (one of 25 changed rows; the oracle flags this row); changed: `tpep_pickup_datetime`.

| | tpep_pickup_datetime |
| :--- | :--- |
| clean | 2024-01-01 15:29:09 |
| **faulted** | **2031-01-01 15:29:09** |

Oracle `o_d06` (error_if 0): failing rows clean **0**, faulted **25** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "tpep_pickup_datetime" is not null and ("tpep_pickup_datetime" > TIMESTAMP '2024-02-01 23:59:59')
```

Suite tests that catch it: `tpep_pickup_datetime_range`.

## D07 · negate · on dev

*Sign error: distance becomes -(d+1).*

Row `_rid=5` (one of 30 changed rows; the oracle flags this row); changed: `trip_distance`.

| | trip_distance | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 9.12 | 2024-01-01 00:19:09 |
| **faulted** | **-10.12** | 2024-01-01 00:19:09 |

Oracle `o_d07` (error_if 0): failing rows clean **0**, faulted **30** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "trip_distance" is not null and ("trip_distance" < 0)
```

Suite tests that catch it: `trip_distance_range`.

## D08 · scale · on dev

*Unit error: cents written as dollars.*

Row `_rid=218` (one of 30 changed rows; the oracle flags this row); changed: `fare_amount`.

| | fare_amount | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 20.5 | 2024-01-01 11:38:59 |
| **faulted** | **2050.0** | 2024-01-01 11:38:59 |

Oracle `o_d08` (error_if 0): failing rows clean **0**, faulted **17** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "fare_amount" is not null and ("fare_amount" > 1000)
```

Suite tests that catch it: `fare_amount_range`.

## H01 · null_burst · on heldout

*A different column goes null, fewer rows than D01.*

Row `_rid=93` (one of 20 changed rows; the oracle flags this row); changed: `DOLocationID`.

| | DOLocationID | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 236 | 2024-01-11 09:25:25 |
| **faulted** | **NULL** | 2024-01-11 09:25:25 |

Oracle `o_h01` (error_if 0): failing rows clean **0**, faulted **20** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "DOLocationID" is null
```

Suite tests that catch it: **none**.

## H02 · set_value · on heldout

*Vendor code outside the dictionary.*

Row `_rid=97` (one of 15 changed rows; the oracle flags this row); changed: `VendorID`.

| | VendorID | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 1 | 2024-01-11 09:39:12 |
| **faulted** | **7** | 2024-01-11 09:39:12 |

Oracle `o_h02` (error_if 0): failing rows clean **0**, faulted **15** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "VendorID" is not null and "VendorID" not in (1, 2, 6)
```

Suite tests that catch it: **none**.

## H03 · set_value · on heldout

*Extreme outlier, few rows.*

Row `_rid=681` (one of 10 changed rows; the oracle flags this row); changed: `trip_distance`.

| | trip_distance | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 1.28 | 2024-01-12 10:54:51 |
| **faulted** | **5000.0** | 2024-01-12 10:54:51 |

Oracle `o_h03` (error_if 0): failing rows clean **0**, faulted **10** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "trip_distance" is not null and ("trip_distance" > 1000)
```

Suite tests that catch it: `trip_distance_range`.

## H04 · set_value · on heldout

*Case change in a flag column.*

Row `_rid=252` (one of 20 changed rows; the oracle flags this row); changed: `store_and_fwd_flag`.

| | store_and_fwd_flag | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | N | 2024-01-11 15:15:54 |
| **faulted** | **y** | 2024-01-11 15:15:54 |

Oracle `o_h04` (error_if 0): failing rows clean **0**, faulted **20** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "store_and_fwd_flag" is not null and "store_and_fwd_flag" not in ('N', 'Y')
```

Suite tests that catch it: **none**.

## H05 · shift_time · on heldout

*Pickup about 15 years in the past; dropoff unchanged.*

Row `_rid=243` (one of 15 changed rows; the oracle flags this row); changed: `tpep_pickup_datetime`.

| | tpep_pickup_datetime |
| :--- | :--- |
| clean | 2024-01-11 14:53:42 |
| **faulted** | **2009-01-10 14:53:42** |

Oracle `o_h05` (error_if 0): failing rows clean **0**, faulted **15** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "tpep_pickup_datetime" is not null and ("tpep_pickup_datetime" < TIMESTAMP '2023-12-31 00:00:00')
```

Suite tests that catch it: **none**.

## H06 · set_value · on heldout

*Passenger count no taxi seats.*

Row `_rid=222` (one of 10 changed rows; the oracle flags this row); changed: `passenger_count`.

| | passenger_count | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 1 | 2024-01-11 14:06:26 |
| **faulted** | **12** | 2024-01-11 14:06:26 |

Oracle `o_h06` (error_if 0): failing rows clean **0**, faulted **10** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "passenger_count" is not null and ("passenger_count" > 9)
```

Suite tests that catch it: **none**.

## H07 · drop_rows · on heldout

*40% of rows lost in transit (volume fault, no bad value).*

Rows: 5000 clean → **3000** faulted. No value is wrong; rows are missing.

Oracle `o_h07` (error_if 0): failing rows clean **0**, faulted **1** → passes clean, fails faulted: **detectable**.

```sql
select case when count(*) < 4500 then 1 else 0 end from trips
```

Suite tests that catch it: **none**.

## H08 · set_value · on heldout

*MTA tax ten times its legal value.*

Row `_rid=77` (one of 20 changed rows; the oracle flags this row); changed: `mta_tax`.

| | mta_tax | tpep_pickup_datetime |
| :--- | :--- | :--- |
| clean | 0.5 | 2024-01-11 08:42:45 |
| **faulted** | **5.0** | 2024-01-11 08:42:45 |

Oracle `o_h08` (error_if 0): failing rows clean **0**, faulted **20** → passes clean, fails faulted: **detectable**.

```sql
select count(*) from trips where "mta_tax" is not null and "mta_tax" not in (-0.5, 0, 0.5)
```

Suite tests that catch it: **none**.
