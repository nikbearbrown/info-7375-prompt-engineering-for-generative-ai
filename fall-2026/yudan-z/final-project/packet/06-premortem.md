# 06 · Premortem and the controlled failure

## The failure I predicted, before the code

- **When:** written in `FINAL-PLAN.md` §4, committed in `60ca89e` (2026-12-19 19:33:20 −0500). That is before `agent/final.py` existed (`03e0d98`, 19:36:35).
- **The prediction:** the old propose step (v4 rules) puts a posting whose application window has closed into a proposal.
- **Why I expected it:** it happened for real in JS5. Item 9, Palantir's "American Tech Fellowship", closed on 2026-12-11, and I refused it on 2026-12-13.

## Triggered, on purpose (seeded)

- **The board:** `fixtures/controlled-failure/a.json` holds two synthetic postings plus the **real stored text** of JS5 item 9.
- **The run:** `python -m agent.final run --run cf-trigger-v4 --fixture fixtures/controlled-failure --rules v4`.
- **Result:** 3 proposed, including item 3, "American Tech Fellowship". The failure happened as predicted.

## Caught by the gate's check (separate step, same date-reading code)

- **The command:** `python -m agent.final check --run cf-trigger-v4`.
- **What the check does:** it re-reads each item's stored text, verifies its hash, and reads the deadline on the **check date**. It is a different step at a different time, but **not independent in logic**: it calls the same `rules5.deadline` that v5 uses, on the text the run stored. Catching this seeded case was guaranteed by construction (review finding 7).
- **Result:** REFUSED. P6 names the item and quotes "The window for submitting American Tech Fellowship applications is now through December 11, 2026."
- **Honest limit:** the check and R-DEADLINE share the date-reading code (`rules5.deadline`). A deadline neither can read ("closes next Friday", fixture F-10) passes both.

## Recovered, with review

1. The same board with v5 rules (`cf-recovery-v5`): the item is skipped with the reason "deadline passed: applications closed 2026-12-11".
2. I reviewed the failed proposal and recorded **refuse, item 3 rejected**, with my passphrase, at 2026-12-20T01:27:48Z.

## Other failures I expect and have not fixed

- F-9: a keyword-stuffed sales job.
- F-10: a deadline written in words.
- F-11: "U.S. citizens" in the plural.
- "U.S. Person Required", found in my live review (item 9) and **not caught by any rule**. See the audit note.

## Links

- [the reviewer's point on independence](../review/final-review-claude-2026-12-20.md) — "The only independence is the date."
- [the prediction](../FINAL-PLAN.md#4-the-controlled-failure-predicted-here-before-the-code) — "The old propose step (v4 rules) puts a posting whose application window has closed into a proposal"
- [trigger, check and recovery output](../runs/terminal/controlled-failure-final.txt) — "deadline passed on 2026-12-11 (checked 2026-12-20)"
- [the recovery run skips it](../runs/terminal/controlled-failure-final.txt) — "deadline passed: applications closed 2026-12-11 (run date 2026-12-20)"
- [my review of the failure](../runs/approvals/cf-trigger-v4-ae6562483062-2026-12-20T012748Z.json) — "\"rejected_items\""
- [the same failure as a unit test](../tests/test_final.py) — "def test_v4_proposes_closed_posting_check_refuses_v5_skips"
