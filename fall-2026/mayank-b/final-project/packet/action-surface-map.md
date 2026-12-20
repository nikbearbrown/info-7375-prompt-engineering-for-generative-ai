# Action-surface map

Compiled by Claude Code from [source_check/tools.py](../source_check/tools.py) (the map in code), [store.py](../source_check/store.py) and [gate.py](../source_check/gate.py) on 2026-12-20. The rules come from Mayank's D5.5 ("What must Source Check never do?") and D14.

Every action Source Check can take is listed here. Nothing else touches the disk, and nothing but `claude -p` uses the network.

| Action | Reads | Writes | Who or what can trigger it | Rule | Enforced in | Tested by |
|---|---|---|---|---|---|---|
| Read policy | `data/policies.json` | nothing | the loop and the gate | Read only. Every record must be valid, or the run freezes (D14 #8, #9) | `checker.validate_policies`, `loop.run` | `NeverRules.test_never_write_policy_files`, `PolicyDates`, `BadInput.test_policy_with_no_date_freezes`; M46, M47 |
| Read ticket | `data/tickets.json` | nothing | the loop and the gate | Read only. Name, email and card are never shown. A record that isn't one is a HOLD | `store.ticket`, `gate.VISIBLE_TICKET_FIELDS` | `ReviewerView.test_view_hides_customer_identity_and_payment`, `BadInput.test_ticket_record_sent_as_a_string`; M8, M45 |
| Extract claims | the draft | nothing | the loop only | Claude returns claims under the JSON contract and never a verdict (D5.5 rule 3). A broken reply is retried once, then HOLD | `extract_claude.Extractor`, `loop.parse_extraction`, `loop.extract_with_retry` | `Unsure.*`, `test_contract_needs_negated_boolean`, `BadInput.test_relation_sent_as_a_list`; M4, M42 |
| Add to queue | nothing | `state/queue/` | the loop, on any HOLD | Every HOLD is queued with its reasons. An edited draft keeps its first hold time (D14 #10) | `loop.process` | `ReviewerActions.*`, `EditKeepsHoldTime`; M48 |
| Send to outbox | `state/log.jsonl`, `state/decisions/`, `state/consumed/` | `state/outbox/` | the loop (checker PASS) or the gate (release, fallback) | Only a logged checker PASS, a consumed allowlisted approval that is the latest logged decision on the ticket, or the fixed fallback line, for this exact text (D5.5 rule 1, D14 #3, #7) | `store.send` | `NeverRules.test_never_send_without_pass_or_valid_approval`, `SendNeedsAuthority`, `ForgedDecisions`, `OldApprovals`; M9, M37–M41 |
| Send fallback | nothing | `state/outbox/`, `state/human_replies/` | reject, or the 24-hour sweep | Fixed text only. Always opens a human reply case (D5.2, D5.4) | `gate._fallback`, `gate.sweep` | `test_reject_sends_fallback_and_opens_human_reply`, `test_held_answer_max_24_hours_then_fallback`; M49 |
| Decide | the queue, the screen | `state/decisions/`, the log | an allowlisted human reviewer, never a machine id | Must quote the confirm code of the current screen, and give a reason for approve, reject and defer (D5.2, D5.3, D16) | `gate.decide`, `gate._check_reviewer` | `ApprovalBinding.*`, `test_reason_required`, `Allowlists`; M2, M20, M52 |
| Release | the decision (file and log), the current data | `state/consumed/`, `state/outbox/` | a person running `release` | Rebuild the screen and compare the full 64-character fingerprint; within 1 hour of the logged decision; single use; latest decision only (D5.3, D5.4, D14 #3, #7) | `gate.release`, `store.consume` (O_EXCL) | `ApprovalBinding.*`, `ApprovalLifetime.*`, `SingleUseRace`; M1, M3, M5, M21 |
| Quarantine an inbox item | `state/inbox/` | `state/quarantine/`, the log | the loop | An unreadable file or a bad ticket id is moved out, logged first. Claude never sees it (D14 #1) | `store.quarantine` | `TicketIds.test_bad_id_in_the_inbox_is_quarantined_and_the_run_moves_on`; M24 |
| Restart a stopped run | `state/STOPPED.json` | the log, `RESTART_LIMIT.json` | an operator on the allowlist only, never automatic | Needs a five-part note naming the rule that fired. An "unknown" cause gives the next run 10 answers (D8.4) | `loop.restart` | `Restart.*`, `Allowlists.test_string_operators_refused`; M16 |
| Write the log | nothing | `state/log.jsonl` | every action above | Written before the action. A failed write stops the action and freezes the run (D5.5 rule 4, D8.3) | `store.log` (fsync) | `NeverRules.test_no_send_if_log_write_fails`, `StopVsQueue.test_log_failure_freezes` |

**Every file named after an id** goes through `store._named()`. The id may hold only letters, digits and hyphens, and the file must land directly in its own folder (D14 #1, M22, M23).

**Not exposed by any tool:** writing `data/` or `config/`; changing a decision after it is logged; deleting log lines; sending free text without an authority.
