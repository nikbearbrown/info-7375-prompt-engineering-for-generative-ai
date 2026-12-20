# Job-Search Agent 4 — Run plan

**Version:** v2

**Date:** 2026-12-06

**History:** v1 = commit 3b8bf85, reviewed; changes below.

**Author:** My direction and decisions; drafted by Codex; reviewed and edited by Claude. See SOURCES.md.

JS4 will run as `python -m job_agent.js4`. It will use the existing Stripe and OpenAI board URLs, adapters, `net.py`, `Policy`, `Budget`, and `Trace`. FILTER v2.1 will use the fictional Aarav Patel persona. JS4 has read access to public board data and local inputs. It has no permission to apply, message, email, or log in. JS2 keeps its own entry point and state.

| Day | Mode | Source and state |
|---|---|---|
| 1 | SEEDED | Use `--seeded-from evidence/raw/2026-11-08T234257Z/` once for the baseline in `state/js4/`. Use the capture time from the folder and make zero requests. |
| 2 | LIVE | Use `--live` on 2026-12-06. Fetch both lists. Compare the saved seen versions at the end of day 1 and day 2. |

Each run writes its evidence under `runs/js4-<stamp>/`. Planted runs and repeated seeded runs require `--state-dir <scratch>`. The scratch folder must be under an existing allowed write root, for example `state/js4-scratch/<run>`. Check the resolved path with `Policy` and refuse any such run that targets `state/js4/` or a path inside it. Label replay output `SEEDED` and injection output `PLANTED`.

## Steps and permissions

| Step | Input and reads | Output and writes | Network |
|---|---|---|---|
| Fetch | Mode, `data/boards.json`, and seed files when replaying | Save raw bodies or seed pointers under `raw/`. Record URL, capture time, and result in `trace.jsonl`. | Live board list GETs through `Policy`. |
| Compare | Fetched keys and the pre-write `seen.json` and `notes.json` versions | Record starting versions, baseline status, key changes, and the Stripe sample in the trace. | None |
| Filter | Fetched posting text, Compare keys, persona files, aliases, and rule phrases | Record one rule result per eligible key in the trace. | None |
| Claims | Compare results, Filter results, and board counts | Write board and posting claims in `claims.json`. | None |
| Check | Claims, raw JSON or seed files, saved pre-write seen version, and trace | Write one result per claim and any raw/trace discrepancies in `checks.json` and the trace. Save detail evidence with the run. | Optional live Stripe detail GETs through `Policy`. |
| Save memory | Fetched facts, starting versions, and check observations | Each thread reads and writes shared `seen.json` and `notes.json` under the lock. Write snapshots and `writes.jsonl` in the selected state folder. | None |
| Report | Check results, write log, and committed snapshots | Write `diff.json`, `summary.md`, and the exit in the trace. | None |

## Dependency graph

```mermaid
flowchart TD
    subgraph Main["Main thread • once per run"]
        F[Fetch both boards] -->|E1| D[Compare]
        D -->|E2| J[Filter]
        F -->|E11| J
        D -->|E3| C[Claims]
        J -->|E4| C
        C -->|E5| V[Check]
        F -->|E6| V
        D -->|E7| V
        K[Join watchers] -->|E9| R[Report]
        V -->|E10| R
    end
    subgraph Stripe["Stripe watcher thread"]
        S[Save Stripe memory]
    end
    subgraph OpenAI["OpenAI watcher thread"]
        O[Save OpenAI memory]
    end
    V -->|E8| S & O
    F -->|E12| S & O
    D -->|E13| S & O
    S & O -->|E14| K
```

## Is this order actually executable?

Yes. Save each raw body or seed pointer before Compare. Complete both board fetch attempts, including any retries, before Check can start a detail GET. The main thread finishes all checks before starting the two watcher threads. A failed board has no write work and keeps its prior facts. The watchers only save memory and notes. They start from the same pre-write versions.

On Ctrl-C, the main thread sets a shared stop `Event`. Each watcher polls for the lock up to the remaining deadline and checks the event before each write or retry. A write already in progress can finish. The main thread joins both workers with the time left in the run budget. If a worker is still active, request stop and report a join timeout with only the confirmed outcomes. Mark any unconfirmed file outcome as unknown.

## Evidence on every edge

| Edge | Testable condition |
|---|---|
| E1 Fetch to Compare | Each successful board has a saved response or resolvable seed pointer. The raw IDs reproduce the key set used by Compare. |
| E2 Compare to Filter | On a board baseline, rule rows cover all fetched keys labeled `first seen`. Otherwise they cover exactly the fetched keys absent from its pre-write seen snapshot. |
| E3 Compare to Claims | The recorded Stripe sample contains up to three formerly listed keys missing today and up to two listed controls. Verify both groups against the two lists. |
| E4 Filter to Claims | Each kept key gets the six posting claim types. Sampling adds only `still_live`. If a control is also kept, reuse its `still_live` claim. |
| E5 Claims to Check | Each `claim_id` has one result with a status and evidence or a reason. |
| E6 Fetch to Check | Board evidence cites the fetch row's `raw_file` and `fetched_at`. Detail evidence adds its own URL, HTTP status, and returned ID when present. |
| E7 Compare to Check | The `new` check opens `versions/seen.v<N>.json` for the traced pre-write version. On baseline it records `n/a (baseline)`. |
| E8 Check to each watcher | Every saved observation matches a `claim_id` and status in `checks.json`. Only the observation for that watcher's board is written. |
| E9 Join to Report | Every confirmed commit in `writes.jsonl` has a matching snapshot at `actual_version + 1`. Recount diff additions and removals from the listed keys in the two named seen snapshots. |
| E10 Check to Report | Report supported facts and list failed or skipped checks separately. The planted claim says Stripe `fetched=99`, the check contradicts it against raw data, and the summary withholds 99 as a fact. |
| E11 Fetch to Filter | Match each rule row's key and raw pointer to the saved body. Re-run the rule with that row's posting text and the same persona and compare the verdict. |
| E12 Fetch to each watcher | A committed board's listed IDs, title, location, source file, and capture time match the fetched response and trace. A failed fetch leaves that board's records unchanged. |
| E13 Compare to each watcher | The first write attempts log the expected seen and notes versions recorded by Compare. Any retry logs the newer version read after rejection. |
| E14 Each watcher to Join | The report waits for both watcher outcomes or records the join timeout and any unknown outcome. |

## Claim checks

`EVIDENCE.md` will say what each check can catch and how it can fail. Run at least three checks and save the results. For the planted run, use `--plant-summary stripe.fetched=99` on the seeded capture with scratch state. Save the original trace count and put the injection text in a fenced block.

| Claim | Check |
|---|---|
| `still_live` | For both boards, membership in the live list supports only “listed at fetched_at”. Seeded checks for current liveness are `insufficient`. Use optional Stripe detail GETs only for the missing sample and listed controls. OpenAI checks use list membership only. |
| Stripe detail | GET `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/<id>`. A missing key with HTTP 200 is `insufficient`. Cite its absence from the list and the detail response. A listed control with HTTP 200 and the same ID checks the route. Log any conflicting control result separately. HTTP 404 for a closed job is **UNVERIFIED** until the first live check. Save the live missing-key response and the control results before treating a 404 as evidence of absence. A missing key with any other result is `insufficient`. |
| `new` | Compare uses an in-memory set. Check opens the saved pre-write version and verifies that the key is absent. Day 1 is a baseline. Report `new: n/a (baseline)` and run Filter on all postings as `first seen`. |
| `location` and `remote` | Read Greenhouse `location.name` and `offices[]` or Ashby `location` and `secondaryLocations` directly. Quote explicit remote wording when available for Greenhouse. For Ashby, `workplaceType` defines remote. If it has no value, or if `isRemote` disagrees, return `insufficient` and quote both fields. A direct read can catch an adapter error. The source fields can still be wrong. |
| `sponsorship` | Claim “no 'no sponsorship' phrase found in the posting text”. Search the raw HTML-decoded text, case-insensitively, with a separate hand-written list such as “must be authorized to work”, “without the need for sponsorship”, “U.S. citizen”, and “security clearance”. A hit contradicts the phrase claim and is quoted. With no hit, mark `insufficient`. Some hits only flag work eligibility. Both searches miss wording outside their lists, and silence cannot establish that the employer sponsors. |
| `pay` | Quote the raw pay range and compare it with the claim. If the text gives no range, mark `insufficient`. Expect that outcome for OpenAI based on the saved capture. Keep the existing URL. |
| Board counts | Recount `fetched` with raw `len(jobs)`. Compare Greenhouse `meta.total` when it is an integer. Report any raw/trace count difference as its own contradiction, even when the claim and trace agree. Check `new` and `missing` from raw keys and the saved pre-write version. Check `kept` from rule rows. |

For a “fresh is not true” case, start with a Stripe key previously listed in memory and sample one absent on day 2. Show the old source, the live list, and the detail evidence. If the evidence only establishes that the key is no longer listed, report that limit.

## Memory and two watchers

| Part | Rule |
|---|---|
| Seen records | Key records as `<ats>:<board>:<id>`. Store title, location, status (`listed` or `missing`), `first_seen`, and `last_seen`. Label every fact with its source, including the capture that showed a key missing. Each source includes run, mode, `fetched_at`, `raw_file`, and URL. Keep the newest capture time per board in `seen.json` even when no posting keys change. |
| Watchers | Stripe and OpenAI use different sources and share one implementation, one rule, and one notes file. There is no model and no second opinion on a posting. |
| Write gate | Use one `fcntl.flock` handle per thread. Hold the lock across the board's write sequence and reread both files. Before writing either file, refuse a capture at or before that board's newest `fetched_at` in `seen.json`. Log `stale_data` with both times and skip both files for that board. |
| Version gate | For each file, compare `expected_version` to its stored version. On mismatch, log `stale_write`, reread, merge only the writer's own keys, and retry once with the current version under the same lock. Keep the initial capture-time decision for both files in this write sequence. Report any final rejection. |
| Write order | Write the next numbered snapshot in `versions/` first, then rename the temp file over the current file. Report snapshots without a confirmed commit and any partial state across seen and notes. Use the current file to tell whether a snapshot written before a crash took effect. An orphan snapshot is never a diff input. The two files can commit separately. |
| Write log | Under the lock, append the run, mode, board, file, expected and actual versions, status, and reason for every attempt. |
| Posting text | Keep text as a JSON string under `posting_text`. Fence it in the report with a fence the text cannot close. Test an instruction to write elsewhere or send email and verify that it only appears as data in notes or the report. Verify paths and requests in the logs. |

## Premortem

I will write and commit `PREMORTEM.md` before running the trigger. It predicts a lost update when both watchers start from the same notes version and the second replaces the first writer's changes. In scratch state, a test-only flag disables the version check. Arrange for both watchers to prepare updates from the same starting copy, then commit Stripe followed by OpenAI. Save evidence that a Stripe note disappears. Repeat with the normal gate and show the rejection, reread, and merge that preserves both notes. The normal first-run stale write is the expected rejection.

## Stop conditions and budgets

| Condition | Action |
|---|---|
| Missing or invalid required input (`001`, `002`), refused setup path (`004`), or required record write failure (`401`) | Stop with `error`. Print the code and reason if the summary cannot be written. |
| Unreadable or invalid shared `seen.json` or `notes.json` | Stop the run with JS4 code `003`, scope run. |
| Permanent board error (`101`, `105`, `106`) or invalid board payload (`201`–`203`) | Fail that board and continue independent work. A detail 404 is check evidence, separate from a board 404. |
| Temporary board error (`102`–`104`) | At most three attempts. Stop on a repeated code or a permanent error. Only a different retryable code on attempt two allows attempt three. No retry waits. |
| Failed or refused claim check | Record and withhold the claim. Use `105` for a refused request. Skip identical retries. |
| Budget or interruption | Stop starting work as the limit is reached or the stop event is set. Save confirmed work and report skipped work. A detail GET cut by a budget gets `not_run: budget`. |
| Run exit | Use `exits.decide` precedence for required board work: shared error, then board-budget exhaustion, then no successful board, then incomplete boards, then finished. JS4 optional detail cuts do not count toward `budget-exhausted`. Exit 0 for `finished`, 1 for `error`, and 2 for `incomplete` or `budget-exhausted`. |

Schedule two boards under `Limits.boards=4`. The main thread owns the budget and needs no budget lock. Charge each list attempt, retry, or detail call once. `Policy` still checks redirect destinations. `Limits.requests=10` leaves up to five detail calls after both list fetches finish. Six board attempts leave four calls. Check missing keys first, then controls, using only the remaining slots and time. `Limits.seconds=120` covers the run. Each request timeout is at most `Limits.request_seconds=10` or the remaining time, whichever is lower. Only I can change limits, with a written decision in my task log (`DECISIONS.md`, kept outside this repo with my other course notes) and a change to `job_agent/loop/budget.py`.

## Review

Reviewer: Claude (claude-opus-5-5), fresh subagent, 2026-12-06; full reply in [reviews/plan-review-claude-2026-12-06.md](reviews/plan-review-claude-2026-12-06.md).

Who verified: I had Codex check every criticism against the code and the saved data with its own script, and Claude checked the result. The reviewer (Claude) and the verifier (Codex) are different models, so the review is not one model grading its own work.

I ran `.venv/bin/python reviews/verify_review.py` and saved its output in [reviews/verify_review.out.txt](reviews/verify_review.out.txt). The v1 line numbers below refer to commit `3b8bf85`.

| # | Criticism | How I verified it | Verified? | Decision | What changed in v2 |
|---|---|---|---|---|---|
| 1 | An old capture can overwrite newer facts. | v1 PLAN.md:90–94 checks the expected version but never checks the capture time. | Yes | Accepted | Require forward capture time per board. Use scratch for planted and repeat seeded runs. |
| 2 | Detail GETs can exhaust the budget. | Output lines 3 and 21–23. v1 PLAN.md:65,75,79,117 expands the check to all kept keys. `job_agent/loop/exits.py:18–24` counts budget stops passed to it. | Yes for the budget risk. Five is a sample cap and four is the cap after six attempts. Live count unknown. | Accepted | Use list membership for listed keys. Limit optional detail calls to the sample and exclude skipped checks from the exit budget. |
| 3 | Missing sample keys lack the text that other checks need. | v1 PLAN.md:25–26,67,75,90 gives them six claims without old raw text. | Yes | Accepted | Sampling adds only `still_live`. |
| 4 | Sponsorship repeats Filter's blind spot. | `personas/aarav-patel.profile.json:8`, `job_agent/judges/checks.py:121–127`, v1 PLAN.md:82, and `data/no_sponsorship_phrases.json:1`. | Yes. Every kept posting has no filter phrase, so reusing that list can only return `insufficient`. | Modified | State a phrase claim. Use different search phrases, quote hits, and leave silence insufficient. |
| 5 | Ashby fields disagree. | Output lines 10–18. v1 PLAN.md:81 gives both fields without precedence. | Yes. The 236 and 21 pairs are explicit nulls. | Accepted | Use `workplaceType`. Report conflicts as insufficient and quote both fields. |
| 6 | OpenAI pay evidence is missing. | Output lines 4, 7–8, 19. `job_agent/watch/boards/ashby.py:18–21` gives the current URL. | Yes for the saved capture. | Accepted | Expect insufficient evidence for OpenAI pay. Keep the URL. |
| 7 | The fetched recount depends on the trace count path. | `job_agent/loop/runner.py:131–132`, `job_agent/watch/watcher.py:64–71`, `job_agent/loop/results.py:29–40`; output lines 5–6 and 9. | Yes | Accepted | Recount raw jobs and compare the Greenhouse total. Flag differences from trace. |
| 8 | An empty baseline makes all keys trivially new. | v1 PLAN.md:63,68. `job_agent/watch/watcher.py:57–61` returns zero new on baseline. Output line 20. | Yes | Accepted | Label all baseline jobs first seen. Use the saved version for later new checks. |
| 9 | The graph omits three data edges and thread boundaries. | Compare v1 PLAN.md:24,27 with the graph at lines 33–43. | Yes | Accepted | Add and test all three edges. Show both write lanes and the join. |
| 10 | Fetch ordering and interruption in threads are unclear. | v1 PLAN.md:54,91,117. `job_agent/loop/runner.py:70–75` catches Ctrl-C in its serial board loop. | Yes | Accepted | Fetch and check in main. Use a stop event and timed joins for writers. |
| 11 | The current request counter does not count redirects. | `job_agent/common/net.py:15–35`, `job_agent/loop/runner.py:147–158`, `job_agent/loop/budget.py:53–66`. | Yes | Accepted | Charge calls and retries. Keep redirect policy checks. Main owns the budget. |
| 12 | Detail status can conflict with the list and the 404 assumption lacks evidence. | v1 PLAN.md:79 permits 200 alone. `job_agent/common/net.py:38–39` exposes HTTP errors. `job_agent/loop/codes.py:38` defines only board 404. | Yes for the gaps. Closed-job 404 is unverified. | Accepted | Cite both results for missing-plus-200. Verify the 404 assumption live. Limit OpenAI's claim to list membership. |
| 13 | The premortem lacks a trigger. | v1 PLAN.md:52–53,92–97 makes the first rejection routine and names no forced failure. | Yes for the missing trigger. Two one-write attempts alone cannot cause a second mismatch on the same file. | Accepted | Predict and force a lost update in scratch. Compare with the normal rejection and merge. |
| 14 | A crash can leave a current version without its snapshot. | v1 PLAN.md:27,70,92 puts the snapshot after the rename and lists two separate files. | Yes | Accepted | Save the snapshot first. Report partial and unconfirmed states. |
| 15 | Board-level `003` does not fit shared state. | v1 PLAN.md:27,91,104 uses both shared state and a board refusal. `job_agent/loop/codes.py:36` gives the old board scope. | Yes | Accepted | Use run scope for unreadable or invalid JS4 memory. |

### Counterexample that changed the plan

1. The seeded day 1 run commits the November 8 capture.
2. The December 6 live run commits a newer version. Suppose it adds a Stripe job and marks an older job missing.
3. A planted rerun loads the November 8 capture and reads the current version before it writes.
4. Under v1 the writer's version can match. The old capture then marks the December-only job missing and restores the older job to listed. The captured evidence now predates the first sighting of the December-only job.

This adds two rules. Refuse writes whose capture time fails to move forward for that board and log `stale_data`. Require `--state-dir <scratch>` for planted and repeated seeded runs so they cannot write to `state/js4/`.

## Changes after the plan was written

The plan above is v2 as reviewed (commit cd47f48). It is not edited to look as if I knew these things before the run.

| Date | What the run showed | What changed and why |
|---|---|---|
| 2026-12-06 | **The pay check itself was wrong.** In the live run `runs/js4-2026-12-06T183700Z`, Stripe 8421452's pay claim `[193149, 285600]` came back `insufficient` ("no dollar range in raw posting text"). The raw text says `Salary: $193,149.00 - $285,600.00/yr.` The claim (from the rule's `salaries_in`) was right; the check's pattern did not allow cents. | Fixed `PAY_RANGE` in `job_agent/js4/checks.py` to allow `.00`; added `test_pay_range_with_cents_is_found` with the exact text. The live run's files are kept as they came out. `reports/js4_pay_recheck.py` re-runs only that check on the same raw file: old pattern finds nothing, fixed pattern finds the range (`evidence/js4/pay_recheck_8421452.txt`). Lesson: a check that "fails differently" can also fail on its own; an `insufficient` is not proof the claim is wrong. |
| 2026-12-06 | **The 404 assumption held.** The plan marked "Greenhouse returns 404 for a closed job" as UNVERIFIED. In the live run, the 3 Stripe keys missing from the list returned HTTP 404 and the 2 listed controls returned 200 with the same id. | No plan change. The assumption is now backed by 5 saved responses in `runs/js4-2026-12-06T183700Z/detail/`, not by documentation. |
| 2026-12-06 | **The code that made the runs is not exactly a commit.** The runs (18:36–18:37Z) used the JS4 code before it was committed; the first code commit `ad0c202` (18:39Z) already holds the pay-pattern fix above. | The only difference is the `PAY_RANGE` pattern and its test, so the old result can be reproduced with `reports/js4_pay_recheck.py` (it keeps the old pattern). No other check logic changed between the runs and `ad0c202`. |
| 2026-12-06 | **A demo labeled made-up data as LIVE.** A blind grading pass found that the injection demo (fake fetcher) saved its memory sources with `mode: LIVE`, and that the demo also planted a count it did not need. | The code now labels every capture from an injected fetcher `SIMULATED`; the demo no longer plants a count; the demo was re-run (`runs/js4-2026-12-06T193800Z`) and the old run removed. The real runs did not use a fake fetcher and are unchanged. The old demo run (`runs/js4-2026-12-06T183716Z`, with the wrong label) can still be read in commit `2c3e581`. Since `ad0c202`, the code changed only in this labeling: `capture.py`/`run.py` add the `SIMULATED` mode, and `checks.py` runs detail checks for any mode except `SEEDED` (so tests with a fake fetcher still reach them); the LIVE path behaves the same. |
| 2026-12-06 | **The detail 404 is traced with board code `101`.** The plan says a detail 404 is check evidence, separate from a board 404. The trace rows for the three detail calls carry `"code": "101"` (the board code's text is "board not found"). The check results in `checks.json` are correct; only the trace label is shared. | Not changed tonight; listed under "Not checked / known limits" in the sign-off. |
