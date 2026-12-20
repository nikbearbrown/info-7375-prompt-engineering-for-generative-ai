# Sign-off: Job-Search Agent 5

```text
Sign-off - Job-Search Agent 5

Checked:      1. A yes counts only for the exact postings I saw: test_my_test_1 (a changed salary or
                 location invalidates my decision), test_my_test_5 (a changed proposal expiry does not
                 extend it), test_batch_two_cannot_ride_on_batch_ones_yes,
                 test_wrong_version_hashing_only_the_six_fields, test_the_proposal_file_reproduces_its_name.
                 Live: a PLANTED changed copy of batch 1 was refused as STALE, naming the changed field (C09).
                 By hand: MANUAL-01, both approved L1 proposals hash to the fingerprints I approved.
              2. Only a decision under a listed approver name, entered through the terminal review path,
                 counts: test_my_test_3,
                 test_wrong_version_approver_kind_not_checked,
                 test_nothing_is_recorded_without_the_right_name_prefix_or_yes, test_no_terminal_records_nothing,
                 test_open_tty_reads_and_writes_a_real_terminal. Live: all 6 decisions were recorded through the /dev/tty review path
                 under pavithra-p (C07, narrowed).
              3. A yes works once, before its expiry, for the fingerprinted proposal, unless paused or revoked:
                 test_used_survives_a_restart, test_wrong_version_check_then_use_race,
                 test_expiry_is_exact_to_the_second, test_wrong_version_expiry_from_the_proposal_time,
                 test_wrong_version_truthy_approved, test_scope_revocation_canonical_form_and_pause,
                 test_pause_stops_run_before_the_agent_starts. Live: releasing batch 1 again was refused
                 (C10); drill stage 1 was EXPIRED before review (C11); after I revoked the drill approval,
                 releasing that batch was refused before any live check (C22).
                 Added after the audit (PLAN.md A6): test_a_changed_setup_since_my_yes_is_refused (scope
                 rechecked at release; first used live by L2's release, which found no change, C26) and
                 test_revoke_pause_and_unpause_need_my_name_at_a_terminal (tested only).
                 Added after L2 (PLAN.md A8, tested only, C28): test_a8_a_missing_scope_hash_is_refused,
                 test_a8_pause_or_revoke_during_the_live_check_writes_nothing,
                 test_a8_expiry_during_the_live_check_writes_nothing,
                 test_a8_a_proposal_changed_during_the_live_check_writes_nothing.
              4. Nothing is written unless the independent check finds every approved posting open:
                 test_my_test_4, test_open_closed_changed_uncertain, test_planted_200_with_another_id_is_not_open,
                 test_ashby_is_list_only, test_it_imports_nothing_from_the_agent, and after L2
                 test_a8_a_country_change_with_the_same_cities_is_changed (tested only). Live: both L1 postings open
                 and released (C08); the drill release BLOCKED with nothing written (C12); the recovery
                 released only the open posting after my fresh review (C13); on L2 the one approved posting was
                 open and released, and the batch with nothing approved was refused (C26).
              5. Stop and ask a person: test_my_test_2 (a deferred posting stays blocked),
                 test_refuse_then_escalate_then_defer, the evaluation set (16 of 20, C03), and on L1 one
                 posting held back for the candidate (C05).
              6. Every claim in CLAIMS.md: independent/check_claims.py, 28 of 28 (21 recompute, C15 removed,
                 C17 to C21 and C23 marked unsupported where stated).
              7. By hand: MANUAL-02, the two released postings opened in my browser with the same title and
                 location as released (evidence/js5/manual-checks.md).
              8. By hand: MANUAL-05, I read the four lines that build a recovery (without() in
                 agent5/proposal.py) and wrote what they do.

How:          By hand: MANUAL-01, MANUAL-02 and MANUAL-05 (evidence/js5/manual-checks.md); my six reviews, typed at my
                 own terminal, including the drill approval I gave on purpose.
              By a test I wrote before reading Claude's code: my five tests, written as five lines in
                 PREDICTIONS.md section 4 and committed alone (9b1993f6), 11 minutes before the first JS5 code
                 ran; git cannot show which was drafted first. Claude Code turned each
                 line into the unittest code test_my_test_1 to 5; I did not write that code.
              By recomputation: independent/check_claims.py recomputes every claim from the records without
                 importing the agent; C6 recomputes each run's summary counts.
              With Claude's help: Claude Code wrote all code and tests, ran every run, release and check
                 except my reviews, and drafted every document from my decisions and the records. A fresh
                 Claude agent graded the folder and another audited it (packet/audit-note.md). During my L2
                 reviews Claude Code quoted each posting's requirements and drafted both notes as samples.

Cleared by:   Plan v1.1: me, after the two reviews (review/RESPONSES.md).
              Expected results of the evaluation set: drafted by Claude Code, confirmed by me in two replies
                 before it ran (33030649; evalset/check-sheet.md).
              L1 batches 1 and 2: me (d-bd94ed3e8b5d-20261213T192903Z, d-2b0e20741448-20261213T193012Z),
                 then the predicate and independent/recheck_live.py at release.
              Drill batch: me, approved on purpose (d-f01fb6f1bb24-20261213T193310Z); stopped by the
                 independent check.
              Recovery: me (d-d74687ffc99d-20261213T193613Z), then the independent check again.
              L2 batches 1 and 2: me (d-9f30b814c20f-20261213T223231Z, d-e13bd4fbe3bf-20261213T223544Z), then
                 the predicate, the scope recheck and the independent check at release.
              Revoking the unused drill approval, after the audit: me (approvals/revocations.jsonl).
              The audit findings: judged by me (packet/audit-note.md).
              Escalation of ashby:ramp:b614563f (travel up to ~50%): nobody. It is the candidate's call and
                 Rohan is simulated, so it stays open with me and the posting is never released.
              Each commit: me (C21, unsupported: given in chat, no record here).

Not checked:  1. That a person typed the decisions. Nothing proves it; Claude Code can write
                 approvals/decisions.jsonl and config/approvers.json (APPROVAL.md section 11). A line
                 edited from refuse to approve passes the predicate (evidence/js5/two-gaps-planted.md).
              2. Pay, requirements and remote terms at release. The independent check compares title and
                 location only, and so did my MANUAL-02. On Ashby and Lever L1 and L2 dropped the country
                 tag (two-gaps-planted.md); the country check added after L2 (PLAN.md A8) is tested only.
              3. Ramp (Ashby) postings beyond the board list: the check is list-only, and no Ashby posting
                 was released.
              4. Whether the drill posting closed or Spotify left Lever: the whole board was empty that day.
              5. MANUAL-03 (out/ unchanged after the blocked release) and MANUAL-04 (my own recount of the
                 evaluation results): not done by me.
              6. My reviews against my own budget: on L1 68.2 and 34.6 seconds for 4 and 3 postings, on L2
                 432.1 and 135.4 seconds; not about 3 minutes each. My L1 refusals carry no written reason,
                 and the L2 notes are Claude Code's sample wording.
              7. The recover command before it was used: it was written 15 seconds before the recovery
                 (PLAN.md A5). I read its four core lines only afterwards (MANUAL-05), not the whole command.
              8. The boards' terms of use for republishing posting text (REGISTER.md section 9).
              9. The terminal confirm for revoke, pause and unpause (PLAN.md A6) in real use: tested only.
                 The scope recheck ran live once (L2) and found no change; it has refused only in a test.

Not claiming: That the released postings fit Rohan or that he would want them: he is simulated.
              That a posting is still open after the moment it was checked.
              That the filter is good: 16 of 20 evaluation cases, one fooled (R11), one false reject (R12), one
                 missed escalation (R13).
              That the agent notices when a board goes empty: on L1 it did not (C16).
              Anything beyond 4 boards, 1 fictional candidate and 2 live runs on one day.
              That the reviews of this work are independent of the model that built it.

Signed or withheld: Signed. Pavithra Prasad, 2026-12-13
```
