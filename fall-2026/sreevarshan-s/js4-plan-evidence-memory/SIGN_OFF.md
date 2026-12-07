# Sign-off — Job-Search Agent 4

## Checked
All tests named below are in tests/ and were written by Claude Code. None was written by me before reading Claude's code.

- PLAN.md was committed before any code: git log shows cc04f2d (PLAN v0.1) before 0d8deea (first code)
- Six review findings in PLAN.md: verified by me by comparing v0.1 with v0.2 and running grep (PLAN.md 6a)
- 47 passed postings load and join to JS2 URLs, with none excluded: by running js4/load_postings.py; tests/test_load_postings.py::test_real_data_loads_47_with_https_urls and ::test_real_data_files_are_not_modified
- Liveness on the real APIs: 35 live, 12 gone, 0 errors (output/liveness_results.json, run 2026-11-30T16:59:42Z); "live" needs HTTP 200 with a matching id: tests/test_liveness.py::test_never_live_without_200 and ::test_200_with_wrong_or_missing_body_id_is_not_live
- The 12 gone postings are absent from each board's current list, and the 35 live ones are present (output/confirmation/confirm_gone_result.json; a one-off script, no test)
- Memory version 1 (run_1) matches liveness_results.json for all 47 postings; version 2 (run_2, seeded) diffs as 47 of 47 unchanged (output/memory_v1.json, output/memory_v2.json, output/run_2_diff.md): tests/test_memory.py::test_real_liveness_results_make_valid_memory and tests/test_steps_6_9.py::test_run_2_same_data_all_unchanged_and_planted_change_detected
- A stale write is rejected and memory.json is unchanged, with the same sha256 before and after (output/stale_write_demo.txt): tests/test_memory.py::test_wrong_expected_version_raises_and_writes_nothing, ::test_two_writers_with_same_expected_version_only_one_wins, and tests/test_steps_6_9.py::test_stale_write_demo_rejects_and_leaves_file_unchanged
- The planted error (live_count + 10) is caught by a cross-check that does not reuse the generator's code (output/verification_report.md): tests/test_verify.py::test_planted_error_is_caught, ::test_planted_error_caught_without_its_label and ::test_verify_does_not_reuse_the_generator
- The premortem failure happens without the lock and not with it (output/premortem_result.txt): tests/test_steps_6_9.py::test_unlocked_append_loses_one_workers_notes and ::test_locked_append_keeps_both_workers_notes
- Posting titles are handled as data, never run as code: tests/test_workers.py::test_injection_title_is_processed_as_a_string, ::test_code_like_titles_are_never_executed and ::test_workers_source_has_no_dynamic_code
- The project runs from a clean extraction of the zip alone, using the bundled inputs in inputs/ (sha256 in inputs/MANIFEST.json): tests/test_inputs.py::test_every_bundled_file_matches_its_manifest_hash, ::test_code_reads_only_bundled_inputs and ::test_scorer_is_the_exact_file_used_in_run_1
- The planted error is also caught against the trace (35 in the trace, 45 in the claim): tests/test_verify.py::test_real_planted_summary_is_caught_by_the_trace and ::test_trace_check_catches_a_claim_the_trace_contradicts
- Fresh is not true: 12 postings in JS2's saved 2026-11-06 responses are gone on 2026-11-30, shown with a labelled seeded state that does not modify memory_v1.json or memory_v2.json (output/fresh_not_true/FRESH_NOT_TRUE.md): tests/test_fresh_not_true.py::test_diff_shows_the_12_postings_gone_since_the_snapshot and ::test_demo_does_not_modify_memory_versions
- 179 tests pass, both in eng_job_4 and from a clean extraction of the zip alone, with 0 failed and 0 skipped (run by Claude Code on 2026-12-01 and again on 2026-12-06). 165 passed before the 2026-12-01 fixes

How: On 2026-11-30 I ran pytest myself and got 165 passed; that was before the 2026-12-01 fixes, which added 14 tests. The current 179-test result (0 failed, 0 skipped, in eng_job_4 and from an isolated extraction of the zip with no sibling projects) was run by Claude Code on 2026-12-01 and 2026-12-06; I read its output. All tests were written by Claude Code, not by me. I ran the grep and arithmetic checks on PLAN.md myself; I approved each live network run before it happened; I read liveness_results.json (47 postings, 35 live, 12 gone), stale_write_demo.txt (stale write rejected, hashes match), and verification_report.md (planted error caught) in Terminal myself. Claude Code ran the remaining checks; I read the results.

AI-assisted external cross-check (not performed by me): ChatGPT reviewed six exact-ID postings against accessible public career pages on 2026-11-30. It corroborated two public listings but could not independently establish the current ATS states for the other four because of cached pages and access restrictions. No conflict with the agent's results was established. I examined the resulting AI-assisted report (output/external_checks/JS4_AI_Assisted_External_Check.md); I did not personally perform these six web checks.

## Not checked
- Whether a gone posting was reposted under a different id or title
- Whether Greenhouse's or Lever's terms of service allow this polling
- Whether 404 still means "removed" on a later day (confirmed for run_1 only)
- Any real change over two days: run 2 reuses run_1's data
- Redirect blocking in js4/liveness.py: written, but not tested against a real server
- The 18 entry_level_candidate flags and the 35 scores were not re-checked by hand (evidence matrix rows 9 and 10)
- Prompt injection against an AI model: no model reads posting text in this agent
- My own manual check of individual postings against their ATS addresses: not done; the AI-assisted cross-check above is not a substitute for it

## Not claiming
- This agent does not apply to any job, send any email, or log in anywhere
- "Live" means the ATS API returned the posting on 2026-11-30. It does not mean the role is still being filled
- The top 5 is a tie-break among 9 postings that all score 100, not a ranking
- "entry_level_candidate" means no seniority word in the title, not that the role is entry level
- worker_a and worker_b are not independent opinions
- Run 2 is not a second day of evidence

## Driver's seat

| Task | Claude does | I do | Why judgment stays mine |
|---|---|---|---|
| Plan | Review the plan, find gaps, apply fixes I approve | Write PLAN.md v0.1, verify each review finding | A plan I didn't check isn't my plan |
| Liveness | Build the checker, run it when I say so | Approve live runs and the extra confirmation requests | Network requests to real services need my yes |
| Memory | Version, reject stale writes, diff | Decide when a new run happens and what it is labelled | What counts as a new day is my call |
| Workers | Score and flag postings | Set the scorer weights (JS3) and the seniority word list | The weights and words are my assumptions |
| Verify | Cross-check claims, plant an error | Read the verification report before trusting the summary | A check I didn't read isn't evidence |
| Independence | Propose checks and say how each differs from what produced the claim | Decide which checks count as independent evidence | Claude wrote both the generators and the checks, so it cannot judge its own independence. The board-list check counts; the liveness checker re-confirming itself does not |
| Shortlist | Report live postings and flags | Decide which postings are worth applying to | I decide what is worth my time |

Signed: Sreevarshan Sathiyamurthy, 2026-12-06
