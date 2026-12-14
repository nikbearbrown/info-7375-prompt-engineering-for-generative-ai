# Evaluation of run-20261214-heuristic-v2 (UNAPPROVED: not the suite in dbt_project/)

Suite of 7 tests. A fault is **caught** when some test fails on the faulted copy **and** passes on the same clean slice; a test that fails on clean rows gets no credit on that slice. Before scoring, each fault's oracle (`faults/oracles.json`) must pass on the clean slice and fail on the faulted copy, or the fault is **not shown detectable**.

| cell | caught | caught of detectable | 95% Wilson (all) | false alarms: noisy tests / suite |
| :--- | ---: | ---: | :--- | ---: |
| dev faults on dev data (tuned on: **not evidence**) | 7/8 | 7/8 | [0.529, 0.978] | 0/7 |
| dev faults on heldout data (Jan 11-20): data shift | 4/8 | 4/8 | [0.215, 0.785] | 3/7 |
| **held-out faults on heldout data (Jan 11-20): the generalisation number** | 1/8 | 1/8 | [0.022, 0.471] | 3/7 |

False-alarm denominator: the number of tests in the suite; a test is a false alarm on a slice when it fails on that slice's clean rows (5000 rows here). Under this denominator, adding tests that never fail lowers it, so the rate is only meaningful next to the noisy tests named below.

## Pitch targets (from the October film), held-out cell

- Catch at least 15/18 of faults (83.3%; at least 7/8 here): **1/8 = 12.5%, NOT met**.
- At most 5% clean false alarms: **42.9% (3/7 tests), NOT met**.
- No worse than the person-written baseline: generated 1/8 vs baseline 4/8: **NOT met** (baseline of 8 test(s); file `suites/atharva.json`, sha256 `6d2af6c56f12`; caught counts only).

## Seed spread (10 seeds per fault; seed 0 = the catalogue)

| cell | caught per seed | min | median | max |
| :--- | :--- | ---: | ---: | ---: |
| dev faults on dev | 7, 7, 7, 7, 7, 7, 7, 7, 7, 7 | 7 | 7.0 | 7 |
| dev faults on heldout | 4, 4, 4, 4, 4, 4, 4, 4, 4, 4 | 4 | 4.0 | 4 |
| held-out faults on heldout | 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 | 1 | 1.0 | 1 |

Per fault, how many seeds it was caught on:

- dev faults on dev (not evidence): D01 10/10, D02 10/10, D03 0/10, D04 10/10, D05 10/10, D06 10/10, D07 10/10, D08 10/10.
- held-out faults on heldout: H01 0/10, H02 0/10, H03 10/10, H04 0/10, H05 0/10, H06 0/10, H07 0/10, H08 0/10.

Detectable on every seed (10): yes, all faults in every cell.

## Noisy on clean heldout data (fails on rows nobody faulted)

- `tpep_pickup_datetime_range`: 5000 failing rows of 5000 (error_if 0)
- `pulocationid_range`: 1 failing rows of 5000 (error_if 0)
- `fare_amount_range`: 3 failing rows of 5000 (error_if 0)

## Held-out faults on heldout data, fault by fault

| fault | kind | column | detectable | caught | by | fires but noisy | baseline caught |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| H01 | null_burst | DOLocationID | yes | **no** | - | - | no |
| H02 | set_value | VendorID | yes | **no** | - | - | no |
| H03 | set_value | trip_distance | yes | yes | trip_distance_range | - | yes (trip_distance_non_negative) |
| H04 | set_value | store_and_fwd_flag | yes | **no** | - | - | yes (store_and_fwd_flag_valid) |
| H05 | shift_time | tpep_pickup_datetime | yes | **no** | - | - | no |
| H06 | set_value | passenger_count | yes | **no** | - | - | yes (passenger_count_reasonable) |
| H07 | drop_rows | - | yes | **no** | - | - | no |
| H08 | set_value | mta_tax | yes | **no** | - | - | yes (fare_and_total_consistency) |

Held-out faults lost **only** to noise: none. For one clean row, its faulted row and the check that fails, run `python -m sf.explain out/<run>`.

## What this can and cannot show

- One table (NYC TLC yellow taxi), one month (January 2024), 5,000-row samples.
- 10 seeds per fault (which rows are changed, not which faults); 8 held-out faults, so one fault moves the rate by 12.5 points and the interval is wide.
- The faults are faults *we thought of*; the oracles only prove each one *can* be caught by a simple check.
- The clean slices are real records with real quirks: a 'false alarm' is a test firing on unfaulted data, which in production is an alert someone must read, not necessarily a wrong rule.
- Dev faults on dev data were visible to the loop while it built the suite: that row is not evidence.
