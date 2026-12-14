# PREMORTEM: the failure I expect, written before it can happen

*Drafted by Claude (Opus 5.5), 2026-12-13. Committed with the contract and tests, before `sf/` existed, before any suite was generated and before any evaluation ran. **Atharva: confirm or rewrite these predictions in your own words before you sign** ([SIGNOFF.md](SIGNOFF.md)).*

**Disclosure.** Before writing this, Claude profiled a first draft of the data slices (Jan 1–15 against Jan 16–31; the command output is in this session's history, not saved to a file). That profile showed, for example, that `extra` takes values in the second half of the month that it never takes in the first. So the predictions below are informed by that look at the data. They were not made blind.

## The main prediction (this becomes the controlled failure)

The October pitch named this risk: "tests that are tuned to the clean sample (pass everything, catch little)".

> **A suite generated from the dev slice (Jan 1–10) will look perfect on dev and noisy on held-out. With the `heuristic` proposer:**
> 1. it will catch all 8 dev faults on dev data with no test firing on dev clean rows;
> 2. on the **clean held-out slice (Jan 11–20), at least 3 of its tests will fail** on unfaulted rows. The likely culprits: `accepted_values` copied from dev on columns like `extra`, `VendorID` or `improvement_surcharge`, and `range` copied from dev min/max on columns like `tip_amount`, `trip_distance`, `fare_amount` or `total_amount`;
> 3. because a noisy test gets no credit, **at least 2 held-out faults will go uncaught**, even though a test aimed at their column exists.

**Why I expect it.** The heuristic learns the exact observed values and extremes of 5,000 rows. Ten days later the same table has values that 5,000 rows did not contain.

**What would prove me wrong.** Fewer than 3 noisy tests on held-out clean, or at most 1 held-out fault lost to noise.

## The independent check that should catch it

`sf.evaluate` runs the suite on `data/heldout_clean.parquet`. It is independent of the loop in two ways:

- The loop's policy cannot read that file, or the held-out faults (CONTRACT.md, permission policy).
- The evaluator judges clean-data noise and held-out catches on data the loop never saw.

The tests `test_loop_cannot_read_heldout` and `test_loop_never_sees_heldout_faults` check the separation.

## The recovery I expect to need (reviewed, not automatic)

1. A person reads the noisy tests in the evaluation report. For each test, they decide to **drop** it, **widen** it (for example, a range to a documented legal limit instead of the dev extreme), or **raise its `error_if`**. The decision is the person's. Each change is written with `python3 -m sf.revise`, which records who changed what and why.
2. The revised suite is a new proposal with a new fingerprint. It goes back through `sf.approve` and `sf.export`.
3. Because step 1 used held-out results, the held-out slice is now spent. The revised suite is checked **once** on `data/reserve_clean.parquet` (Jan 21–31) with `sf.evaluate --reserve`, and that number is the one reported.

## Other failures I expect (smaller)

| # | Prediction | Where it would show |
| :--- | :--- | :--- |
| P2 | The `claude` proposer returns at least one invalid spec in a real run, such as SQL in `expr` or an unknown column. The validator rejects it, and the run does not crash. | `trace.jsonl` events `rejected-invalid` |
| P3 | A fault that changes no value's validity, only *which* row holds it (shuffling `fare_amount` among rows), is caught by no test of any proposer. | failure case `FC09` |
| P4 | H07 (40% of rows lost) is caught only if the suite has a `row_count` test. Value tests cannot see missing rows. | eval report, H07 row |
| P5 | Nobody will run `sf.evaluate` after export unless the README makes it a numbered step. | STRANGER-RUN.md |
