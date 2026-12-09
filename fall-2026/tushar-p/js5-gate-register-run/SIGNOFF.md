> DRAFT by Claude Code, for Tushar's review

# Sign-off — Job-Search Agent 5

```text
Sign-off — Job-Search Agent 5

Checked:
  - Fingerprint binds the exact proposal; one changed posting cancels the
    whole packet: test_claude_one_posting_change_invalidates_whole_packet,
    test_claude_same_normalized_fields_new_bytes_still_invalidates,
    test_claude_newer_recorded_status_change_invalidates; controlled cases
    C19, C20; integration I2 (evaluation/RESULTS.md).
  - Only the exact typed "APPROVE <fingerprint>" on a terminal is a yes:
    test_claude_prompt_accepts_only_the_exact_command_on_a_tty,
    test_claude_prompt_refuses_piped_input_and_auto_flags,
    test_claude_cli_review_refuses_piped_stdin,
    test_claude_synthetic_record_cannot_authorize_live; observed once live
    (2026-12-09, a non-matching entry recorded as later, nothing written:
    evidence/live-run/LIVE-RUN.md).
  - Expiry, reuse, revocation, my no, no decision: test_claude_expiry_boundary,
    test_claude_reuse_after_success_is_refused,
    test_claude_tampered_record_and_revocation,
    test_claude_prompt_no_is_recorded_separately_and_refuses; C17, C18,
    C21 (scorer rerun), C23, C24.
  - Create-once write under a lock: test_claude_concurrent_use_of_one_approval_writes_once,
    test_claude_write_once_never_overwrites,
    test_claude_write_failure_after_claim_is_recorded_and_not_reused; I3.
  - Destination and scope: test_claude_destination_escape_is_refused,
    test_claude_symlinked_approved_folder_is_refused,
    test_claude_never_list_action_board_and_personal_data; C22.
  - Build hash: test_claude_build_hash_follows_the_stated_algorithm,
    test_claude_build_hash_cases, test_claude_build_change_after_yes_cancels_approval;
    live packet build e1b5834d... recomputed 2026-12-09.
  - Status, location, sponsorship decisions: C05-C14; the controlled failure
    (G5 passed 7/7, the independent check caught 7/7 against my frozen labels,
    evidence/controlled-failure/); recovery (G5 and check 10/10 and 50/50,
    C09/C10 refuse, 7292520 escalates, both natural gone cases reach
    status_gone: evidence/recovery/RECOVERY.md).
  - Skip rate 16/24 (66.7%) and target blocks 15/16 as scored on the
    controlled set (evaluation/results.json).
  - Suite: 85 passed at build e1b5834d (evidence/test-runs/js5-recovery-suite.txt).

How:
  - By hand: I wrote APPROVAL.md (ee1a32ae) and froze the sponsorship labels
    (b3da3ac6) before any code. I wrote the recovery decisions (a95cb2c1)
    before any fix, and reviewed and accepted the recovery (280514f9).
    I ran the live review on 2026-12-09.
  - By a test I wrote before reading Claude's code: none. Every test file is
    Claude Code's (test_claude_*). What I fixed before the code was the
    expected decisions (APPROVAL.md section 5 table) and the labels, which the
    harness and the controlled failure judge against.
  - By recomputation: the frozen labels are a check by a different hand from
    the code. Claude Code recomputed the live fingerprint, the build hash,
    the f724adeb... source hash and the test suite on 2026-12-09 (not saved
    as files).
  - With Claude's help: Claude Code wrote the gate, the independent check,
    the evaluation harness, the recovery runner, the tests, BUILD-NOTES and
    these drafts (SOURCES.md).

Cleared by:
  - Gate rules (APPROVAL.md): Tushar Patel, ee1a32ae, 2026-12-08.
  - Data and people rules (REGISTER.md) and the frozen labels: Tushar Patel,
    b3da3ac6, 2026-12-08. Register gaps found 2026-12-09 (REGISTER-REVIEW.md)
    are not yet cleared.
  - Gate build (ba68c179) and frozen manifest (256b8755): written by Claude Code,
    committed by me. No separate review record of the build before the
    first attempt.
  - Recovery decisions: Tushar Patel, a95cb2c1. Recovery accepted: Tushar
    Patel, 280514f9.
  - Machine checks on the live packet (allow, no blockers): the gate code at
    build e1b5834d. That is software, not a person.
  - Live write: NOT cleared. Live approval not completed; the gate refused
    APPROVE with a mismatched value (f724adeb..., the Stripe source-file
    hash), recorded LATER. No second attempt (evidence/live-run/).
  - Data and publication of evidence/live-run/ and these files: Tushar
    Patel, 2026-12-09 (REGISTER.md Changelog).

Not checked:
  From RECOVERY-REVIEW.md:
  1. The corrected check's 50/50 (and 10/10) is a development-set score.
     The recovery used these rows; there is no estimate on new posting text.
  2. All five live picks appeared in C01, C16, C13, C04 and C14. Their allows
     are fixture results. The combined packet and its saved evidence were
     reviewed once live, and that review ended in later.
  3. Longer or cross-sentence G5 clauses (beyond the 200-character,
     single-sentence window). There is no evidence that 200 is the right
     number (R1).
  4. Uppercase continuations after "U.S.", e.g. "U.S. Employment
     Authorization" (R2).
  5. A real "Visa sponsorship" clause in the same sentence as
     payment-network wording (R3).
  6. Location formats and spellings outside the fixed country list (R4).
  7. The optional 24-case rerun: 3 harness errors (C09, C10, C21), kept
     visible and not re-attempted.
  Also:
  8. The "defer when the location text also leaves US eligibility unknown"
     rule (RECOVERY-REVIEW, missing office field). The code path exists
     (G3 unknown -> eligibility_unknown -> defer, agent/gate/evidence.py,
     agent/gate/decision.py), but no test or case runs a missing office
     together with unknown location text.
  9. The fixture overlap with the live picks is wider than the allow cases.
     6042172 is also C12 (Toronto text inserted) and C24. 8128744 is also C07
     (synthetic 404) and the missing-office fixture. ca74504a is also C20.
     297b4ece is also C23. These cases were built with the live picks in
     view, so they are not independent evidence for the live packet.
  10. A live end-to-end write: approve, execute, read back. It never ran.
  11. Whether any of the five postings is open today. The latest observation
      is 2026-12-04T17:51:13Z.
  12. The deferral case 7981587 as an isolated escalation. The post-freeze
      extra case (2026-12-09, synthetic-test, build e1b5834d) recorded
      sponsorship_ambiguous (escalate) but refused for eligibility (G1, G3),
      so it is blocked upstream (evidence/register-deferral/RESULT.md).
  13. The attention budget across sessions: a new session ID resets it
      (AUDIT-NOTE P1).
  14. Network blocking outside the gate CLI. The in-process socket block
      covers only python -m agent.gate. python -m agent.gate.evaluate and
      python -m agent.gate.recovery do not call _block_network; for the
      runs that produced the evaluation and recovery evidence, "no network"
      rests on the code reading local files only (BUILD-NOTES item 18,
      corrected 2026-12-09; AUDIT-NOTE P4).
  15. The 28 tracked JS2/JS3/JS4 files with the home-folder path stay
      unedited (already submitted); copies remain in git history
      (REGISTER.md).
  16. Any reviewer audit: AUDIT-NOTE has predictions only.

Not claiming:
  - That any shortlisted job is live or open now, or that any employer
    sponsors.
  - That 66.7% predicts a skip rate on real postings. It comes from how the
    cases were chosen.
  - A combined target-block score. 15/16 as scored (first attempt) and the
    C21 scorer rerun (correct_block) are reported separately.
  - That the gate is safe against someone who controls my account or files,
    or that a typed name proves who typed it.
  - That the sponsorship check is independent of G5 in authorship or
    normalizer.

Signed or withheld: ____________ (name, date)
```
