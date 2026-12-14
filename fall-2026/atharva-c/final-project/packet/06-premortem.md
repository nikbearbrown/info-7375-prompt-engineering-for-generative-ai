# 06 · Premortem

The full premortem is [PREMORTEM.md](../PREMORTEM.md), committed in `ecef57f`. That is before `sf/` existed (`f8b6d76`) and before held-out data was first read (`747001c`). Claude drafted it; Atharva has to confirm it.

**Main prediction:** a suite generated from Jan 1–10 looks perfect on dev and is noisy on Jan 11–20. At least 3 tests fail on clean held-out rows, and at least 2 held-out faults go uncaught although a test on their column exists.

**Outcome** ([CONTROLLED_FAILURE.md §3](../CONTROLLED_FAILURE.md#3-what-happened-and-what-caught-it)):

| Part | Verdict |
| :--- | :--- |
| 3 noisy tests | right |
| 8/8 dev faults | **wrong**: 7/8 |
| "lost although a test on their column exists" | **wrong**: the main cause was the loop pruning those column tests as redundant |

**Smaller predictions P2–P5, status on 2026-12-14:**

- **P2** (the claude proposer emits invalid specs): **not tested.** No claude run yet.
- **P3** (a shuffle fault is invisible): **confirmed** by FC09.
- **P4** (H07 needs a `row_count` test): **confirmed**. H07 was missed, because `row_count_band` was pruned as redundant.
- **P5** (nobody runs evaluate unless the README numbers it): **open** until the stranger run.

Disclosure: Claude profiled a draft split of the data before writing the premortem, so the predictions were informed by that look at the data.
