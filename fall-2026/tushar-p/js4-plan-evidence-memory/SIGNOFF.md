# Sign-off — Job-Search Agent 4

Tushar Patel · INFO 7375 · Fall 2026  
Prepared December 4, 2026

## Checked

The evidence below supports a bounded assessment of JS4.

| Property | Named check or test | Recorded result and evidence |
|---|---|---|
| Stale proposals cannot overwrite a newer memory version | `test_case01_ashby_stale_write_rejected_with_version_conflict`, `test_case02_rejected_write_leaves_files_unchanged`, `test_case03_reread_and_merge_recovers_both_updates` | Controlled offline case: Ashby’s v1 proposal was rejected after Greenhouse committed v2; rejection left hashes unchanged; merging produced v3 with both updates. `evidence/expected-cases/` and `evidence/expected-vs-actual.md`. |
| Version history also holds in the live run | `checks/memory_history.py` | Ashby committed first; Greenhouse’s stale proposal was rejected, then merged into v3. No postings were lost, and final memory matched v3. `evidence/checks/live-day2/memory-history.txt`. |
| Posting instructions remain data | `test_case04_injection_text_round_trips_and_is_not_followed` | Synthetic instruction-like text survived serialization without changing other statuses, the allow-list, limits or requests relative to the control. `evidence/expected-cases/`. |
| Workers share one attempt budget | `test_case05_two_threads_share_one_30_attempt_budget` | Synthetic workload requested 45 attempts; 30 were used and attempt 31 was refused. Exit 4; remaining lookups were recorded as unchecked. `evidence/expected-vs-actual.md`. |
| A competing run cannot enter the same output root | `test_case06_second_supervisor_refused_while_first_holds_root` | Competing run refused with exit 5 during execution and cleanup, without creating a run folder. `evidence/expected-cases/`. |
| Deadline and forced-kill paths preserve the lock and detect inconsistent memory | `test_case16_deadline_stops_new_attempts`, `test_case16_forced_kill_keeps_lock_and_memory_consistent`, `test_case16_inconsistent_memory_fails_next_startup` | Offline checks, including shortened kill timings, passed. These are not observations of a live forced kill. `evidence/expected-vs-actual.md`. |
| Anomalous listings do not trigger bulk removals | `test_case07_08_10_anomalous_listing_has_no_aggregate_and_no_bulk_change`, `test_case09_622_jobs_passes_the_count_threshold` | Zero, 300 and conflicting duplicates were anomalous; 622 passed the count threshold against 777. `evidence/expected-cases/`. |
| The single-job route has a narrow permission boundary | `test_case11_numeric_stripe_id_allowed`, `test_case12_to_15_lookup_denied_before_any_request` | Retained numeric Stripe ID allowed; nonnumeric ID, other board, query string and other host denied before transport. Case 11 depends on the retained-ID assumption recorded in BUILD-NOTES A1. |
| Imported memory preserves the baseline | `test_import_expectations_777_170_32`, `checks/import_recount.py` | Stripe 777, Notion 170, Linear 32; total 979. Hashes checked and v1 matched memory at import. `evidence/import/independent-recount.txt`. |
| New counts match the saved listings and baseline | `checks/new_count.py` | Stripe 79, Notion 16, Linear 1. `evidence/checks/live-day2/new-count-recount.txt`. |
| Summary corruption is detectable | `test_case17_synthetic_summary_checker_clean_and_corrupted`, `test_case18_real_planted_error_on_the_live_day2_summary`, `checks/summary_check.py` | Clean live summary passed 97 recomputed values. A copy with Stripe new changed from 79 to 80 failed with exit 1; original remained unchanged. `evidence/checks/live-day2/planted-error/`. |
| Closure claims have lookup evidence | `checks/stripe_liveness.py` | Twenty selected Stripe IDs were absent from the listing and returned HTTP 404. `evidence/checks/live-day2/stripe-liveness-ab.txt`. |
| Ashby absence is not treated as closure | `checks/ashby_membership.py` | Eleven Notion and two Linear IDs were absent and unknown; no violations. `evidence/checks/live-day2/ashby-membership.txt`. |

The final recorded suite at `40924ee6` is **279 passed, 0 skipped**: 204 inherited tests, 21 EXPECTED-case tests and 54 additional Claude-written tests. This document does not represent another test run.

## How

- **By hand:** I ran `python -m agent.supervisor live --config config/boards.json` in Terminal on December 4. Run `run-20261204T175113Z-77684b` finished with exit 0, 23 attempts and memory consistent at v3.
- **By a test I wrote before reading Claude’s code:** EXPECTED.md was committed before implementation, I drafted the expected outcomes and the N → N + 1 corruption. Claude Code wrote the test implementations. I distinguish pre-code expectations from personally authored tests.
- **By recomputation, with Claude Code’s help:** the count, summary, membership and history checks operated on saved artifacts. They provide a separate computation, not a second independent source of truth.
- **With Claude chat’s help:** initial decision suggestions, plan review R1–R5, follow-up review and the Claude Code prompts.

## Not checked

1. **Day-2 G3 location verification.** The location checker ran on November 22 JS3 data, not the December 4 JS4 run. Seeing unchanged fields for three postings does not substitute for rerunning that check.
2. **The truth of conflicting Stripe location fields.** Toronto versus office US remains unresolved. “San Francsico” suggests a spelling-sensitive failure, but no employer confirmation was obtained.
3. **The other 87 absent Stripe postings.** They were not looked up. The 20 lowest eligible IDs were selected, not a random sample.
4. **Individual Ashby liveness.** Membership supports listed-at-observation status; absence alone does not prove closure.
5. **Sponsorship entailment or current policy.** All 17 saved sponsorship quotes were empty. The checker returned NOTHING TO CHECK, not PASS.
6. **Pay and remote eligibility.** No pay claim was verified; a remote flag does not establish where a candidate may legally or practically work.
7. **Every possible concurrency or crash schedule.** Controlled stale writes and kill paths do not establish correctness under all races, power failures or filesystem faults.
8. **Provider completeness.** Schema checks, declared totals and the 80% threshold do not prove the provider returned every posting.
9. **Live reappearance behavior.** Reappeared was zero because the imported baseline records were all live. This run did not demonstrate a real reappearance.
10. **A fresh-clone installation.** The recorded environment used packages copied from JS3 and later pinned. The supplied record does not establish a successful clean install from those pins.

## Not claiming

I am not claiming that JS4 finds every suitable job, verifies sponsorship, establishes current eligibility, or proves that every remembered posting is still live. “New” is scoped to JS4 memory since the imported JS3 baseline, not all JS1–JS3 history.

I am not claiming that two watchers are two independent opinions. They read different boards but share implementation, rules, memory and limits. A common rule error can affect both. The separate checkers can catch transformation errors while still trusting the same saved input.

I am not claiming that a passed suite proves every implementation choice is correct, or that a check written by the same coding assistant is free of shared conceptual mistakes.

## Driver’s seat

| Work | Claude contribution | My responsibility | Record |
|---|---|---|---|
| Plan and boundaries | Claude chat suggested decisions and reviewed the plan; Claude Code checked the review against files | Decide scope, budgets, refusal behavior and review changes; understand the accepted plan | `20836137`, `8ed5038e`; `evidence/review/` |
| Expected outcomes | Claude Code implemented tests | Review the predictions and disclose the assistance; preserve the pre-code record | `99f768b7`; EXPECTED.md |
| Implementation and tests | Claude Code wrote the new code, checkers and tests | Understand the behavior and decide whether evidence supports its use | `33f4c015`, `cd5ef85a`; BUILD-NOTES.md |
| Baseline import | Claude Code imported and recounted the saved JS3 run | Accept the baseline scope and its limits | `63eb7735`; `evidence/import/` |
| Live execution | Claude chat provided the command; the supervisor bounded execution | I ran the day-2 command in Terminal | `run-20261204T175113Z-77684b`; evidence preserved in `5341c1bb` |
| Verification and error planting | Claude Code ran the checks and corrupted a summary copy | Judge what the checks establish and what remains unresolved | `5341c1bb`, `40924ee6`; `evidence/checks/live-day2/` |
| Independence judgments | I did the matrix analysis | Decide which checks fail differently enough to support each claim; shared sources can defeat separate implementations | EVIDENCE-MATRIX.md; December 4 document review |
| Final sign-off | I drafted this account from the shared records | Review, revise and personally sign or withhold; nobody else can make that trust decision for me | This document |

## Decision

**Signed** - Tushar Vimalbhai Patel 12/04/26