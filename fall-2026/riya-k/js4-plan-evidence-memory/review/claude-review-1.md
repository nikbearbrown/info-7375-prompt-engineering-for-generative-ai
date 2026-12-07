I couldn't open the JS2 folder (the permission prompt was declined), so the Day 0 findings below are conditional and need checking against what JS2 actually saved. I also haven't checked how Ashby answers an unknown board name.

---

**1. The loser of the stale write can never get past the S5 → S6 edge.**
- **Problem:** The S5 → S6 edge requires `version = v_read + 1` and `parent_version = v_read`. The merge path in §4 always writes `v_read + 2` with `parent_version = v_read + 1`.
- **Scenario:** Day 1, memory is at v1, and both workers read `v_read = 1`. AB has 3 small Ashby boards and finishes first, writing v2. GH's S5 is rejected as stale. GH re-reads v2, merges, and writes v3 (parent 2). The edge check `3 == 1 + 1` fails, so GH's S6 and S7 never run. The report covers only Ashby, and Databricks and Anthropic disappear from Day 1.
- **Also:** The boards are split between the workers, so one of them always loses. The "stale write" path is not an edge case; it runs on every run.
- **Fix:** Define the edge in terms of the version actually written: `version = parent_version + 1`, with `parent_version` being the version the worker last read (`v_read` or the re-read version). Record both `v_read` and `v_merged_onto` in the trace.

**2. "Write only if memory is still at `v_read`" does not prevent the lost update unless the compare and the write are one atomic step.**
- **Problem:** If the code reads `version`, compares it, then writes, that is a time-of-check/time-of-use race.
- **Scenario:** GH and AB both read `version = 1` from `state.json` within the same millisecond. Both pass the compare, both write, and the last one wins. This is exactly the §7 premortem failure, and it happens inside the "real" writer.
- **Fix:** Make one atomic operation the commit point. Either create `versions/state-v{N}.json` with `O_CREAT|O_EXCL` (the second creator gets `FileExistsError`, which is the stale signal), or take an `fcntl.flock` on a lock file around read-compare-write. Then update `state.json` with write-to-temp plus `os.replace`.

**3. The premortem test can pass by luck of timing.**
- **Problem:** "Both workers forced to read at the same moment" is not a mechanism. If AB happens to finish S5 before GH reads, the real writer shows no rejection. The naive writer may also lose nothing if the writes happen not to overlap.
- **Fix:** Use a deterministic interleaving. Put a barrier after both workers' reads, then do the writes in a fixed order (A writes, then B writes) in one process. Assert that the naive writer's final file is missing A's keys and that the real writer raised a stale rejection for B.

**4. Notes have no `v_read`, so "under the same version rule" has nothing to compare against.**
- **Problem:** S0 records only the memory version. Nothing records which version of `notes.json` each worker read. S6 cannot tell a stale notes write from a fresh one.
- **Fix:** S0 records `notes_v_read` separately. S6 uses the same atomic compare-and-write as S5. The edge checks notes' own `parent_version`.

**5. Nothing makes the two files consistent with each other, and a crash can brick the next run.**
- **Problem:** S5 writes two files: `state.json` and `versions/state-v{N}.json`. S6 writes a third. Nothing makes these consistent as a group.
- **Scenario A:** The process dies between writing `versions/state-v3.json` and replacing `state.json`, or vice versa. On the next run, the S0 → S1 sha256 check fails. §4 has no row for this, so every later run stops at S0 with no recovery path.
- **Scenario B:** S5 succeeds, then S6 is stale twice and stops. Memory now says posting X is `gone`, but no note records "gone since". The two files disagree, and nothing reports it.
- **Fix:** Treat `versions/` as the source of truth and `state.json` as a pointer to it. Add a §4 row for "pointer and version file disagree", with a defined action (for example: use the highest version file whose sha256 verifies, and flag it). Add a §4 row for "memory committed, notes not committed", reported in the run's exit status.

**6. The run-wide budgets have no owner when two workers run at once.**
- **Problem:** The 20-request, 10-lookup, and 120-second budgets apply to the whole run. If the workers are separate processes, or each has its own counter, each one believes it has 20 requests, so the run can spend up to 40.
- **Scenario (lookups):** GH spends all 10 liveness lookups on Databricks, because it is first in GH's list. Anthropic postings get no liveness check at all.
- **Fix:** Use one shared counter in the parent process, or a lock-protected counter file, that every request must reserve from before it connects. Split the budget per worker in advance (for example GH: 2 lists + 2 retries + 10 lookups; AB: 3 + 3 + 0).

**7. Which 10 postings get a liveness check is not defined, so the "live" results can't be reproduced or tested.**
- **Problem:** Each of these boards probably lists hundreds of postings (I haven't checked current counts). The plan doesn't say how the 10 lookups are chosen.
- **Scenario:** Two runs on the same input pick different postings and produce different verdicts.
- **Also:** Ashby postings get no lookup at all, because S4 allows only Greenhouse URLs. "Live" for openai and notion therefore rests on the same list response that S3 used. That is checking the source against itself.
- **Fix:** State a deterministic selection rule, for example "the first 5 per Greenhouse board by `id` ascending, among postings with a `new` or `gone` claim". For postings outside the sample, record "live" as `not run: outside sample`. Record every Ashby "live" claim as `not run: no per-posting endpoint on the allow-list`.

**8. Claims marked `not run` have no rule for how they are stored in memory. (Counterexample)**
- **Problem:** The S4 → S5 edge covers only failed checks ("written as `unverified`, never as true"). It says nothing about claims marked `not run`.
- **Scenario:** An openai posting has the claim `live = true`, and its check is `not run` (finding 7). Memory stores it as live, and the report counts it as live. The run looks verified when it isn't.
- **Fix:** Store any claim without a `pass` as `unverified`, including `not run`. The summary should count passed claims separately from `not run` ones.

**9. A liveness lookup that times out is not "gone".**
- **Problem:** S4 has no rule for a lookup that returns a timeout or 5xx. The "a check fails → downgrade to `gone`" row in §4 would treat a network error as evidence that the posting was removed. That is the same mistake §4 forbids for board-level fetches.
- **Fix:** A lookup timeout or 5xx means `not run: transient`. Only a 404 or 410 from the posting URL means `gone`. State whether a lookup gets a retry, and count any retry against the budget.

**10. The S1 retry is an identical retry.**
- **Problem:** The S1 retry sends the same GET to the same URL. That is fine only for a transient fault. A timeout caused by a slow, large response will just repeat.
- **Scenario:** The Databricks list with full content is large. A slow link times out at the same point twice, costing 2 requests and maybe 60 of the 120 seconds.
- **Fix:** Either justify it explicitly as a transient-only retry and keep it, or make the retry differ (for example a longer timeout recorded in the trace). Count the retry's wait against the 120-second budget.

**11. Day 0 replay can't run under the plan's own rules. (Executable-order failure)**
- **Problem 1:** The S0 permission allows reading only this folder and `../js3-filter-tool-score/`. Day 0 reads JS2's saved responses from `../js2-loop-tools-diff/`, which S0 is not allowed to read.
- **Problem 2:** The S0 → S1 edge requires `state.json` and a matching `versions/state-v{version}.json` to exist. Before Day 0, neither exists, so the very first run fails at S0. There is no bootstrap (v0) rule.
- **Problem 3:** The S1 → S2 edge requires the trace's sha256 to match the saved raw file. JS2's trace may not record a sha256 in JS4's format, so the replay fails that edge too.
- **Fix:** Add JS2's folder to the S0 read permission. Define v0 as an empty memory with its own version file. Define how a replayed response satisfies the S1 → S2 edge (for example, hash the JS2 file at load time and record `source: replay`).

**12. Boards missing from the Day 0 seed make "new" wrong on Day 1. (Counterexample; I couldn't check which boards JS2 saved)**
- **Scenario:** The JS2 responses from 2026-11-10 don't include `notion` or `openai`. On Day 1, every posting on those boards counts as `new`, maybe hundreds, and that number goes into the report as fact.
- **Related:** A posting first seen today but with `published` of 2025 also counts as "new".
- **Related:** Greenhouse reposts that give the same job a new id appear as one `gone` plus one `new`.
- **Fix:** Use three labels instead of one:
  - `first_observed`: the board has no baseline in memory.
  - `new_since_v{N}`: the board has a baseline, and the posting was not in it.
  - `published_after_baseline`: the posting's `published` date is after the baseline.

  Only the second may be reported as "new". Check JS2's saved boards against §6 before Day 1.

**13. A board that ends without a parse is protected only for 4xx and empty responses.**
- **Problem:** §4 says memory for a board is unchanged after a 4xx or a 200 with 0 postings. It doesn't say the same for budget exhausted, a 120-second timeout, parse failure, or duplicate ids.
- **Scenario:** The budget runs out after GH fetches Databricks but before Anthropic. "Write what was read" runs S5 with Anthropic's observations empty. A naive merge marks every remembered Anthropic posting `gone`, which is the exact "a failed fetch is not evidence" error.
- **Also:** "Stop at once" and "write what was read" contradict each other.
- **Fix:** State one rule: memory for a board changes only if that board passed the S2 → S3 edge in this run. Say whether S5 runs after the budget is exhausted, and require exit status `budget_exhausted` when it does.

**14. The planted bad board might not return 404.**
- **Problem:** The plan assumes `notarealco-js4` returns 404. I haven't verified what the Ashby endpoint returns for an unknown board name. It could be 200 with an empty `jobs` list, a 200 error body, or a 404.
- **Scenario:** If it returns 200 with an empty list, the board takes the `suspect_empty` path, not `failed`. The test of the 4xx path never runs, but the plan reads as if it passed.
- **Fix:** Define the planted board's pass condition as "takes either the `failed` path or the `suspect_empty` path, and memory is unchanged", and record which path happened. Or confirm the real status once before Day 1.

**15. S1/S2 rely on fields the plain list calls may not return.**
- **Problem (Greenhouse):** As I understand the API, Greenhouse's list endpoint returns posting `content` only with `?content=true`. Without it, S2's `content` is empty, and the sponsorship and pay claims all become `cannot tell` without any error.
- **Problem (Ashby):** Ashby uses different field names (for example `descriptionPlain`, `publishedAt`). I believe pay needs `includeCompensation=true`.
- **Problem (edge check):** The S1 → S2 edge "JSON with a `jobs` list" passes even if the content field is missing.
- **Fix:** Write the exact request URL with query parameters for each board system. Add an edge condition at S2 → S3: "fraction of postings with non-empty `content` ≥ X, else `suspect_truncated`."

**16. Some edge and claim conditions are too vague for a stranger to test.**
- **"Looks like an instruction":** There is no rule or pattern list behind `instruction_like_text`, so the flag can't be tested.
- **"US location / remote":** No rule for cases like "Remote (Canada)", "Remote — Americas", or "SF / London".
- **"No duplicate ids":** It doesn't say whether this is per board or across boards, or what happens on a failure (drop the posting, fail the board, or stop).
- **"Retry after a wait":** No number given for the wait.
- **The sponsorship claim:** It points to EVIDENCE.md, so these edges can't be checked from this file alone.

Fix: give each one a concrete test, such as a list of patterns, a decision table, or a number.

**17. C-TRACE can agree with itself.**
- **Problem:** The summary is written "from the trace", and C-TRACE recomputes the numbers "from the trace". If both use the same aggregation function, C-TRACE always passes. It also can't catch a trace that is wrong.
- **Fix:** C-TRACE must be a separate implementation, for example one that recounts from the raw files and verdict records, not from the trace's own totals. Add a test that plants a wrong number and shows the report is withheld.

**18. S7 is drawn per worker, but the report needs both workers.**
- **Problem:** The graph is a chain for each worker, but one run report has to wait for both workers' S6. That join is missing from the graph.
- **Scenario:** GH reaches S7 while AB is still in S4. The report covers 2 boards. C-TRACE passes, because the trace is consistent at that moment. The exit status says `finished`.
- **Fix:** Add an explicit join before S7. S7 runs once, after both workers reach S6 or a stop. If either worker stopped, the exit status is `incomplete`.

**19. The shared trace has no write rule, and the §2 reason for the snapshot is wrong.**
- **Trace:** Both workers append to the trace, and C-TRACE and S4 depend on it. The plan versions memory and notes but says nothing about the trace. Interleaved or torn appends can corrupt it. Fix: one trace file per worker, merged at the S7 join, or one append per line under a lock.
- **Snapshot reason:** §2 point 1 says the other worker's S5 landing early would make "new" 0 for everything. It wouldn't. The boards are split between workers, so AB's write never touches GH's boards. The snapshot is needed for reproducibility and for global fields, not for the stated reason. If an implementer believes the stated reason, they may merge global fields (`last_run`, totals, `run_id`) without care. Fix: list which memory fields are per board and which are global, and give a merge rule for each global field.

**20. A second stale write loses the worker's data and has no exit status.**
- **Problem:** "If the second write is also stale, it stops." The worker's observations are then lost, which is a lost update of its own data. None of the four exit statuses is assigned to this case.
- **Fix:** Save the rejected observations to a file such as `runs/rejected-<worker>-<run>.json`, and set the exit status to `incomplete`.

**21. Dates have no time zone, and reruns break the day-to-day diffs.**
- **Time zone:** Day 2 is "2026-12-01" without a zone. A run at 19:30 ET on 11-30 is 00:30 UTC on 12-01.
- **Reruns:** If Day 1 is rerun after a fix, memory moves to v3. The "Day 1 → Day 2" diff becomes "Day 1 rerun → Day 2". Worse, a Day 1 rerun diffed against the first Day 1 run shows 0 new and 0 gone, and that can be misread.
- **Fix:** Use UTC dates. Record a `day_label` with each memory version. Define diffs by version pair, not by day name. Say whether a rerun replaces a day or adds a version.