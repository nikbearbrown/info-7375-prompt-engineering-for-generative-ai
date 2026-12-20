# Transfer reflection

## The decision: ship, narrow, defer or stop

**Narrow.** I'll use DataSentry only where the evidence supports it:

- **Where:** NYC taxi tables, prepared by hand.
- **What for:** testing AI-written data checks before anyone relies on them, not proving that the data is safe.
- **Conditions:**
  - a person reads the full gate view and takes real time over it;
  - the after-approval month is scored once;
  - the known limits stay in view, especially limits written as expressions ([finding 3](09-audit-note.md)) and gate guards that protect against accidents, not against someone at the keyboard ([finding 12](09-audit-note.md)).

## Why (the evidence)

Within that scope, it worked:

- **The gate caught what it should have.** I refused final-2, whose September-only dates made yellow October flag all 10,000 good rows, and green-v2, whose limits were the headroom rule's own arithmetic ([05-gates.md](05-gates.md)).
- **One approved set of checks held on a month nobody had opened.** On June 2026: 5 of 5 caught, 0 good rows flagged ([record](../approved/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-06-v2.json)).
- **The safety parts held up, except the code policy, which the reviewer got past** (finding 1, now fixed in `818b6e86`). All seven scripted failure cases ended as designed: every attack was refused, or the run stopped with the expected reason ([summary.json](../eval/failures/summary.json)). The independent review found the plan check and the scorer sound ([audit note](09-audit-note.md)).

**Not ship.** Using it widely would claim more than I've shown:

- it ran on two taxi tables, and getting a new table ready is manual;
- the 5/5 results barely separate runs (finding 5);
- version 1's unseen month failed, with 1 good row flagged in February ([record](../approved/2026-12-17_202751_controlled-failure-rerun/heldout-yellow-2025-02.json));
- my only version 2 approval came from an incomplete view (finding 2);
- both agents are Claude.

**Not defer.** Deferring means waiting for one specific missing result. I already have enough to say what DataSentry is good for. More runs on the same tables wouldn't change that; only a version 3 on new tables would.

**Not stop.** It did what it was built to do within its scope. The review found real problems that can be fixed (finding 1 already is, in `818b6e86`), not a broken idea.

**What would widen it:**

- a version 3 that takes any table, estimated at 5–7 more days;
- more unseen months;
- plantings that a weak set of checks wouldn't catch automatically, so that held-out results actually separate good checks from weak ones.

## What I will hand to an agent more readily

- **Code written to tests committed first.** Most of the code was written to tests committed first. Claude Code wrote the tests from my contract, committed them before the code, and then wrote the code until they passed (the "Test … before …" commits). The finding 1 fix followed the same pattern: the test in `b8afd4a3` and the fix in `818b6e86`. Afterwards, all 353 tests passed, and six replays of recorded runs gave the same checks as before.
- **The data pipeline, replays and scoring.** `setup_data.py` rebuilt every data file from the public months, and the reviewer's fresh run matched 15 of 15 hashes. The demo replay reproduced yellow-v2-2's checks exactly.
- **Drafting documents from records.** The data boundary, action-surface map, evidence and artifact documents were drafted from the repository, and I checked each one. I changed one line, in the evidence document.

The lesson is that I'll hand these over *under a contract and tests*, not on trust. The code policy passed every test we wrote and was still bypassable (finding 1), so the tests decide how far I can trust the code.

## What I will keep practising myself

- **Writing a contract precisely.** My contract said write_checks rejects any checks that break the headroom rule, but the code only read plain numbers (finding 3). It also used words like "close to the maximum" without a number.
- **Judging at the gate, and writing down why.** I approved yellow-v2-2 and deferred two similar runs, and the log doesn't show what separated them (finding 8). The distinction I drew was thin. I want my reasons on the record at the moment I decide.
- **Using the controls I build.** I planned 5–10 minutes per gate and spent about a minute after the first one. I pressed Enter almost at once at most stop points (finding 7). A control I don't use is only decoration.
- **Predicting my own weak spots.** Six of my eight predictions matched findings, but I missed the most serious one, because I'd written that `check_policy` blocked file reads and never tested it (finding 1).
- **Checking claims against records.** My README told a cleaner story of the controlled failure than the records support (finding 4), and several documents had drifted from the records (finding 9). Before I state something, I'll check it against the file that proves it.
