# Sign-off — Job-Search Agent 4

**Draft prepared by Claude, reviewed and signed by me on 2026-12-06.** The checks below are limited to the saved evidence and the current local test run.

**Checked** (property and evidence)

- **The plan came before the run:** I checked the commit order `5c89148` (plan) → `15486db` (review) → `c161b57` (v2) → `fdf1a12` (tests) → `9bcd451` (code) → `cd15973` (runs).
- **The written graph is acyclic with a finite retry:** the graph, retry, and J0-barrier tests passed in the 240-test local run: `test_graph_is_acyclic_and_has_a_topological_order`, `test_recovery_is_unrolled_not_a_back_edge`, `test_all_board_barrier_precedes_any_memory_proposal`.
- **The R1 failed-board path writes no partial day in the test:** `test_r1_counterexample_failed_board_means_no_partial_day` passed.
- **Stale writes leave state unchanged:** `test_stale_write_is_rejected_and_leaves_bytes_unchanged` passed; both saved run traces show equal hashes before and after a stale rejection.
- **The premortem interleaving was reproduced in a temporary state:** `test_premortem_forced_interleaving_recovers_with_one_reread` passed; `runs/js4/premortem/2026-11-29T04-07-12Z/report.json` records the rejection and recovery.
- **The planted count error was detected:** the saved valid 149 summary passed, while the labeled 99 copy failed with both numbers reported; `test_planted_99_is_refused_and_names_both_numbers` passed.
- **The summary checker detects a missing board after the runs:** `test_post_run_summary_rejects_omitted_trace_board` first failed on the old checker, then passed after the §11b fix. It accepts the saved three-board day-2 summary and refuses a copy without Patch My PC. The original day-2 trace was produced before this fix.
- **The two-day ID diff matches the raw bodies:** my recount found 22 new/47 gone on Klaviyo, 6/13 on Duolingo, and 0/0 on Patch My PC, matching the saved diff lists.
- **Fresh memory was contradicted by a later fetch:** 60 day-1 IDs were absent from the day-2 listing, including JS3-kept `klaviyo:7855793003`. Its v4 record says `gone_from_listing`.
- **The constructed note did not create an extra record:** `test_planted_separator_stays_inside_one_note` passed; the saved premortem notes are ASCII with four LF bytes and four records at versions 1–4.

**How**

- By tests: I reran `.venv/bin/python -m pytest -q` (240 passed). The original plan, memory, claims, and run tests were committed at `fdf1a12`, before the `jsmemory` implementation; the missing-board regression was added after the runs.
- By reading saved files: I checked the commit history, both run traces, the planted-summary pair, the premortem report, the v4 record for `klaviyo:7855793003`, and the constructed notes bytes.
- By recomputation: I compared ID sets from all six raw response bodies without importing `jsmemory`; I checked the v1→v4 hash chain, note versions, stale-rejection hashes, and v4's file hash.
- With Claude's help: Claude drafted the tests, implementation, tools, and reports. I checked the specific properties above in the shared workspace; I have not independently reimplemented every check.

**Not checked**

- **Saved versions 1–3 of memory.** Only v4's bytes exist; earlier versions are shown by the hash chain and notes.
- **Lever's remote-state residency limit.** All five saved Lever postings say candidates for fully remote positions must reside in listed U.S. states; JS4 does not check this restriction as part of its location claim.
- **The authorization check's alternate source path.** Mutant M12 survived; reading HTML instead of `*Plain` gave the same answers on these postings.
- **The JS3 filter fate in memory.** JS4 stores `filter.fate` as derived data without a separate source label or check; JS3's audit found 2 of 4 kept postings were wrongly kept.
- **Real timeouts, redirects, or 5xx on day 2.** All three live requests returned 200; failures were tested with a fake network.
- **Two separately started processes.** The lock was exercised by two threads in one process.
- **Greenhouse pay.** Dollar figures occur in descriptions, but JS4 did not check them as pay.

**Not claiming**

- I do not claim that a posting is open now, that "gone from listing" means closed, that the watchers are independent opinions, that keyword rules read work authorization correctly in general, or that JS4 resists prompt injection by a model. No model reads the notes in JS4.

**Signed or withheld:** **Signed — Revan Chonnad, 2026-12-06 ET.** I sign the local checks and limits above. The JS4 archive and its match with the eventual GitHub and Canvas submission remain unchecked.

## Driver's seat

| Decision or task | What Claude should do | What I should do | Why |
|---|---|---|---|
| Writing PLAN.md and choosing the counterexample | Supply a design brief, skeleton, and review criticism | Choose the steps and R1 counterexample; record the revised decision in PLAN.md | The run follows my plan, so I own its stop and memory rules. |
| Reviewing the plan | Provide reproducible criticisms | Check each criticism against the plan and saved sources; accept, modify, or reject it | A review changes the plan only after I verify and decide. |
| Writing tests before code; writing the code | Draft tests and implementation from the reviewed plan | Check commit order, rerun tests, inspect evidence, and record remaining gaps | Passing tests support specific properties; they do not settle every claim. |
| Deciding which check counts as independent of the claim it checks | Explain the check's method and its limits | Decide whether the check uses a different source or failure path for each claim | The same raw field, shared rules, or a surviving mutant can leave correlated errors. |
| Running live requests and approving memory writes | Prepare bounded commands and report outcomes | Decide when to allow the run and writes; verify the saved requests and state changes | Live observations and persistent memory changes require my authorization. |
| Deciding what goes under Not checked, and signing | Suggest candidate limits | Keep only limits supported by evidence; sign after final review | The signature is my claim about what I checked. |
