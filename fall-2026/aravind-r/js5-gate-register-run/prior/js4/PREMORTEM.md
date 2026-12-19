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

---

## Results, 2026-12-06 (appended after the triggers; nothing above was edited)

### Trigger #1, pre-fix (commit `640a3fe8`, run `evidence/runs/20261206T220433Z-premortem-trigger-1-pre-fix/`)

The interleave was forced with two real processes (`tools/interleave.mjs`). The code was the runner at `8d4a2b58`. Its STALE_WRITE handling is unchanged from `b9cb34df`; that commit only added the watcher options.

| Prediction 1 | What happened | Match |
|---|---|---|
| B reads v2 | B read v2 and was held with `expected_version 2` | yes |
| A commits v3 | A exited 0 and committed v3 | yes |
| B gets STALE_WRITE (expected 2, current 3) | `stale_write` with expected 2, current 3 | yes |
| nothing written; A's v3 intact | memory after B is **byte-identical** to memory after A (`cmp`) | yes |
| B skips summarize and verify_summary; exit 12 | B exited 12, with no `memory_commit` and no summary | yes |
| B's run is lost, loudly | the lv-spotify hash is unchanged by B; B's report says STALE_WRITE | yes |

**Something the premortem did not predict:** the run output recorded absolute local paths: the hold file in the trace, and the plan path in `plan-check.txt`. Commit `1af02910` fixed this test-first. The trigger #1 text files were redacted, and the redaction is noted in their INTERLEAVE.md. The earlier committed runs (day 1, day 2, the stale-write demo) still contain the path in their `plan-check.txt`.

### Trigger #2, post-fix (commit `f458a054`, run `evidence/runs/20261206T220618Z-premortem-trigger-2-post-fix/`)

The merge was built test-first (`78bbc614` red, `c70f79ad` green), and then the same interleave was run.

| Pass criterion | What happened | Met |
|---|---|---|
| `stale_write` (expected N, current N+1), then a merge retry on N+1, then `memory_commit` N+1 to N+2 | `stale_write` expected 3, current 4; `merge_retry` base_version 4; `memory_commit` 4 to 5 | yes |
| every gh-stripe record in the final version deep-equal to the version after A | 959 of 959 gh-stripe records are equal in v4 and v5; the gh-stripe hash is the same | yes |
| B's lv-spotify facts carry B's run id | all 110 listed Spotify postings have `last_seen_run` = B. The 24 removed on day 2 keep their older run ids, as intended | yes |
| merged content hash differs from the first attempt (not an identical retry) | first `bfea1cfe…`, merged `07aba8dd…` | yes |
| B's summary passes summary-vs-trace with the final version | `ok: true`, `memory_version` 5 | yes |

**Diverged: the version numbers.** The premortem said versions 2, 3 and 4. Trigger #1 consumed v3, so trigger #2 ran on v3, v4 and v5. The behavior was the same.

**Prediction 2 (a misattributed `memory-changes.json`) held only in part.** B's file still says `version_before: 3`, but B merged onto v4, so the file's base is wrong, as predicted. Its lists were empty, though. The file records only added postings and status changes. A's run changed 750 Stripe records (`last_seen_run` and provenance), but it added none and changed no status. So A's changes did not show up in B's file. The flaw exists. This data did not exercise it. I left it unfixed.

**Prediction 3 (same-board overlap)** was not triggered here. It is tried separately below if time allows.

**The lock (`MEMORY_LOCKED`) did not occur,** as predicted: the two commits were about 0.2 s apart.

**Also seen:**
- A's 4 single-posting checks in trigger #2 all returned HTTP 200 for postings still in the listing. These are the first `live` results from a real board; until now every real check had returned 404.
- B shortlisted no Spotify posting, so it made no claim. In a Spotify-only run, the filter gave every Spotify posting `reject`.

### Trigger #3 plan, 2026-12-06: prediction 3 (same posting, same board), written before it runs

**Why it is SIMULATED.** Claude still fails to authenticate (checked 2026-12-06 with one tool-less call), so a model-vs-rule pair of writers is not possible. Scores are not stored in memory, so two scoring schemes cannot conflict on a stored fact. The fact that two writers on the same board can conflict on is a posting's **status**. A real board cannot be made to drop a posting on cue, so this trigger uses a stubbed network and a private memory file. It is labeled SIMULATED.

**Setup.**
- Memory v1 has `gh-stripe:X` as live.
- Watcher B (gh-stripe) reads v1. Its stubbed listing still contains X. It holds before its commit.
- While B holds, watcher A (gh-stripe) runs. A's stubbed listing no longer contains X, and A's single-posting check of X returns 404. A commits v2 with X `gone`, with check provenance.
- B is released. It gets STALE_WRITE, re-reads v2, and re-applies its own run.

**Prediction.**
- B's re-applied listing sets X back to `live`. `applyRun` treats every listed posting as live and replaces the status provenance.
- B commits v3, and both watchers exit 0.
- No warning, conflict record or failed edge says that a `gone` from a 404 was overwritten by an older listing. The merge silently picks the last writer.

If this prediction holds, it is a finding about the design, not a pass.

### Trigger #3 result, 2026-12-06 (run `evidence/runs/20261206T220807Z-premortem-trigger-3-same-posting-SIMULATED/`, SIMULATED)

**The prediction held. This is a finding against the design.**

| | v1 | v2 (A) | v3 (B, after merge) |
|---|---|---|---|
| `gh-stripe:1001` status | live (listing) | **gone** (single-posting 404, method check) | **live** (B's older listing, method api) |

- Both watchers exited 0. B's run had 0 failed edges.
- B's report says only that memory moved and that B re-applied its results. Nothing says that a `gone` backed by a 404 was overwritten by an older listing. The merge silently picked the last writer.

**Worse than predicted:**
- B's `merge_retry` event shows `merged_content_hash` **equal to** `first_content_hash` (`d6868576…`). On a board both watchers own, re-applying B's run onto v2 produced exactly what B would have written onto v1.
- Every posting on that board was overwritten with B's facts: all three records in v3 carry B's `last_seen_run`, and none of v2's records survive unchanged.
- So on an overlapping board the "merge" is in effect an identical retry, and A's whole update is lost. That is the classic lost update, through the merge path instead of around the compare-and-swap.
- The trigger #2 result holds only because its watchers' boards were disjoint.

**Not fixed.** A fix would need per-fact precedence, for example that a newer check or fetch time wins, or that a `gone` from a 404 is never reset by an older listing. Or it would need a refusal to merge when the boards overlap. Neither is built.

### Note, 2026-12-06 (after an external audit)

The trigger #1 result above says the earlier committed runs (day 1, day 2, the stale-write demo) still contain the absolute local path in their `plan-check.txt`. Commit `960c5dd5` later redacted those paths, along with the same path in other committed evidence files: 25 files in all. Git history still has the originals. The sentence above is left as written.
