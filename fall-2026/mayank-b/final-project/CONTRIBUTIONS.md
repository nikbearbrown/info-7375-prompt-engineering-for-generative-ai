# Contributions: what was accepted, changed or rejected

Compiled by Claude Code from [notes/decisions-mayank.md](notes/decisions-mayank.md) and the commits. Every row points to a dated record.

| When (UTC) | Who proposed | What | Outcome | Record |
|---|---|---|---|---|
| 2026-12-18 | Claude Code | Compared project ideas 6 and 8; Claude Code leaned to 8 for time | **Changed**: Mayank chose 6 | D1 |
| 2026-12-20 05:20 | Mayank | Asked which date picks the policy version | Found a gap in the October design: it used the check date | Q-open-1, D2 |
| 05:37 | Mayank | Booking date picks the version, plus a today's-version check | **Built** | D3, FP-CP2/3 |
| 05:37 | Claude Code | Unknown rebooking status should HOLD (EXTENSION) | **Accepted** by Mayank | D4 |
| 05:37 | Claude Code | Today's-version check applies to every topic (a reading of D3) | **Accepted** | D4 |
| 06:0x | Mayank | Gate contract: who sees what, actions, binding, expiry, never-rules, stops | **Built** test-first | D5, FP-CP6/7 |
| 06:0x | Claude Code | A 12-character confirm code on the screen (MECHANISM for D5.3) | Built and labelled; not separately confirmed | gate.py |
| 06:43 | Claude Code | Drop n8n/Slack (proposed 2026-12-18) | **Accepted**, with his reason | D7 |
| 06:43 | Mayank | Budget and caps, streak and rate rules, freeze vs queue, restart note, coverage check | **Built** test-first | D8, FP-CP14/15 |
| 06:43 | Mayank | Corrected Claude Code's question: "nothing is sent" should mean only new processing stops | **Changed** the stop design | D8.3 |
| 06:52 | Claude Code | Negated claims always HOLD (EXTENSION) | **Accepted** | D9 |
| 07:27 | Claude Code | Pointed out that H4 contradicts D3/D4 | **Changed**: Mayank corrected his expectation before any run, not the rule | D10 |
| 07:27 | Claude Code | Added `cannot`, `can't`, `n't` to the negation patterns | **Accepted** as Claude Code's addition | D10 |
| 07:27 | Mayank | F6 note relied on `other_conditions`, which doesn't exist | **Retracted** by Mayank; logged as a contract gap | D10 |
| 07:41 | Claude Code | Eval HOLD-rate threshold 0.85 (expected rate rounded up, a MECHANISM for D8.2) | Used; not separately confirmed | run_heldout.py |
| 08:01 | Mayank | Rejected the controlled-failure draft as reviewer | Fallback sent | D11 |
| (session) | Claude Code | Mutation run found 2 untested rules (M5, M9) | **Fixed** with tests labelled as written after the code | FP-CP7 |
| (session) | Claude Code | Container run showed the mutation script was flawed | **Fixed** with a baseline check | FP-CP10 |

*Mayank's view of what he accepted, changed or rejected, and why, is in his FRICTIONAL entries.*
