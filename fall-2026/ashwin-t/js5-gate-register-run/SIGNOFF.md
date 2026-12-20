# Sign-off

My own words, typed in chat on 2026-12-13 shortly before 17:00 ET and pasted verbatim by Claude Code. Headings are
the brief's template.

**Checked:** Approval fingerprints, expiry, board scope, refusal, deferral, controlled failure, recovery and evaluation results. The relevant test modules include `test_gate`, `test_failure`, `test_eval` and `test_claimcheck`.

**How:** Through the supervised run, saved test results, evaluation comparisons, document verification and assisted regression testing.

**Cleared by:** I authorized the two proposals. Claude executed the approval commands at my instruction, and the gate performed the final availability check before release.

**Not checked:**

- A real posting changing between approval and release.
- Independent authentication of the approver.
- Accuracy of unusually high salary ranges.
- Suitability of all Engineer II positions.
- Employer confirmation of sponsorship.

**Not claiming:** The agent guarantees job availability, sponsorship, salary accuracy or complete suitability. C17 and C18 remain unsupported.

**Signed or withheld:** I choose to sign off only on the limited, supervised use of the agent for collecting and shortlisting jobs for manual review.

**Ashwin Thankachan — December 13, 2026**

## Corrections, after the typed approval

My own words, typed in chat on 2026-12-13 shortly before 18:12 ET and pasted verbatim by Claude Code. They are added to the sign-off above, which is kept unchanged; where both speak to the same heading, both stand (the original five "Not checked" items remain).

**Cleared by:** I completed the latest interactive approval in my terminal. The gate checked the approver name, fingerprint, expiry and final posting availability before releasing the shortlist.

**How:** I performed the supervised run and interactive approval. Claude implemented the code and regression tests.

**Not checked:** Whether the terminal user can be independently authenticated. Interactive approval provides execution evidence but does not establish identity.

**Not claiming:** I am not claiming that the agent guarantees job availability, salary accuracy, sponsorship eligibility or complete job suitability.

**Signed:** Ashwin Thankachan — December 13, 2026.

## Second corrections, after the pause switch

My own words, typed in chat on 2026-12-13 shortly before 18:31 ET and pasted verbatim by Claude Code. They are added
to everything above, which stays visible.

**Checked:** I checked fingerprint matching, approval expiry, board scope, sponsorship refusal, location deferral, controlled failure recovery, pause and resume, and protection against overwriting earlier evaluation results.

**How:** I did not write any tests before reading Claude's code. Claude implemented the agent and regression tests. I ran the supervised workflow, triggered the controlled failure, reviewed the evaluation results and completed the interactive approval and release myself.

**Header:** I agree with the updated header. The corrections are additions to my original sign-off, and the original five Not checked items still apply. I want both versions to remain visible.

### The tests behind "Checked"

Listed by Claude Code at my request ("Please give me the exact individual test names for these checks"); every one
runs in `python3 -m unittest`.

| Property | Tests |
|---|---|
| Fingerprint matching | `test_each_A3_field_changes_the_fingerprint`, `test_one_changed_posting_cannot_ride_an_old_yes`, `test_changed_pay_in_one_posting_refuses_the_old_yes`, `test_a_wrong_fingerprint_prefix_is_refused`, `test_a_too_short_prefix_says_so` |
| Approval expiry | `test_expiry_is_30_minutes_from_show`, `test_F5_showing_again_does_not_extend_the_window`, `test_release_after_expiry_is_refused` |
| Board scope | `test_F6_a_board_outside_the_approved_scope_is_escalated`, `test_changed_report_is_not_yet_and_other_date_is_escalated` |
| Sponsorship refusal | `test_F3_a_restricted_posting_is_refused_at_the_gate`, `test_F3_sponsorship_restriction_refuses_unknown_escalates` |
| Location deferral | `test_us_and_outside_us_fields_conflict`, `test_agreeing_fields_are_no_conflict` |
| Controlled failure | `test_simulated_404_blocks_release_and_leaves_the_real_project_alone`, `test_a_refusal_for_another_reason_is_not_counted_as_caught`, `test_release_refuses_a_closed_posting` (the recovery itself was the live run, not a test) |
| Pause and resume | `test_a_paused_run_makes_no_request_and_no_folder`, `test_approve_and_release_refuse_while_paused_and_the_approval_survives`, `test_resume_needs_a_terminal_ashwin_and_RESUME` |
| No overwriting of evaluation results | `test_refuses_when_result_exists` (v1), `test_v2_and_v3_refuse_when_their_result_exists`, `test_writes_once_and_refuses_to_overwrite` (skip split) |

## Third addition, after the budget change and the date-boundary failure

My own words, typed in chat on 2026-12-13 (before this commit) and pasted verbatim by Claude Code. The sign-off and
both earlier additions above are kept unchanged.

**Third addition to SIGNOFF.md — December 13, 2026**

**Checked:** I reviewed the updated request budget of 15 attempts, the liveness budget of five and the unchanged 120-second limit. I personally ran the date-boundary test and confirmed that the gate refused approval outside the configured scope, even after entering the correct name, fingerprint and confirmation. I also ran all 92 tests at commit `808a9305`, which passed with exit code 0.

**Not checked:** I have not verified date-scope handling across different timezones or tested the increased liveness budget on a live run with five shortlisted postings. My earlier limitations regarding salary verification, sponsorship, experience-level filtering and approver authentication still apply.

**Decision:** My Narrow decision remains unchanged. I sign off on the demonstrated supervised workflow for collecting and shortlisting jobs for manual review, not autonomous decisions.

**Signed:** Ashwin Thankachan — December 13, 2026.

Records (pointers added by Claude Code): [config/budgets.json](config/budgets.json) and the decision in
[packet/gates.md](packet/gates.md); the date-boundary failure in [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md); the
test run [evidence/tests-run-by-ashwin-2026-12-13-final-5/output.txt](evidence/tests-run-by-ashwin-2026-12-13-final-5/output.txt).
