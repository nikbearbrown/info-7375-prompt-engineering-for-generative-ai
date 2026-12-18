# Fresh run with the current budget, evaluated on held-out data (Claude, 2026-12-18)

**What this is.** An AI-assisted check run on Dec 18 (see [STRANGER-RUN.md](../../STRANGER-RUN.md)) reported that a fresh run gives different numbers from the README. Claude reproduced it: in a fresh clone of the local `final-project` branch at `9892691`, with `budget.json` unchanged (`"keep_redundant": true`), Claude ran

```
python -m sf.loop --proposer heuristic --run-id demo     # plateau, 35 tests, 7/8 dev faults (D03 uncaught)
python -m sf.evaluate out/demo --baseline suites/atharva.json
```

**What it is not.** This 35-test suite was never reviewed or approved by anyone, and it is not the approved 29-test suite. It is the suite the loop drafts *before* Atharva's 13-change revision. Running it read the held-out slice again, for a suite that no one tuned on held-out data; the reserve slice was not touched. The report below is copied unchanged.

---

# Evaluation of demo (UNAPPROVED: not the suite in dbt_project/)

Suite of 35 tests. A fault is **caught** when some test fails on the faulted copy **and** passes on the same clean slice; a test that fails on clean rows gets no credit on that slice. Before scoring, each fault's oracle (`faults/oracles.json`) must pass on the clean slice and fail on the faulted copy, or the fault is **not shown detectable**.

| cell | caught | caught of detectable | 95% Wilson (all) | false alarms: noisy tests / suite |
| :--- | ---: | ---: | :--- | ---: |
| dev faults on dev data (tuned on: **not evidence**) | 7/8 | 7/8 | [0.529, 0.978] | 0/35 |
| dev faults on heldout data (Jan 11-20): data shift | 4/8 | 4/8 | [0.215, 0.785] | 6/35 |
| **held-out faults on heldout data (Jan 11-20): the generalisation number** | 7/8 | 7/8 | [0.529, 0.978] | 6/35 |

False-alarm denominator: the number of tests in the suite; a test is a false alarm on a slice when it fails on that slice's clean rows (5000 rows here). Under this denominator, adding tests that never fail lowers it, so the rate is only meaningful next to the noisy tests named below.

## Pitch targets (from the October film), held-out cell

- Catch at least 15/18 of faults (83.3%; at least 7/8 here): **7/8 = 87.5%, met**.
- At most 5% clean false alarms: **17.1% (6/35 tests), NOT met**.
- No worse than the person-written baseline: generated 7/8 vs baseline 4/8: **met** (baseline of 8 test(s); file `suites/atharva.json`, sha256 `6d2af6c56f12`; caught counts only).

Detectable on every seed (1): yes, all faults in every cell.

## Noisy on clean heldout data (fails on rows nobody faulted)

- `tpep_pickup_datetime_range`: 5000 failing rows of 5000 (error_if 0)
- `tpep_dropoff_datetime_range`: 5000 failing rows of 5000 (error_if 0)
- `pulocationid_range`: 1 failing rows of 5000 (error_if 0)
- `fare_amount_range`: 3 failing rows of 5000 (error_if 0)
- `tolls_amount_range`: 4 failing rows of 5000 (error_if 0)
- `total_amount_range`: 3 failing rows of 5000 (error_if 0)

## Held-out faults on heldout data, fault by fault

| fault | kind | column | detectable | caught | by | fires but noisy | baseline caught |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| H01 | null_burst | DOLocationID | yes | yes | dolocationid_not_null | - | no |
| H02 | set_value | VendorID | yes | yes | vendorid_values | - | no |
| H03 | set_value | trip_distance | yes | yes | trip_distance_range | - | yes (trip_distance_non_negative) |
| H04 | set_value | store_and_fwd_flag | yes | yes | store_and_fwd_flag_values | - | yes (store_and_fwd_flag_valid) |
| H05 | shift_time | tpep_pickup_datetime | yes | **no** | - | - | no |
| H06 | set_value | passenger_count | yes | yes | passenger_count_values | - | yes (passenger_count_reasonable) |
| H07 | drop_rows | - | yes | yes | row_count_band | - | no |
| H08 | set_value | mta_tax | yes | yes | mta_tax_values | - | yes (fare_and_total_consistency) |

Held-out faults lost **only** to noise: none. For one clean row, its faulted row and the check that fails, run `python -m sf.explain out/<run>`.

## What this can and cannot show

- One table (NYC TLC yellow taxi), one month (January 2024), 5,000-row samples.
- One seed per fault; 8 held-out faults, so one fault moves the rate by 12.5 points and the interval is wide.
- The faults are faults *we thought of*; the oracles only prove each one *can* be caught by a simple check.
- The clean slices are real records with real quirks: a 'false alarm' is a test firing on unfaulted data, which in production is an alert someone must read, not necessarily a wrong rule.
- Dev faults on dev data were visible to the loop while it built the suite: that row is not evidence.
