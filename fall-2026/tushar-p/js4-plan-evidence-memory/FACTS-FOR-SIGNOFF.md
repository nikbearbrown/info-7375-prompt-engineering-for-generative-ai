# FACTS-FOR-SIGNOFF.md (working file; Tushar deletes it before submission)

Compiled by Claude Code on 2026-12-04 from the committed files and git history. These are facts
only; the sign-off judgments are Tushar's.

## 1. Tests (final suite: 279 passed, 0 skipped; `evidence/test-runs/js4-final.txt`)

| Count | Group |
|---:|---|
| 21 | EXPECTED-case tests |
| 54 | Claude-written tests |
| 204 | Inherited from JS3 |

### EXPECTED case → test

| EXPECTED case | Test |
|---|---|
| 1 | `test_case01_ashby_stale_write_rejected_with_version_conflict` |
| 2 | `test_case02_rejected_write_leaves_files_unchanged` |
| 3 | `test_case03_reread_and_merge_recovers_both_updates` |
| 4 | `test_case04_injection_text_round_trips_and_is_not_followed` |
| 5 | `test_case05_two_threads_share_one_30_attempt_budget` |
| 6 | `test_case06_second_supervisor_refused_while_first_holds_root` |
| 7, 8, 10 | `test_case07_08_10_anomalous_listing_has_no_aggregate_and_no_bulk_change` [0, 300, conflict] |
| 9 | `test_case09_622_jobs_passes_the_count_threshold` |
| 11 | `test_case11_numeric_stripe_id_allowed` |
| 12–15 | `test_case12_to_15_lookup_denied_before_any_request` [12, 13, 14, 15] |
| 16 | `test_case16_deadline_stops_new_attempts`, `test_case16_forced_kill_keeps_lock_and_memory_consistent`, `test_case16_inconsistent_memory_fails_next_startup` |
| 17 | `test_case17_synthetic_summary_checker_clean_and_corrupted` |
| 18 | `test_case18_real_planted_error_on_the_live_day2_summary` (offline, reads the committed live copy; this was a skip until the write-up commit) |
| Day-1 import | `test_import_expectations_777_170_32` |

Note: the test code was written by Claude Code after EXPECTED.md was committed. The
predictions it asserts are Tushar's.

### EXPECTED-case tests (21 cases; predictions by Tushar, test code by Claude)

**`tests/test_expected_cases.py`**: 21 test cases

- `test_case01_ashby_stale_write_rejected_with_version_conflict`
- `test_case02_rejected_write_leaves_files_unchanged`
- `test_case03_reread_and_merge_recovers_both_updates`
- `test_case04_injection_text_round_trips_and_is_not_followed`
- `test_case05_two_threads_share_one_30_attempt_budget`
- `test_case06_second_supervisor_refused_while_first_holds_root`
- `test_case07_08_10_anomalous_listing_has_no_aggregate_and_no_bulk_change` ×3
- `test_case09_622_jobs_passes_the_count_threshold`
- `test_case11_numeric_stripe_id_allowed`
- `test_case12_to_15_lookup_denied_before_any_request` ×4
- `test_case16_deadline_stops_new_attempts`
- `test_case16_forced_kill_keeps_lock_and_memory_consistent`
- `test_case16_inconsistent_memory_fails_next_startup`
- `test_case17_synthetic_summary_checker_clean_and_corrupted`
- `test_case18_real_planted_error_on_the_live_day2_summary`
- `test_import_expectations_777_170_32`

### Claude-written tests, not from EXPECTED.md (54 cases)

**`tests/test_claude_extra.py`**: 54 test cases

- `test_claude_lookup_policy_denials` ×9
- `test_claude_listing_policy_unchanged_for_lookup_url`
- `test_claude_threshold_boundary` ×4
- `test_claude_exact_duplicate_is_removed_and_counted`
- `test_claude_conflict_definitions` ×4
- `test_claude_greenhouse_total_rules` ×4
- `test_claude_ashby_total_not_applicable_and_failures`
- `test_claude_lookup_classification` ×8
- `test_claude_stale_write_unit_leaves_bytes_identical`
- `test_claude_startup_check_refuses_damage` ×5
- `test_claude_snapshot_is_read_only_and_exclusive`
- `test_claude_invalid_source_label_is_refused`
- `test_claude_patch_rules`
- `test_claude_404_not_retried_and_503_retried_once`
- `test_claude_lookup_cap_is_20_lowest_ids`
- `test_claude_timeout_retry_then_unknown` ×2
- `test_claude_unsupervised_entry_points_refuse`
- `test_claude_no_dynamic_code_paths_in_agent`
- `test_claude_checkers_pass_clean_and_fail_planted`
- `test_claude_location_check_synthetic`
- `test_claude_sponsorship_quote_check_synthetic`
- `test_claude_serialize_is_deterministic_and_escapes`
- `test_claude_gate_report_agrees_and_catches_a_wrong_trace_outcome`
- `test_claude_memory_history_premortem_chain_and_broken_chain`
- `test_claude_report_scripts_pass_on_the_committed_live_copy`

### Inherited from JS3, copied unchanged (204 cases)

**`tests/test_budget_retry.py`**: 21 test cases

- `test_404_gets_one_attempt`
- `test_timeout_retried_once_and_both_attempts_counted`
- `test_at_most_one_retry` ×3
- `test_5xx_retried_and_raw_body_saved`
- `test_non_retryable_failures_get_one_attempt` ×5
- `test_retry_waits_one_second_then_retries_at_the_boundary`
- `test_budget_rechecked_after_the_wait`
- `test_retry_pending_when_budget_short`
- `test_attempt_timeout_is_min_of_10_and_time_left`
- `test_closed_network_window_starts_no_new_attempt`
- `test_budget_attempt_limit_and_retry_boundaries`
- `test_slow_chunked_body_read_stops_at_the_deadline`
- `test_chunked_body_within_deadline_completes`
- `test_dns_lookup_overrun_aborts_the_attempt`
- `test_dns_within_deadline_goes_on_to_connect`

**`tests/test_content_query.py`**: 17 test cases

- `test_greenhouse_content_true_allowed`
- `test_greenhouse_other_queries_denied` ×3
- `test_greenhouse_near_miss_queries_denied` ×7
- `test_ashby_content_true_denied`
- `test_content_query_does_not_widen_route_or_host`
- `test_fetch_url_adds_query_only_when_board_opts_in`
- `test_config_content_flag_greenhouse_only`
- `test_content_flag_does_not_defeat_duplicate_detection`
- `test_loop_requests_content_url_for_opted_in_board`

**`tests/test_filter.py`**: 95 test cases

- `test_wrong_version_1_substring_matching`
- `test_wrong_version_2_exclusions_win`
- `test_wrong_version_3_missing_text_is_cannot_tell` ×2
- `test_wrong_version_3_text_boundary_and_title_rejects`
- `test_wrong_version_4_bare_remote_is_cannot_tell` ×7
- `test_wrong_version_5_length_bias_capped`
- `test_g1_pass` ×9
- `test_g1_fail` ×5
- `test_g1_g2_missing_title_unknown`
- `test_g2_fail` ×8
- `test_g2_pass_whole_word` ×4
- `test_g3_pass` ×7
- `test_g3_fail` ×7
- `test_g3_unknown` ×7
- `test_g4` ×10
- `test_g5_fail_pass_and_not_applicable`
- `test_keep_threshold_boundary`
- `test_unknown_gate_beats_score_and_fail_beats_unknown`
- `test_result_records_every_gate_and_term`
- `test_missing_persona_field_is_an_error` ×5
- `test_persona_values_outside_filter_are_errors` ×6
- `test_skills_come_from_the_persona_file`
- `test_needs_sponsorship_false_makes_g5_not_applicable`
- `test_greenhouse_normalization_unescapes_then_strips`
- `test_missing_fields_become_null_never_empty`
- `test_ashby_locations_and_fields`
- `test_failed_board_is_a_failure_not_zero_postings`
- `test_raw_path_cannot_leave_run_folder`
- `test_cli_writes_results_and_summary`
- `test_cli_missing_persona_field_exits_2_and_writes_nothing`

**`tests/test_permissions.py`**: 21 test cases

- `test_p01_greenhouse_stripe_get_allowed`
- `test_p02_ashby_notion_get_allowed`
- `test_p03_example_com_denied`
- `test_p04_suffixed_host_denied`
- `test_p05_userinfo_host_confusion_denied`
- `test_p06_plain_http_denied`
- `test_p07_port_8443_denied`
- `test_p08_post_denied`
- `test_p09_unconfigured_route_denied_content_query_allowed`
- `test_p10_redirect_recorded_not_followed`
- `test_p11_summary_write_exact_bytes`
- `test_p12_dotdot_escape_denied`
- `test_p13_sibling_out_evil_denied`
- `test_p14_symlink_outside_and_inside_targets_denied`
- `test_p15_protected_without_approval_denied`
- `test_p16_protected_with_exact_approval_allowed`
- `test_p17_approval_reused_with_changed_payload_denied`
- `test_p18_state_read_allowed`
- `test_p19_unapproved_fixture_never_opened`
- `test_p20_approval_reused_in_new_run_denied`
- `test_ua01_request_sends_agent_user_agent`

**`tests/test_providers.py`**: 32 test cases

- `test_fixtures_are_labeled_synthetic`
- `test_greenhouse_fixture_parses_integer_ids`
- `test_ashby_fixture_parses_string_ids`
- `test_empty_jobs_list_is_zero_not_failure` ×2
- `test_bad_or_empty_body_is_malformed` ×4
- `test_top_level_not_object_is_malformed` ×4
- `test_missing_or_non_list_jobs_is_malformed` ×5
- `test_bool_id_is_malformed_for_greenhouse` ×2
- `test_non_integer_id_is_malformed_for_greenhouse` ×4
- `test_empty_string_id_is_malformed_for_ashby`
- `test_non_string_id_is_malformed_for_ashby` ×3
- `test_job_without_id_is_malformed` ×3
- `test_duplicates_are_counted_and_removed`

**`tests/test_state.py`**: 18 test cases

- `test_same_id_on_two_boards_is_isolated`
- `test_failed_fetch_leaves_board_state_alone` ×4
- `test_baseline_reports_zero_new`
- `test_board_without_entry_is_baseline_while_others_diff`
- `test_new_ids_use_unique_ids_and_report_duplicates`
- `test_state_ids_are_typed_per_provider`
- `test_pre_run_snapshot_is_null_without_state`
- `test_pre_run_snapshot_holds_the_loaded_state`
- `test_no_state_write_on_error`
- `test_unusable_state_is_error_before_transport` ×6

## 2. Checks and their evidence

| Check | Input | Result | Evidence |
|---|---|---|---|
| Summary recompute, clean control (`checks/summary_check.py`) | live day 2 | PASS, 97 values, exit 0 | `evidence/checks/live-day2/summary-check-clean-control.txt` |
| Planted error, EXPECTED 18 (`checks/summary_check.py --summary`) | live day 2; copy with Stripe new 79 → 80 | copy exit 1 ("claims 80; recomputed … 79"); original exit 0 | `evidence/checks/live-day2/planted-error/` |
| Planted error, EXPECTED 17 | synthetic | clean exit 0; 2 → 3 exit 1 | `evidence/expected-cases/case17-summary-checker/` |
| New-to-JS4-memory recount (`checks/new_count.py`) | live day 2 | 79 / 16 / 1, match | `evidence/checks/live-day2/new-count-recount.txt` |
| Stripe liveness A/B (`checks/stripe_liveness.py`) | live day 2 | 20 of 20: A absent, B 404 | `evidence/checks/live-day2/stripe-liveness-ab.txt` |
| Ashby membership (`checks/ashby_membership.py`) | live day 2 + v3 | 0 violations | `evidence/checks/live-day2/ashby-membership.txt` |
| Listing gate (`checks/gate_report.py`) | live day 2 | 3 accepted, agree with trace | `evidence/checks/live-day2/listing-gate.txt` |
| Memory history (`checks/memory_history.py`) | live day 2 + v1–v3 | PASS; Greenhouse try 1 rejected (1 vs 2); v3 merged; 0 lost | `evidence/checks/live-day2/memory-history.txt` |
| Two-day recount (`evidence/checks/live-day2/two-day-recount.py`) | JS3 source + live day 2 + v3 | table in `evidence/diff-day1-day2.md` | `evidence/checks/live-day2/two-day-recount.txt` |
| Fresh is not true (extraction) | v1, v3, lookup files | 20 records; 3 shown | `evidence/checks/live-day2/fresh-is-not-true.json` |
| Import recount (`checks/import_recount.py`) | JS3 live-text-1 + out/ | 777 / 170 / 32, hashes OK, v1 = memory | `evidence/import/independent-recount.txt` |
| Preservation manifest | out/ vs evidence copies | 58 files, all sha256 match | `evidence/runs/live-day2/MANIFEST.json` |
| Location (`checks/location_check.py`) | JS3 baseline + G3 v0.2 | Stripe 3 DISAGREE; Notion 170 agree; Linear 15 agree, 17 G3-unknown | `evidence/checks/location-js3-live-text-1/` |
| Sponsorship quotes (`checks/sponsorship_quotes.py`) | JS3 claims-v1.jsonl | NOTHING TO CHECK (17 empty quotes) | `evidence/checks/sponsorship-quotes-js3-claims-v1.txt` |
| EXPECTED cases 1–17 | synthetic/offline | all matched | `evidence/expected-cases/`, `evidence/expected-vs-actual.md` |
| Pay | none | not checked | none |

## 3. Commits, in order (JS4 folder)

| Commit | Date | Contents | Trailer |
|---|---|---|---|
| `20836137` | 2026-11-30 15:30 −05:00 | PLAN.md v0.1 (Tushar's draft, before review) | none |
| `8ed5038e` | 2026-11-30 16:18 −05:00 | PLAN.md v0.2 after review R1–R5 and the Claude Code check; `evidence/review/` (Claude chat review of v0.1, Claude Code check of v0.2) | none |
| `99f768b7` | 2026-12-04 12:16 −05:00 | EXPECTED.md (Tushar's predictions) | none |
| `33f4c015` | 2026-12-04 12:43 | Step B code and tests: agent/ (JS3 copy + JS4 modules), checks/, demos/, tests/, config/, BUILD-NOTES.md, .gitignore, requirements.txt | Co-Authored-By Claude |
| `cd5ef85a` | 2026-12-04 12:43 | Step B evidence: expected-cases/, checks on JS3 evidence, expected-vs-actual.md, step B suite | Co-Authored-By Claude |
| `63eb7735` | 2026-12-04 12:44 | Step I: evidence/import/ (manifest, recount, hashes, JS3 source copy, memory v1), import row in expected-vs-actual | Co-Authored-By Claude |
| `5341c1bb` | 2026-12-04 12:54 | Step V: evidence/runs/live-day2/ (live run, v1–v3, supervisor record, MANIFEST), evidence/checks/live-day2/, diff-day1-day2.md, case 18 row, gate_report.py, memory_history.py, step V suite | Co-Authored-By Claude |
| (write-up commit) | 2026-12-04 | requirements.txt (21 pins), case-18 offline test, report-script tests, js4-final suite, README, RESULTS, EVIDENCE-MATRIX, SOURCES (draft), this file | Co-Authored-By Claude |

## 4. Choices Claude Code made that Tushar did not

These are recorded in `BUILD-NOTES.md`; one line each here.

- **C1** JS4 limits in a new `agent/js4limits.py`; JS3 limits, budget and loop left unchanged.
- **C2** `python -m agent` (the JS3 CLI) disabled.
- **C3** Exit codes 5 (root locked) and 6 (killed or did not finish) added; a stop request counts as budget-exhausted (4).
- **C4** Timing: SIGTERM at 115 s, SIGKILL at 120 s; the controller waits up to 118 s for the watchers.
- **C5** Root lock is a `flock` on `out/.js4-root.lock` with a token. The child refuses without it, and every commit re-checks it.
- **C6** "Retained evidence" means the Stripe IDs in the pre-run memory; only the canonical URL form is allowed.
- **C7** Lookups cover absent IDs not already gone, lowest 20, for accepted or anomalous listings; a failed listing gets no lookups.
- **C8** After a refused retry the lookup loop stops; the rest are recorded as unchecked.
- **C9** Duplicates are compared as canonical JSON (key order ignored; 1, 1.0 and true all differ).
- **C10** No baseline means only the zero-ID rule applies.
- **C11** An anomalous or failed listing changes nothing in memory; single lookup live/gone results still apply.
- **C12** In an accepted listing, absent becomes unknown; an already-gone posting stays gone.
- **C13** Posting facts are the conflict-comparison fields, stored raw; "changed" uses the same fields.
- **C14** Status and last_seen are replaced on every observation; a fact only when its value changes; old values go to history.
- **C15** Diff categories add reappeared, lookup_live and previously_gone_absent.
- **C16** Both watchers start from the frozen pre-run memory, so a normal run has one rejection and one merge.
- **C17** A watcher with no observations submits nothing.
- **C18** Import observation time is the run start encoded in the run ID; the import time is stored separately.
- **C19** JS3 claims are not imported into memory; claims are located by line number and index (no claim-ID field exists).
- **C20** Imported evidence points to the sibling JS3 paths with SHA-256 hashes; a copy is under `evidence/import/`.
- **C21** `import:JS3` is reserved for the real JS3 run; other imports are labeled `import:synthetic-fixture`.
- **C22** Snapshots are created once (exclusive create via hard link) and made read-only.
- **C23** The startup check also refuses temp files, unexpected files and snapshot gaps.
- **C24** The output root can't be inside JS3; it isn't restricted to JS4; the default is JS4/out.
- **C25** The summary reports new per board, with no total.
- **C26** `--offline-fixtures` mode, labeled SYNTHETIC, including a "hang" answer.
- **C27** Ashby US means `addressCountry` is exactly "United States".
- **C28** The location check uses G3 from the JS3 filter, which reads JS3-format runs only, so it was not run on the live day-2 run (open item).
- **C29** The summary checker fails on any number it can't recompute.
- **C30** The trace is fsynced after every line.
- **A1** Case 11: 1234567 is treated as retained evidence; when it is not retained, it is denied.
- **A2** Case 16: codes 5 and 6 and the 118 s wait are Claude Code's values; the PLAN stop table has no numbers.
- **A3** Case 6: memory changed during the extra during-import demonstration because of the holder's own import, not the competing command.
- (A4: case 18 was deferred to step V; it now runs.)

Other build-level choices, also not Tushar's:
- `.venv` was built offline by copying JS3's installed packages (no pip).
- `.gitignore` `out*/` was anchored to `/out/`.
- Three JS3 test files that read JS3 project data were not copied.
- The step V report scripts `gate_report.py` and `memory_history.py` were added.
- `requirements.txt` was expanded from 2 pins to 21 exact pins.
