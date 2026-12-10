# Sign-off and driver's seat: Job-Search Agent 4

## Sign-off

**Sign-off — Job-Search Agent 4**

**Checked:** the plan, the evidence checks, the shared memory, the two live runs and the planted failures. The properties checked, and the tests that check them (in `tests/`, plus `wrong_versions.py` and `review/check_plan.py`):
- **The plan's order is acyclic and executable, and the budgets fit:** `review/check_plan.py` (all PASS: graph, producers, reads and writes, request and time budgets); `test_budgets_equal_plan_section_6`; `test_config_has_only_allowed_keys`; `test_path_allow_list`.
- **A summary number that differs from the evidence is caught (the planted "42 in the trace, 99 in the claim" case):**
  - `test_s12_catches_a_planted_summary_number`;
  - live data: `demo/planted-summary-99/`, where 155 became 99 and S12 named exactly that number.
- **Claims point to the right posting and quote the source exactly:**
  - `test_a_claim_citing_another_postings_text_is_rejected`, `test_an_altered_excerpt_is_rejected`;
  - `test_a_claim_moved_to_another_posting`, `test_a_tampered_raw_file`.
- **A false "not stated" claim is caught, and an ambiguous one is not called an error:**
  - `test_an_incorrect_not_stated_claim`;
  - `test_s12_check_8_finds_17_contradictions_and_1_unverified_in_day1s_own_claims`;
  - `test_a_revenue_target_is_not_pay`;
  - `test_export_control_is_never_counted_as_visa_or_work_authorization_wording`.
- **The shared memory rejects a stale write and keeps both workers' changes:**
  - `test_stable_lock_rejects_the_stale_write_and_one_rebuild_keeps_both`;
  - `test_v10_design_loses_an_update` (v1.0's design, kept as the planted failure);
  - `test_a_stale_write_is_rejected_logged_and_changes_nothing`, `test_the_lock_file_is_never_replaced`, `test_snapshots_are_create_only`;
  - live data: two real stale writes rejected and rebuilt, with nothing lost (`memory/write-log.jsonl`).
- **Fresh is not true, and every fact is labeled:**
  - `test_fresh_is_not_true_a_remembered_posting_answers_404`, `test_every_fact_has_a_source_label`;
  - live data: 8 of 8 sampled not-listed Anthropic postings gave 404 on Day 1.
- **Posting text is data, never instructions:** `test_injection_is_data_and_changes_no_decision`, `test_posting_text_outside_quoted_untrusted`, and the paired control in `demo/injection-constructed/`.
- **Stops and refusals:** `test_a_429_is_not_retried`, `test_a_timeout_is_retried_once_after_the_wait`, `test_a_listing_redirect_stops_the_run`, `test_a_404_listing_fails_and_is_never_counted_as_empty`, `test_a_suspicious_drop_is_flagged_and_its_evidence_kept`, `test_the_time_rule_leaves_lookups_not_looked_up`, `test_live_and_seeded_runs_are_kept_apart`.
- **The checker shares no code with the agent, and no step calls a model:** `test_s12_imports_none_of_the_agents_code`, `test_no_step_calls_a_model_or_reaches_another_host`.
- **Every planted wrong version is caught:** `wrong_versions.py`, 13 of 13 on Python 3.9.6 and 3.13.5.

**How:**
- **By hand:** I reviewed the documented plan revisions and demonstration results. I approved the stable-lock correction, immutable snapshots, the suspicious-drop FLAG decision, and the existing time-budget approach. After the independent audit identified incorrect absence claims, I selected Option A to improve extraction and verification. I also approved preserving the original Day 1 evidence and accepting the completed Day 2 results without requesting a third live run. The automated tests and implementation were executed through Claude Code, not manually written or executed by me.
- **By a test I wrote before reading Claude's code:** none. Claude wrote every test.
- **By recomputation, run by Claude:**
  - **S12, the independent checker:** it recomputed every count from the saved raw listings and memory snapshots on Day 1 (2026-12-05) and Day 2 (2026-12-06), and both passed. On Day 1's unchanged claims, it found the 17 known errors.
  - `checks/verify_memory_v1.py` checked memory version 1 against JS2's files (21 of 21).
  - All 60 automated tests passed, and all 13 planted wrong versions were detected on both Python 3.9.6 and 3.13.5.
- **With Claude's help:** Claude wrote all the code, the tests and the documents' drafts, ran every command, and found the 18 wrong Day 1 claims in a read-only audit (`SOURCES.md`). The plan review was by a separate, fresh Claude Code session. Claude checked each review finding's factual premise; my verdicts are provisional acceptances, not my own verification of each finding (`review/REVIEW-CHECK.md`).

**Not checked:**
- **That a listed posting is still open.** Only 4 still-listed Anthropic postings were looked up, and none from OpenAI.
- **That the 157 Anthropic and 188 OpenAI missing postings are really gone.** Only 8 were confirmed by lookup. OpenAI has no lookup endpoint on the allow-list.
- **That the 496 Day 1 "not stated" claims that "hold" under S12 check 8 are true.** Check 8 found nothing; that is not proof. The 11 unverified ones are listed for a person to read.
- **The decisions and scores.** They come from JS3's filter and were not re-audited in JS4.
- **The corrected claim rules (entry A) on a live new posting.** Day 2 had none.
- **Whether Day 2's identical listings came from a cache.**
- **Greenhouse's and Ashby's terms of use.** They were not re-read during JS4.
- **The lock across machines, or without POSIX `flock`.**
- **The review findings still marked "Needs verification"** in `review/REVIEW-CHECK.md`.
- **Network activity.** It was not monitored independently of the agent's own trace.

**Not claiming:**
- That the agent finds every relevant job, or that its decisions are right.
- That "missing from the listing" means "closed".
- That the Day 1 → Day 2 diff shows change over time. The runs were 2.5 hours apart, with byte-identical listings.
- That S12 is an independent opinion. It is independent code, written by the same author as the agent.
- That the two watchers are two opinions. They are one implementation applied to two inputs.
- That any absence claim is proven.

**Signed:** Yash Saraf, December 6, 2026

## Driver's seat

| Area | What Claude should do | What I should do | Why |
|---|---|---|---|
| The plan | Draft the steps, graph, evidence conditions and budgets; run mechanical checks on them (`check_plan.py`) | Decide what the agent may do and when it must stop; approve each version before any run | A plan encodes my risk choices, such as FLAG not BLOCK, and the time rule |
| The review | Run a fresh, tool-less session; check each finding's premises against code and data | Choose the counterexample that changes the plan; decide which findings to accept | Accepting a criticism is a judgment, not a fact a model can settle |
| Evidence checks | Write checks that read different input from the producer; plant defects and show they are caught | **Decide which check counts as independent**, and what "fails differently" must mean here | The checker and the agent share an author; only I can weigh that |
| Shared memory | Implement the versioned write, the race test and the snapshots; trigger the failure only after my premortem is committed | Write the premortem predictions; review the triggered failure | A premortem written after the failure is not a premortem |
| Live runs | Make only allow-listed GETs within the budget; record every request and response | Approve each live run and its date; never let the agent apply, message or log in | The boards and the job search are mine to be responsible for |
| Claims about postings | Extract claims with exact evidence; flag ambiguous text as "unclear" or "unverified" instead of guessing | Read the unverified cases; decide what I rely on | Pay, remote and sponsorship decide whether a job is worth my time |

## Why deciding which check counts as independent stays mine

This assignment helped me understand that independent verification is not simply about running another test. S12 correctly detected the planted summary error, but its original checks missed incorrect absence claims. The additional audit identified those problems by examining the posting evidence differently.

The two watchers also cannot be considered fully independent because they share the same implementation and memory-management logic. Even though they process different job boards, a common error in their code could affect both results.

I believe the responsibility for deciding which checks are trustworthy should remain with me. Automated tools can identify errors, generate evidence, and recommend corrections, but I must review their limitations and decide whether the available evidence supports the conclusions.
