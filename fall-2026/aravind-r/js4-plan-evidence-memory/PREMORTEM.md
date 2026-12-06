# PREMORTEM: how the shared memory will fail

Written 2026-12-06 and committed **before** the failure is triggered. Nothing below has run yet: no two-watcher run, no forced interleave, no merge code. If a later finding changes a prediction, it is not edited here. A dated "Revision" entry is appended instead.

Code at the time of writing: the runner as of commit `b9cb34df`, memory module `src/memory.mjs` as of `f562cc9c`.

## The failure I predict

**A lost update between two watchers that both read the same version.**

1. Watcher A (`gh-stripe`) and watcher B (`lv-spotify`) both run `read_memory` and see `state/memory.json` at **version 2**, the version the day-2 live run left.
2. A finishes first and commits **version 3**, with its Stripe changes.
3. B reaches `commit_memory` holding `expectedVersion = 2`.

Without a compare-and-swap, B would write its own copy of version 2 plus its Spotify changes as "version 3". That would silently erase A's Stripe changes: the classic lost update.

### What the code at `b9cb34df` will do (prediction 1)

`writeMemory` will see version 3 on disk and throw `STALE_WRITE` (expected 2, current 3). The runner will then:

- write nothing, so A's version 3 stays intact;
- record a `stale_write` event in B's trace;
- skip `summarize` and `verify_summary`;
- exit with code **12**.

So the update is **not lost silently**. But B's work for that run is lost: its Spotify listing, diff and liveness results never reach memory. That is review #7, still open. The test `STALE_WRITE at commit ...` in `test/run.test.mjs` and the saved demo `evidence/runs/20261206T214834Z-stale-write-demo-SIMULATED/` show this behavior with one simulated writer. Neither of them used two real watchers.

## What the design should do

PLAN.md §4 requires this: on `STALE_WRITE`, re-read, merge, and try the compare-and-swap **once** with the new version. A second `STALE_WRITE` stops the commit with nothing written.

The fix I will build after review, test first:

1. On `STALE_WRITE`, B re-reads memory, which is now version 3, and checks its integrity.
2. B re-applies **its own run** (the same listing, liveness and claims for `lv-spotify`) to version 3, using `applyRun(v3, runB)`.
   - This is a merge, not an identical retry. The base is different (version 3 instead of 2), the content written is different (it now includes A's Stripe facts), and the expected version is different (3 instead of 2).
   - No request or claude call is repeated.
3. B tries the compare-and-swap with `expectedVersion = 3`. If that succeeds, memory is at **version 4**.
4. If that try also gets `STALE_WRITE`, B stops with nothing written and exits 12.

## How I will trigger it

A **forced interleave of two real OS processes**, not a simulation of the second writer:

1. Start watcher B (`lv-spotify` only) with a hold-before-commit flag. B reads version 2, fetches its live listing and runs its liveness checks. Then it waits just before `commit_memory`, until a release file exists.
2. While B waits, run watcher A (`gh-stripe` only) to completion. A commits version 3.
3. Create the release file. B continues and tries its commit with `expectedVersion = 2`.

Both watchers will make live requests: 1 listing plus at most 4 single-posting GETs each, within budget. All output will be saved under `evidence/runs/` with a timestamp, plus a short README that names the interleave.

## How I will judge the result

The design **worked** only if all of these hold:

- B's trace shows `stale_write` with expected 2 and current 3, then a merge retry based on version 3, then `memory_commit` from version 3 to version 4.
- In version 4, every `gh-stripe` posting record is identical to its record in version 3 (deep-equal). Nothing A wrote was lost.
- In version 4, B's `lv-spotify` facts carry B's run id.
- The content hash B wrote differs from what B would have written on version 2, so this was not an identical retry.
- B's summary passes summary-vs-trace with `memory_version` = 4.

If any of these fails, I will record it as a failure of the design, with the output.

## Where I expect the merge to be weak (predictions 2 and 3)

These are predictions. They have not been checked.

- **Prediction 2: B's `memory-changes.json` will be misattributed.** The runner computes it as the difference between the version B first read (version 2) and the version B committed (version 4). It will therefore list A's Stripe changes as if B's run had made them, unless the diff is taken against the version B merged onto (version 3).
- **Prediction 3: the merge is only safe because the watchers' boards do not overlap.** B's diff and liveness results were computed against version 2. If A and B both watched the same board, re-applying B's older listing onto A's newer facts could reset A's newer results (for example, a posting A found gone). Nothing here checks for overlapping boards. This premortem does not cover that case, and this project does not trigger it.
- **Not predicted to show up: the lock.** If the two processes reach `writeMemory` within the same few milliseconds, one gets `MEMORY_LOCKED`, which the runner also treats as a stop (exit 12) with no retry. The forced interleave separates the two commits by seconds, so I do not expect it to exercise this.
