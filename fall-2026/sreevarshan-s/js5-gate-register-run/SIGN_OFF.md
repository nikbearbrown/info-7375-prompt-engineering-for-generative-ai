# SIGN_OFF.md

*The structure, the check list and the evidence were prepared by Claude (Claude Code). The decision in the last section, and the statements marked as the author's, are **the author's, confirmed on 2026-12-13**. Claude did not sign anything. Claude Code wrote the tests; the author did not.*

## Checked

| Check | Named tests or commands | Run by |
|---|---|---|
| The full suite (446 tests) | `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider` | **the author**, 2026-12-08, Terminal on their Mac: 446 passed in 13.87 s. Also run by Claude Code in the repository and from the clean ZIP extraction |
| Fingerprint | `tests/test_canonical.py::test_golden_vector_digest`, `tests/test_canonical.py::test_independent_checker_agrees_on_golden_vector`, `tests/test_canonical.py::test_changed_posting_id_with_identical_title_changes_fingerprint`; `python3 -m js5.check_fingerprint` on the controlled-failure files | the tests: in the author's suite run and in Claude Code's runs; the checker command: Claude Code |
| Negative evaluation and independent recount | `tests/test_evaluate.py::test_evaluation_set_counts_and_skip_rate`, `tests/test_evaluate.py::test_independent_check_agrees`; `python3 -m js5.evaluate`, `python3 -m js5.check_skip_report` | the tests: the author's suite and Claude Code; the commands: Claude Code |
| Controlled-failure demonstration | `tests/test_controlled_failure.py::test_controlled_failure_replay`; `python3 -m js5.controlled_failure` | the test: the author's suite and Claude Code; the command: Claude Code |
| Evidence-graph validation | `tests/test_evidence_graph.py::test_intentional_unsupported_example_is_removed_from_final_report`; `python3 -m js5.evidence_graph --check` | the test: the author's suite and Claude Code; the command: Claude Code |
| Packet link validation | `tests/test_check_links.py::test_repository_links_all_resolve`, `tests/test_check_links.py::test_all_ten_packet_documents_exist_and_cross_reference`; `python3 -m js5.check_links` | the tests: the author's suite and Claude Code; the command: Claude Code |
| ZIP reproducibility | `tests/test_make_zip.py::test_example_addresses_are_allowed_and_zip_is_deterministic`, `tests/test_make_zip.py::test_candidates_exclude_private_and_generated_files`; building twice and comparing SHA-256; the full suite from an empty folder | Claude Code |

More named properties, all in the 446-test suite:

- **Fingerprint:**
  - `tests/test_canonical.py::test_golden_vector_digest`
  - `tests/test_canonical.py::test_independent_checker_agrees_on_golden_vector`
  - `tests/test_canonical.py::test_changed_posting_id_with_identical_title_changes_fingerprint`
  - `tests/test_review_fixes.py::test_both_implementations_refuse_edge_inputs`
- **Approval rules:**
  - `tests/test_approval.py::test_fake_approval_fixture_rejected_in_production`
  - `tests/test_approval.py::test_rule13_evidence_expires_before_proposal_check`
  - `tests/test_approval.py::test_rule14_replay_of_executed_approval`
  - `tests/test_approval.py::test_rule15_action_surface`
- **Supervised run:**
  - `tests/test_supervised_run.py::test_missing_approval_is_defer_and_writes_nothing_but_audit`
  - `tests/test_review_fixes.py::test_crash_after_shortlist_write_does_not_allow_replay`
  - `tests/test_review_fixes.py::test_pause_in_repository_root_applies_whatever_root`
- **Approval CLI:** `tests/test_approve_cli.py::test_cli_refuses_when_not_a_terminal`
- **R1 fail closed:** `tests/test_narrow_r1_r9_r10.py::test_fabricated_production_record_fails_only_rule_16`, `tests/test_narrow_r1_r9_r10.py::test_fabricated_record_cannot_write_the_shortlist`, `tests/test_narrow_r1_r9_r10.py::test_even_a_cli_recorded_production_record_does_not_authorize`, `tests/test_offline_run_and_demo.py::test_fabricated_production_record_demo_is_refused_and_keeps_no_record`
- **R9 and R10:** `tests/test_r9_work_authorization.py::test_generic_work_authorization_is_ambiguous_not_a_conflict`, `tests/test_r9_work_authorization.py::test_explicitly_incompatible_requirements_are_still_rejected`, `tests/test_narrow_r1_r9_r10.py::test_clearance_classification`, `tests/test_narrow_r1_r9_r10.py::test_sponsorship_classification`, `tests/test_narrow_r1_r9_r10.py::test_greenhouse_without_text_is_never_treated_as_eligible`, `tests/test_narrow_r1_r9_r10.py::test_real_greenhouse_records_have_no_text_and_say_so`
- **Gate on real data:** `tests/test_offline_run_and_demo.py::test_offline_run_on_stale_bundle_defers_and_proposes_nothing`
- **Evaluation and independent recount:** `tests/test_evaluate.py::test_evaluation_set_counts_and_skip_rate`, `tests/test_evaluate.py::test_independent_check_agrees`
- **Controlled failure:** `tests/test_controlled_failure.py::test_controlled_failure_replay`
- **Governance:** `tests/test_register.py::test_network_and_messaging_imports`, `tests/test_register.py::test_no_private_data_in_tracked_files`, `tests/test_register.py::test_no_real_approval_record_exists_yet`
- **Evidence and links:** `tests/test_evidence_graph.py::test_intentional_unsupported_example_is_removed_from_final_report`, `tests/test_check_links.py::test_repository_links_all_resolve`

The results and their commits are in [TEST_RESULTS.md](TEST_RESULTS.md).

## How

| Kind | What it was | Who |
|---|---|---|
| The author's test execution | One run of the complete suite on 2026-12-08. **This is the author's only recorded execution.** | the author |
| Automated tests | 446 tests in `tests/` | **written by Claude Code**, not by the author |
| Automated checking | The suite, input verification, evaluation, controlled-failure replay, evidence graph, links, privacy scan, ZIP build and clean-extraction run | Claude Code |
| Independent recomputation | `js5/check_fingerprint.py` and `js5/check_skip_report.py` import nothing from `js5` and recompute the fingerprint and the counts from the saved files. They are independent *implementations*, written by Claude, not independent people | Claude Code |
| Seeded and synthetic demonstrations | `output/demo/` and `output/controlled_failure/`: SEEDED clocks and TEST records (`TEST-FIXTURE-NOT-A-HUMAN`). **These are not real human authorizations** | Claude Code |
| AI-assisted review | Findings R1–R16 by Claude and Claude subagents. Not independent | Claude |
| The author's review of the findings | On 2026-12-13 the author classified R1–R16 (13 GENUINE, 3 PARTIALLY GENUINE, 0 FALSE POSITIVE). It was based on the summaries and supporting reports, **not** on inspecting every code change or reproducing every defect ([AUTHOR_REVIEW_DECISIONS.md](AUTHOR_REVIEW_DECISIONS.md)) | the author |
| Planning and drafting help | ChatGPT, for planning, rubric analysis, review assistance and drafting (the author's statement; [SOURCES.md](SOURCES.md)) | AI-assisted |

No check made a network request to a job board. The author has not recorded any other manual test, code review or replay of the controlled failure. The author's review of the recovery (2026-12-13) was based on its summary.

## Cleared by

| Gate | Decision by the author | Status |
|---|---|---|
| G1 specification | v0.2 approved **for implementation only** (2026-12-07). For v0.3–v0.7 the author supplied the policy decisions they record (D1–D5) but has **not** given a broader formal review of those versions | v0.3–v0.7 not formally reviewed |
| Decision | **NARROW** (D4, 2026-12-08), kept in D5: offline analysis, recommendations and clearly labelled synthetic demonstrations only | in force |
| G3 production approval | Production approval records are refused (rule 16, D5.1). The author has approved no real job posting and authenticated no production approval | blocked |
| Work authorization | Generic work-authorization wording stays unverified and goes to human review (D5.2) | in force |
| G2 live requests | No further Greenhouse requests authorized (D5.3); the liveness refresh has never run | not authorized |
| Findings R1–R16 | classified 2026-12-13 (above) | done |
| Controlled-failure recovery | the author reviewed the recovery summary on 2026-12-13 and judged the TEST-only recovery technically appropriate. They did not replay it, recompute the fingerprints or inspect every record ([CONTROLLED_FAILURE_REVIEW.md](CONTROLLED_FAILURE_REVIEW.md)) | reviewed (summary-based) |
| G4 final academic sign-off | **WITHHELD**, 2026-12-13 (below) | done |
| G5 publishing (course GitHub, Canvas) | not yet authorized | pending |

## Not checked

1. **Open postings.** That any posting is open now, or suits the candidate: no live request was made, and no person compared gate records with job pages.
2. **The live refresh.** It has never run against the real hosts, so its behaviour against real responses is unknown.
3. **The production approval path.** It has never been exercised by a human at a real terminal.
4. **Human authorship of records.** It cannot be established. Rule 16 makes production fail closed, which is a refusal, not authentication. A real human approval path does not exist.
5. **The chapter text.** The register and the packet were not compared with Chapter 14/15.
6. **The expected outcomes.** They were not checked by anyone other than Claude, who wrote them.
7. **Real Greenhouse requirements.** The sponsorship and clearance requirements of the 33 Greenhouse postings are unknown, because their descriptions were never fetched (D5.3).
8. **Real candidate eligibility.** No check establishes that any candidate, fictional or real, is eligible for any role. Generic work-authorization wording is only flagged.
9. **Correctness beyond the tested cases.** The text patterns and the edge-case lists are not exhaustive.
10. **Real production approval success.** No production approval has ever succeeded. Rule 16 refuses them all, so the end-to-end real path is unobserved.
11. **A detailed independent review of all the code.** Claude wrote the code and reviewed it with a Claude subagent. The author classified the findings from their summaries and did not review the code line by line.

## Not claiming

- **Authentication.** Rule 16 authenticates no one; it only refuses.
- **A real approval or action.** No production approval exists. No job was applied for, and no email or message was sent.
- **Eligibility.** Nothing here shows that any candidate is eligible for, or would be sponsored by, any employer.
- **Live availability.** It is not established that any posting is open now. The evidence is from 2026-11-30.
- **Correctness.** Passing tests is not proof of correctness, and the tests are Claude's.
- **Independent or full human review.** The author's review of the findings was based on summaries. The author ran the suite once and did not review all the code.
- **A production-use approval.** The sign-off below withholds it.

## Signed or withheld: WITHHELD — Sreevarshan Sathiyamurthy — December 13, 2026

This is the author's confirmed final academic sign-off decision (stated by the author on 2026-12-13).

- **Production authorization is withheld.**
- **Permitted scope (NARROW):** offline analysis, recommendations and clearly labelled synthetic demonstrations only.
- **Not permitted:** production approvals, applying for jobs, emailing, messaging, logging into sites, or any autonomous consequential action.

This is a typed record of the author's decision, not a handwritten signature.
