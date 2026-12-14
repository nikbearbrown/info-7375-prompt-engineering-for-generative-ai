# Evaluation of run-20261214-recovery-keep-r1 (APPROVED and exported)

Suite of 29 tests. A fault is **caught** when some test fails on the faulted copy **and** passes on the same clean slice; a test that fails on clean rows gets no credit on that slice. Before scoring, each fault's oracle (`faults/oracles.json`) must pass on the clean slice and fail on the faulted copy, or the fault is **not shown detectable**.

| cell | caught | caught of detectable | 95% Wilson (all) | false alarms: noisy tests / suite |
| :--- | ---: | ---: | :--- | ---: |
| dev faults on dev data (tuned on: **not evidence**) | 6/8 | 6/8 | [0.409, 0.929] | 0/29 |
| dev faults on reserve data (Jan 21-31): data shift | 4/8 | 4/8 | [0.215, 0.785] | 3/29 |
| **held-out faults on reserve data (Jan 21-31): the generalisation number** | 5/8 | 5/8 | [0.306, 0.863] | 3/29 |

False-alarm denominator: the number of tests in the suite; a test is a false alarm on a slice when it fails on that slice's clean rows (5000 rows here). Under this denominator, adding tests that never fail lowers it, so the rate is only meaningful next to the noisy tests named below.

## Pitch targets (from the October film), held-out cell

- Catch at least 15/18 of faults (83.3%; at least 7/8 here): **5/8 = 62.5%, NOT met**.
- At most 5% clean false alarms: **10.3% (3/29 tests), NOT met**.
- No worse than the person-written suite: **not measured** (no `--baseline` given).

Detectable on every seed (1): yes, all faults in every cell.

## Noisy on clean reserve data (fails on rows nobody faulted)

- `trip_distance_range`: 2 failing rows of 5000 (error_if 0)
- `fare_amount_range`: 2 failing rows of 5000 (error_if 0)
- `improvement_surcharge_values`: 2 failing rows of 5000 (error_if 0)

## Held-out faults on reserve data, fault by fault

| fault | kind | column | detectable | caught | by | fires but noisy |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| H01 | null_burst | DOLocationID | yes | yes | dolocationid_not_null | - |
| H02 | set_value | VendorID | yes | **no** | - | - |
| H03 | set_value | trip_distance | yes | **no** | - | trip_distance_range |
| H04 | set_value | store_and_fwd_flag | yes | yes | store_and_fwd_flag_values | - |
| H05 | shift_time | tpep_pickup_datetime | yes | **no** | - | - |
| H06 | set_value | passenger_count | yes | yes | passenger_count_values | - |
| H07 | drop_rows | - | yes | yes | row_count_band | - |
| H08 | set_value | mta_tax | yes | yes | mta_tax_values | - |

Held-out faults lost **only** to noise: H03. For one clean row, its faulted row and the check that fails, run `python -m sf.explain out/<run>`.

## What this can and cannot show

- One table (NYC TLC yellow taxi), one month (January 2024), 5,000-row samples.
- One seed per fault; 8 held-out faults, so one fault moves the rate by 12.5 points and the interval is wide.
- The faults are faults *we thought of*; the oracles only prove each one *can* be caught by a simple check.
- The clean slices are real records with real quirks: a 'false alarm' is a test firing on unfaulted data, which in production is an alert someone must read, not necessarily a wrong rule.
- Dev faults on dev data were visible to the loop while it built the suite: that row is not evidence.
