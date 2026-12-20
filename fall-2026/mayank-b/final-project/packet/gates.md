# Gates

There are three human gates in Source Check. Each was written by Mayank before any code for it existed: D5, D8.3–D8.4 and D16, in [notes/decisions-mayank.md](../notes/decisions-mayank.md). The tests quote his words, and they were committed before the code (7f0155df before c011b7ae; 6b97804c before 78212740). The mapping below was compiled by Claude Code on 2026-12-20.

## Gate 1: a held answer, before it reaches the customer (D5)

**Who:** "A support supervisor trained on the policy, because a supervisor is more likely to know when a policy changed." (D5.1). Only ids on `config/reviewers.json` may decide. Machine ids (`support-bot`, `claude`, `claude-code`) are refused even if someone allowlists them.

**What they see** (D5.1): the draft exactly as it would be sent, every claim with its exact quote, the policy line for the booking-date version (and today's, if different), the booking date, travel date and fare type, the hold reasons, and a confirm code. No name, email or card. Hidden characters are shown escaped (D14 #6).

**Rules, and where each is enforced:**

| His rule | Code | Tests | Mutation |
|---|---|---|---|
| "Approve: the exact text they saw goes to the outbox. A reason is required" (D5.2) | `gate.decide`, `gate.release` | `test_approve_sends_exact_text_seen`, `test_reason_required` | — |
| "Reject: the customer gets a fixed fallback line … and the case goes to a human reply queue" | `gate._fallback` | `test_reject_sends_fallback_and_opens_human_reply` | — |
| "Edit: the edited text is a new draft … Their old view doesn't count for the new text" | `decide(edit)` puts it back in the inbox | `test_edit_is_a_new_draft_checked_from_the_start`, `test_old_screen_code_cannot_approve_edited_text` | M20 |
| "Defer: … can't be deferred past the max wait" | `gate.sweep` | `test_defer_keeps_it_queued_until_max_wait_then_fallback` | — |
| "the hashes don't match, the send is refused" (D5.3) | `release` rebuilds the screen and compares the **full 64-character fingerprint** | `ApprovalBinding.*` | M1 |
| The 12-character confirm code (Claude's mechanism, approved by Mayank in D16 "only if release compares the full fingerprint") | `decide` checks the code against the current screen; `release` compares the full fingerprint (gate.py:237) | `test_wrong_code_means_not_what_they_saw` | M20 |
| "An approval is single use. It's tied to one ticket id" | `store.consume` (atomic create) | `test_single_use`, `test_tied_to_one_ticket`, `SingleUseRace` | M5, M21 |
| "Only ids on a human reviewer allowlist can approve. The bot and Claude … are refused in code" | `gate._check_reviewer` | `test_only_allowlisted_humans_can_decide`, `test_bot_and_claude_refused_even_if_allowlisted`, `Allowlists` | M2, M52 |
| "One hour from when the reviewer decides, or until any policy version for that topic changes" (D5.4) | `release`: expiry from the **logged** decision time (D14 #7); an observed policy change voids the approval for good (D14 #3) | `ApprovalLifetime.*`, `ForgedDecisions`, `OldApprovals` | M3, M39, M41 |
| "a held answer can't wait more than 24 hours total" | `gate.sweep`, including edited drafts still in the inbox (D14 #10) | `test_held_answer_max_24_hours_then_fallback`, `EditKeepsHoldTime` | M48, M49 |
| D14 #3: "release only accepts the latest decision event for that ticket"; a defer or refused release voids it | `release` | `OldApprovals` | M37, M38 |
| "No decision without a log entry" (D5.5 rule 4) | `store.log` before every action; `release` and `send` require the logged decision (D14 #7) | `test_every_decision_is_logged`, `test_no_send_if_log_write_fails`, `ForgedDecisions` | M40 |

**Used by a person:** Mayank, as `sup-mayank`, reviewed the controlled-failure hold and rejected it (D11, decision `D-20261220T080123Z-DV2-04aa40b0`, evidence `evidence/2026-12-20T07-42-29Z-controlled-failure-recovery-log.jsonl`).

## Gate 2: restarting a stopped run (D8.3, D8.4)

- "Only a person on the operator allowlist can restart … Never the bot, never Claude, never automatic."
- They must write five things: the rule that fired, what they looked at, the cause or "unknown", what they changed, and why it's safe. The note must name the rule that actually stopped the run. An "unknown" cause gives the next run 10 answers.
- Code: `loop.restart`. Tests: `Restart.*`. Mutation: M16.
- What a stop leaves working (D8.3): the queue keeps working, so approvals and fallbacks still go out. The exception is a stop that touches the release path (unreadable or changed policy file, failed log write). That freezes everything. Tests: `StopVsQueue.*`.
- Caps are not stops (D14 #12). Hitting 50 answers, 100 calls, $15 (D15) or 15 minutes ends the run normally, and the next run just runs. Tests: `Caps`. Mutations: M50, M51.

## Gate 3: the eval threshold (D8.2, D16)

- D8.2: thresholds are "set from the expected HOLD rate of that set", written and logged before the run, and never changed after held-out results.
- The 0.85 used in the held-out run was computed by Claude Code's script (`scripts/run_heldout.py`) from the 13/16 expected HOLD rate. Mayank approved it after the run in D16 and does not claim it as his own pre-run decision.
- His rule for next time (D16): "I'd write the threshold myself, before the run, with a margin of at least two cases."
