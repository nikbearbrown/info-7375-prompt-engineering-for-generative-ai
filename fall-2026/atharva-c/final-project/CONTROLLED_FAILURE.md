# CONTROLLED FAILURE: predicted, triggered, caught, recovered

| Step | What | Who | Status | Record |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Prediction written | Claude (drafted); **Atharva to confirm** | done, `ecef57f` | [PREMORTEM.md](PREMORTEM.md) |
| 2 | Triggered on purpose | Claude ran it, 2026-12-13 | done, `747001c` | `out/run-20261213-heuristic/eval/` |
| 3 | Caught by an independent check | `sf.evaluate`, plus dbt as a second engine | done | `out/run-20261213-heuristic/eval/report.md`, `out/evidence/dbt-crosscheck-heuristic.txt` |
| 4 | Reviewed recovery | **Atharva** decides and runs it | **not done** | section 4 below |
| 5 | Re-checked once on the reserve slice | **Atharva** runs it | **not done** | `out/<revised-run>/eval-reserve/` |

## 1. The prediction (before anything ran)

[PREMORTEM.md](PREMORTEM.md), committed in `ecef57f`. That is before `sf/` existed (`f8b6d76`) and before held-out data was first read (`747001c`):

> A suite generated from the dev slice will look perfect on dev and noisy on held-out: (1) all 8 dev faults caught, no dev noise; (2) at least 3 tests fail on the clean held-out slice; (3) at least 2 held-out faults go uncaught even though a test aimed at their column exists.

## 2. The trigger

The loop ran once with the `heuristic` proposer on the dev slice (`out/run-20261213-heuristic/`). Then `sf.evaluate` ran the resulting 7-test suite on the held-out slice. The suite was **unapproved**, and the report says so in its title. Commands:

```bash
python -m sf.loop --proposer heuristic --run-id run-20261213-heuristic
python -m sf.propose out/run-20261213-heuristic
python -m sf.evaluate out/run-20261213-heuristic
```

An earlier run (`out/run-20261213-heuristic-v0-truncated/`) caught only 2 of 8 dev faults because of a bug: the heuristic proposed 30 tests once, and the budget kept 12. That bug was fixed (`853e38b`) **before** held-out data was read. The v0 run is kept as evidence and was never evaluated.

## 3. What happened, and what caught it

Output of `sf.evaluate` (`out/run-20261213-heuristic/eval/report.md`):

| cell | caught | 95% Wilson | noisy tests on that clean slice |
| :--- | ---: | :--- | ---: |
| dev faults on dev data (tuned on, so not evidence) | 7/8 | [0.53, 0.98] | 0 |
| dev faults on held-out data (data shift) | 4/8 | [0.22, 0.79] | 3 |
| **held-out faults on held-out data** | **1/8** | [0.02, 0.47] | 3 |

Noisy on clean held-out rows:

- `tpep_pickup_datetime_range`: **5,000 of 5,000** rows. The heuristic copied the dev maximum, `2024-01-10 23:47:37`, as a limit.
- `pulocationid_range`: 1 row. The dev minimum was 4.
- `fare_amount_range`: 3 rows. The dev maximum was exceeded.

**dbt agrees.** In a scratch copy with a **fixture** approval (not a human one), `dbt build` on the exported suite passes 8/8 on dev and fails exactly those 3 tests on held-out (`out/evidence/dbt-crosscheck-heuristic.txt`).

**Why the check is independent.**

- `sf.evaluate` reads data and faults that the loop's policy refuses to open (`tests/test_spec_policy.py::test_loop_cannot_read_heldout`, `tests/test_loop_gate.py::test_loop_never_sees_heldout_faults`).
- dbt runs the exported SQL through a different engine path.

### The prediction against the result

| Part | Predicted | Observed | Verdict |
| :--- | :--- | :--- | :--- |
| (1) | 8/8 dev, 0 dev noise | 7/8. D03 (pickup/dropoff swapped) uncaught: the heuristic has no cross-column rule. 0 noise. | **wrong** on the count |
| (2) | ≥ 3 noisy on clean held-out | 3 | **right** |
| (3) | ≥ 2 held-out faults lost although a test on their column exists | only H05 (the pickup range is saturated). The other 6 misses have **no test on their column at all**. | **wrong**, and the reason matters |

**What the prediction missed.** The loop's own selection rule did most of the damage. It keeps a test only if it catches a *new dev* fault, so it threw away the heuristic's tests for `VendorID`, `store_and_fwd_flag`, `passenger_count`, `mta_tax`, `DOLocationID` and `row_count` (28 rejected as `redundant`, `out/run-20261213-heuristic/trace.jsonl`). Those are the columns the held-out faults hit. The overfitting is in the loop's design, not only in the thresholds.

### Added 2026-12-14: detectability, seed spread and the pitch targets

On `out/run-20261214-heuristic-v2/` with `--seeds 10`:

- All 16 faults are detectable by their oracles, so the misses are the suite's, not impossible faults.
- The result is the same on all 10 seeds: 7/8, 4/8, 1/8. Which rows a fault touches does not matter for these column rules; whether a test exists on the column does.
- **Disclosure:** this re-read the held-out slice and held-out faults for the same, unchanged v2 suite. Nothing was tuned between the two reads, and the suite proposal is byte-identical (fingerprint `91c1a3372056`). The held-out set is now seen more often, which is why the reserve slice stays unread for the recovery.
- The film's targets are **not met**: 1/8 = 12.5% against at least 83.3% (at least 7/8), and false alarms 3/7 = 42.9% against at most 5%.
- `out/run-20261214-heuristic-v2/explain.md` shows each fault as a clean row against a faulted row.

## 4. Recovery (Atharva's decision; not yet done)

**Start from `out/run-20261214-heuristic-v2/`, not the trigger run.** After the review fixes (fingerprint v2 covers every proposal field), the trigger run's proposal fingerprint `ce0862d51e8e` is stale. A fresh heuristic run on the fixed code gave the **identical** suite and scorecard (fingerprint `91c1a3372056`) and the same evaluation: 7/8, 4/8, **1/8**, with 3 noisy tests (`out/run-20261214-heuristic-v2/eval/report.md`).

The choice is a person's, because it trades alert noise against catching faults on columns the dev catalogue never touched. Options, each recorded by a command:

- **(a) Revise the noisy tests.** Drop the pickup range or widen it to a documented limit, set `PULocationID` to 1–265 (the TLC zone table), and give fare a domain maximum:
  ```bash
  python -m sf.revise out/run-20261214-heuristic-v2 --by atharva --why "<your reason>" \
      --drop tpep_pickup_datetime_range --set pulocationid_range.min=1 --set fare_amount_range.max=1000
  ```
- **(b) Keep column tests that catch no dev fault.** Set `keep_redundant: true` in `budget.json` (a protected file: make it a dated, committed edit), then re-run the loop.
- **(c) Both.**

Then, for the new run folder:

```bash
python -m sf.propose out/<new-run>
python -m sf.approve out/<new-run> --approver atharva      # you review every test, type the fingerprint
python -m sf.export  out/<new-run>
python -m sf.evaluate out/<new-run> --reserve             # ONCE: the held-out slice is spent now
```

**The held-out slice is spent.** Any choice made after reading section 3 is tuned on held-out results. The number to report for the recovered suite is the reserve number (Jan 21–31), read once.

*TODO-ATHARVA: after you run it, write here what you changed and why, the reserve result, and whether you sign.*
