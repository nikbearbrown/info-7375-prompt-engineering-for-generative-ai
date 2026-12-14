# Evaluation of run-20261214-heuristic-v2 (UNAPPROVED: not the suite in dbt_project/)

Suite of 7 tests. A fault is caught when some test fails on the faulted copy **and** passes on the same clean slice. A test that fails on clean rows gets no credit on that slice.

| cell | caught | 95% Wilson | noisy tests on its clean slice |
| :--- | ---: | :--- | ---: |
| dev faults on dev data (tuned on: **not evidence**) | 7/8 | [0.529, 0.978] | 0 |
| dev faults on heldout data (Jan 11-20): data shift | 4/8 | [0.215, 0.785] | 3 |
| **held-out faults on heldout data (Jan 11-20): the generalisation number** | **1/8** | [0.022, 0.471] | 3 |

## Noisy on clean heldout data (fails on rows nobody faulted)

- `tpep_pickup_datetime_range`: 5000 failing rows (error_if 0)
- `pulocationid_range`: 1 failing rows (error_if 0)
- `fare_amount_range`: 3 failing rows (error_if 0)

## Held-out faults on heldout data

| fault | kind | column | caught | by | fires but noisy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| H01 | null_burst | DOLocationID | **no** | - | - |
| H02 | set_value | VendorID | **no** | - | - |
| H03 | set_value | trip_distance | yes | trip_distance_range | - |
| H04 | set_value | store_and_fwd_flag | **no** | - | - |
| H05 | shift_time | tpep_pickup_datetime | **no** | - | - |
| H06 | set_value | passenger_count | **no** | - | - |
| H07 | drop_rows | - | **no** | - | - |
| H08 | set_value | mta_tax | **no** | - | - |

Held-out faults lost **only** to noise (a test fires on the fault but also on clean rows): none.

## What this can and cannot show

- One table (NYC TLC yellow taxi), one month (January 2024), 5,000-row samples, one seed per fault.
- 8 held-out faults: the interval above is wide; one fault moves the rate by 12.5 points.
- The faults are faults *we thought of*. Catching all 16 says nothing about faults nobody planted.
- The clean slices are real records with real quirks; 'noisy' means 'fires on unfaulted data', which in production would be an alert someone has to read, not necessarily a wrong rule.
- Dev faults on dev data were visible to the loop while it built the suite: that row is not evidence.
