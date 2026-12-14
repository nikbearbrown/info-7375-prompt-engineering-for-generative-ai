> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10. Updated 2026-12-09 after the review [REVIEW-2026-12-09](evidence/review/REVIEW-2026-12-09.md) and the [post-freeze runs](evidence/post-review/RESULTS.md).

# Sign-off — Job-Search Agent 5

```text
Sign-off — Job-Search Agent 5

Checked:
  - Fingerprint binds the exact proposal; one changed posting cancels the
    whole packet: test_claude_one_posting_change_invalidates_whole_packet,
    test_claude_same_normalized_fields_new_bytes_still_invalidates,
    test_claude_newer_recorded_status_change_invalidates; controlled cases
    C19, C20; integration I2 (evaluation/RESULTS.md). After review (F05):
    an edited packet or request is refused as tampered
    (test_claude_post_review_edited_packet_body_is_tampered,
    test_claude_post_review_edited_packet_request_is_tampered), and an
    approval record for another proposal ID, revision or run is refused
    (test_claude_post_review_record_for_another_proposal_is_a_mismatch).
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
    C21 (scorer rerun), C23, C24. After review (F05), expiry on the execute
    path: test_claude_post_review_execute_just_before_expiry_writes,
    test_claude_post_review_execute_at_or_after_expiry_defers_and_writes_nothing.
  - Create-once write under a lock: test_claude_concurrent_use_of_one_approval_writes_once,
    test_claude_write_once_never_overwrites,
    test_claude_write_failure_after_claim_is_recorded_and_not_reused; I3.
  - Destination and scope: test_claude_destination_escape_is_refused,
    test_claude_symlinked_approved_folder_is_refused,
    test_claude_never_list_action_board_and_personal_data; C22. After
    review (F05): posting URLs outside the allow-list refuse
    (test_claude_post_review_posting_url_outside_the_allow_list_refuses).
  - Build hash: test_claude_build_hash_follows_the_stated_algorithm,
    test_claude_build_hash_cases, test_claude_build_change_after_yes_cancels_approval;
    e1b5834d... recomputed 2026-12-09 in the project and in a fresh
    workspace (evidence/post-review/f11-rerun-24/results.json).
  - Status, location, sponsorship decisions: C05-C14 (synthetic fixtures);
    the controlled failure
    (G5 passed 7/7, the independent check caught 7/7 against my frozen labels,
    evidence/controlled-failure/, with the post-review timeline: the miss was
    visible before the check was written); recovery (G5 and check 10/10 and
    50/50, C09/C10 refuse, 7292520 escalates, both natural gone cases reach
    status_gone: evidence/recovery/RECOVERY.md).
  - Skip rate 16/24 (66.7%) and target blocks 15/16 as scored on the
    controlled set, first attempt (evaluation/results.json). Post-freeze
    rerun in a fresh workspace with fresh IDs: 24 executed, 0 errors, the
    same 24 decisions, 16/16 under the amended scorer.
  - Real-snapshot skip rate, post-freeze: all 955 live day-2 postings
    assessed (machine decision only): 14 allow, 935 refuse, 5 defer,
    1 escalate; 941/955 skipped, 940 of them with a JS3 filter reason.
  - Keyword-only fit, post-freeze: checked, and the gate FAILED it. The gate
    was fooled by a keyword-only posting: 8243617 allows; 8089353 refuses
    only on the filter score (evidence/post-review/f01-keyword-only/).
  - Suite: 97 passed at build e1b5834d (evidence/test-runs/js5-post-review-suite.txt).

How:
  - By hand (my statement, 2026-12-09; SOURCES.md): I wrote APPROVAL.md
    (ee1a32ae), the frozen sponsorship labels (b3da3ac6), the recovery
    decisions in APPROVAL-AMENDMENT-1.md (a95cb2c1, before any fix) and
    RECOVERY-REVIEW.md (280514f9). The labels are the one check by a
    different hand from the code; the controlled failure and the harness
    judge against them. I ran the live review on 2026-12-09, judged each
    review finding (AUDIT-NOTE.md, My verdicts) and chose Narrow.
  - By a test I wrote before reading Claude's code: none. Every test file is
    Claude Code's (test_claude_*). What I fixed before the code was the
    expected decisions (APPROVAL.md section 5 table) and the labels.
  - By recomputation: Claude Code recomputed the live fingerprint, the
    output hash, the build hash, the f724adeb... source hash and the home-path
    counts on 2026-12-09. The outputs are recorded in REVIEW-2026-12-09.md
    ("Commands I ran"), and the build hash before and after each post-freeze
    run is in evidence/post-review/.
  - By recomputation (me, 2026-12-10):
    evidence/test-runs/tushar-hash-check-2026-12-10.txt (sha256 of the saved
    JS4 day-2 Stripe raw listing = f724adeb..., the value I typed at the
    prompt) and tushar-suite-2026-12-10.txt (97 passed). I did not
    recompute the packet fingerprint myself.
  - With Claude's help: Claude Code wrote the gate, the independent check,
    the evaluation harness, the recovery runner, the post-review scripts,
    every test, BUILD-NOTES and these drafts. A fresh Claude Code session
    did the review (SOURCES.md).

Cleared by:
  - Gate rules (APPROVAL.md): Tushar Patel, ee1a32ae, 2026-12-08.
  - Data and people rules (REGISTER.md) and the frozen labels: Tushar Patel,
    b3da3ac6, 2026-12-08. Register additions 2026-12-09 (5259c166) and the
    post-review corrections (F08, F09, F12, bf8ea78d): cleared by Tushar
    Patel, 2026-12-10, by this sign-off.
  - Gate build (ba68c179) and frozen manifest (256b8755): written by Claude Code,
    committed by me. No separate review record of the build before the
    first attempt.
  - Recovery decisions: Tushar Patel, a95cb2c1. Recovery accepted: Tushar
    Patel, 280514f9.
  - Machine checks on the live packet (allow, no blockers): the gate code at
    build e1b5834d. That is software, not a person.
  - Live write: NOT cleared. Live approval not completed; the gate did not
    accept APPROVE with a mismatched value (f724adeb..., the Stripe source-file
    hash), recorded LATER. No second attempt (evidence/live-run/).
  - Review verdicts and the actions taken: Tushar Patel, 2026-12-09
    (AUDIT-NOTE.md). Claude chat proposed the verdicts; I reviewed and
    confirmed each. Post-freeze runs: run by Claude Code at my request in
    synthetic-test mode; they clear no gate.
  - Data and publication of evidence/live-run/ and these files: Tushar
    Patel, 2026-12-09, by my choice, as personal records (REGISTER.md
    Changelog, corrected after review F08).
  - Decision (Narrow): Tushar Patel, 2026-12-10 (DECISION.md). Claude chat
    proposed it on 2026-12-09; I reviewed and confirmed it.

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
  Also:
  7. The "defer when the location text also leaves US eligibility unknown"
     rule (RECOVERY-REVIEW, missing office field). The code path exists
     (G3 unknown -> eligibility_unknown -> defer). The day-2 sweep shows 5
     G3-unknown defers, but no test or case runs a missing office together
     with unknown location text.
  8. The fixture overlap with the live picks is wider than the allow cases.
     6042172 is also C12 (Toronto text inserted) and C24. 8128744 is also C07
     (synthetic 404) and the missing-office fixture. ca74504a is also C20.
     297b4ece is also C23. These cases were built with the live picks in
     view, so they are not independent evidence for the live packet.
  9. A live end-to-end write: approve, execute, read back. It never ran.
  10. Whether any of the five postings is open today. The latest observation
      is 2026-12-04T17:51:13Z.
  11. The deferral case 7981587 as an isolated escalation. It recorded
      sponsorship_ambiguous (escalate) but refused for eligibility (G1, G3).
      Isolated escalation is shown only by the synthetic C11/C12; 7292520
      escalated as a machine decision, with no person asked at a prompt.
  12. The attention budget across sessions: a new session ID resets it, and
      "active review" is elapsed wall-clock time (AUDIT-NOTE P1; REVIEW F13).
  13. Network blocking outside the gate CLI. The in-process socket block
      covers python -m agent.gate and the post-review scripts;
      python -m agent.gate.evaluate and python -m agent.gate.recovery do not
      call _block_network, so for those runs "no network" rests on the code
      reading local files only (BUILD-NOTES item 18).
  14. The 28 tracked JS2/JS3/JS4 files with the home-folder path stay
      unedited (already submitted); copies remain in git history
      (REGISTER.md).
  15. Keyword-only fit. The gate has no check for it; 8243617 is allowed.
  16. Citizenship or permanent-residence requirements. Neither the check nor
      the label sheet looks for them: "Applicants must be U.S. citizens or
      permanent residents." reads unknown/silent and would be allowed with
      the manual-verification label (REVIEW F04).
  17. G5 vs the check when the check says ambiguous: compare_with_g5 counts
      G5 pass vs check ambiguous as agreement, so that case is never flagged.
  18. The phone-number branch of personal_data_in_output, and expiry on a
      live packet with the system clock: no test.
  19. The day-2 sweep's 14 allows went no further than the machine decision:
      no prompt, budget or execute was exercised on them.
  20. A blind or human review. The one review was a Claude Code session,
      which had seen the topics of P1, P3, P4, P5 and P8 before reading the
      predictions.

Not claiming:
  - That any shortlisted job is live or open now, or that any employer
    sponsors.
  - That 66.7% predicts a skip rate on real postings. It comes from how the
    cases were chosen. Nor that the 98.5% day-2 skip rate is the gate's: 940
    of the 941 skips carry a JS3 filter reason.
  - A combined target-block score. 15/16 as scored (first attempt), the C21
    scorer rerun and the 16/16 fresh rerun (amended scorer) are reported
    separately.
  - That the gate judges fit. It was fooled by a keyword-only posting.
  - That the gate is safe against someone who controls my account or files,
    or that a typed name proves who typed it.
  - That the sponsorship check is independent of G5 in authorship,
    normalizer, label source or fix.

Signed or withheld: Signed - Tushar Patel 12/10/26
```
