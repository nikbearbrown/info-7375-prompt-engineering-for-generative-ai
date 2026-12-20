# Independent code review, 2026-12-20

- **Reviewer:** a separate Claude Code subagent (Claude Opus 5.5).
- **What it was given:** the code, the README and the decision notes. It was not given Mayank's audit predictions (D12) or Claude Code's own conclusions.
- **How it worked:** on a copy, offline, with fake extractors; it did not modify the project.
- **Who checked it:** Claude Code re-ran the reproductions for findings 1, 2 and 3 on 2026-12-20, and all three reproduced.
- **Verdicts on each finding:** Mayank's, in `packet/audit-note.md` (link added once that file is written).

Severity is the reviewer's. R = reproduced by the reviewer; read = found by reading the code.

| # | Sev. | Where | Finding | How found | Rule broken |
|---|---|---|---|---|---|
| 1 | high | store.py:59-63, 89-92, 113-114 | A ticket id containing `..` writes files anywhere under `state/`. `load` of `x/../../outbox/000001-T1` put a held draft into the outbox with no check and no approval, and `x/../../STOPPED` broke later runs | R, and re-run by Claude Code | D5.5 rule 1 |
| 2 | high | coverage.py:82-106 | Step 3 compares too little. The unit is ignored (24 days passes as 24 hours; 90 weeks as 90 days). The anchor and topic are never compared with the quote. A second promise inside one quote ("…and we will waive the change fee", "$200 credit") PASSes | R, and re-run by Claude Code | D8.5 step 3, D3.3 |
| 3 | high | gate.py:170-174 | An old approval still sends after a defer. An approval refused after a policy change sends again if the change is reverted | R, and re-run by Claude Code | D5.2, D5.4 |
| 4 | med | gate.py:147-190 | Nothing locks a ticket. Two approvals released at once both send, and a reject in the same window sends the fallback *and* the draft | R (simulated interleaving) | D5.3, D5.2 |
| 5 | med | coverage.py:33 | Negations with a curly apostrophe (can’t) or "un-" (unavailable) are not detected, so the answer PASSes | R | D8.5 step 3, D9, D10 |
| 6 | med | gate.py:69-74 | `render` prints control characters, so `\r` can hide part of the draft on screen while the full raw text is sent. The claim line still shows "after" | R | D5.2, D5.3 |
| 7 | med | gate.py:147-152, store.py:128-133 | A hand-written decision file in `state/decisions` is accepted, with no `decision` event in the log; editing `decided_at` extends an approval's life. Needs write access to `state/` | R | D5.5 rule 1 |
| 8 | med | loop.py:58, 189-191; checker.py:40, 49 | Bad input crashes the whole run instead of HOLDing: a `relation` sent as a list, a ticket record sent as a string, an inbox item with no draft (blocks the inbox forever), a policy with no `effective` | R | D5.6 |
| 9 | med-low | checker.py:40, 63 | Effective dates are compared as strings and never validated, so `2026-9-01` hides a newer version and an outdated promise PASSes | R | D2, D3.2 |
| 10 | med-low | gate.py:131-134, 193-203 | Editing an answer escapes the 24-hour maximum wait: the new draft sits in the inbox, which `sweep` doesn't look at | R | D5.4 |
| 11 | low | coverage.py:26-38 | A promise with no listed keyword ("Your second checked bag is free.") PASSes | R | D8.5 unsafe direction (predicted in D12) |
| 12 | low | loop.py:208; config/run.json | The call, dollar and wall-clock caps write STOPPED, so the next run needs an operator restart; D8.1 says leftovers "just wait for the next run". `max_usd` is null, so the dollar cap is not enforced | R / read | D8.1 |
| 13 | low | store.py:56, 178 | If `"reviewers"` is a string, not a list, `set()` makes single letters, and reviewer `"s"` can approve | R | D5.3 |
| 14 | low | tests | Three tests don't test what they claim: `test_booking_date_inside_a_claim_is_not_used` HOLDs before the contract is checked; the edit test's error is "no open queue entry", not a code mismatch; `test_tied_to_one_ticket` uses an argument the CLI never passes | R / read | — |

**Checked and found sound by the reviewer:**
- Single use per approval is atomic. `send()` refuses an unlogged PASS, an unconsumed approval, or fallback mode with other text.
- The fingerprint catches changes to the draft, extraction, booking date or policy versions.
- The booking-date rules hold, and `write_file` refuses `data/`.

The reviewer's reproduction scripts were kept in Claude Code's scratch folder and are not committed.
