The evidence Deepak was shown before his ship, narrow, defer or stop decision
([transfer-reflection.md](../transfer-reflection.md)). Prepared by Claude Code on Dec 17, 2026;
E9, E10, E15 and E16 updated and E17 to E19 added on Dec 19, 2026. It makes no recommendation:
the decision, its reasons, who can revisit it and what would change it are Deepak's. Every row
cites a file; a number is quoted only from the file named.

# The decision: evidence for each option

The options, as the course names them: ship, narrow, defer, stop. Doing less, or not deploying,
is an option too.

## What the files show

| # | Evidence | File |
|---|---|---|
| E1 | The test suite, both eval replays and the four browser e2e scripts pass on the mock API | `packet/evidence.md`, "Code change 3", "After the change" |
| E2 | A part is touchable only after the teacher's check of the part as it is now; publish refuses stale checks | `packet/plan.md`, Contract 1; `packet/gates.md` |
| E3 | Live calls are refused past the $150 budget, and outside a table of allowed calls | `packet/plan.md`, Contracts 2 and 3 |
| E4 | Questions, live, heart: source correct 36 of 38, citations correct 35; brain: source 35 of 35, citations 34 | `eval/qa/RESULTS.md` |
| E5 | Off-figure and injection questions on the heart: 4 of 4 each, source correct | `eval/qa/RESULTS.md`, heart table |
| E6 | Part plan on the heart: 14 of 15 areas touchable, 0 rule violations, 1 part needs the teacher | `eval/plan/RESULTS.md` |
| E7 | Touch on the demo iPhone: mean 7.93 mm, median 4.0 mm, p95 25.77 mm over 45 touches, against a 4 mm goal (Gate B fail) | `eval/gate-b/RESULTS.md` |
| E8 | Gate C (one figure printed, traced and explored end to end) and Gate D (demo checklist twice) are pending | `TRACKER.html`, gates C and D |
| E9 | Not tested with blind students or teachers | `README.md`, Limitations |
| E10 | Phone latency not measured; on a Mac, release to first spoken word p50 5.0 s, against a 2.0 s budget | `README.md`, Results and Limitations; `eval/qa/VOICE.md`; `RULES.md` |
| E11 | Voice tested on three synthetic clips only | `eval/qa/VOICE.md:5`, `:16` |
| E12 | A sighted helper sets the corners; nothing detects the phone or sheet moving | `docs/EDGE_CASES.md` X5, X6 |
| E13 | The subject label and line labels are spoken without the teacher's approval | `packet/gates.md`; `packet/action-surface-map.md`, "Must never" |
| E14 | Four pre-event spike scripts can call the Meta API outside the permission table, the budget stop and the ledger; nothing runs them | `spikes/README.md`; `packet/action-surface-map.md` |
| E15 | No held-out set existed before tuning. One was frozen on Dec 18 (`f1e4c39`): 54 of 56 deterministic cases matched (the 2 others were wrong expectations); 15 of 15 live questions primary, 9 of 10 secondary. Its questions use the development sheets (review F12; Deepak judged it a false positive, rev 633) | `packet/evidence.md`, held-out sections |
| E16 | The Meta API key was not rotated; it worked for the Dec 18 held-out live run | `TRACKER.html`, decision "INFO 7375: Meta API key"; `packet/evidence.md` |
| E17 | The permission table does not stop the question path calling SAM through `segment` (caller set to "s2"); nothing calls it today (review F10, genuine, rev 631) | `packet/evidence/raw/2026-12-19-f6a5a65-fresh-context-review.md`; `services/api/app/meta/live_client.py:318` |
| E18 | From a fresh GitHub clone, install, the code steps of `make final-verify`, the controlled failure and the mock-mode steps worked; three README gaps were found and fixed | `STRANGER-RUN.md`, record 2 |
| E19 | No stranger run; record 1 not done by Deepak | `STRANGER-RUN.md` |

## Each option against the files

| Option | Rows that bear for it | Rows that bear against it |
|---|---|---|
| Ship (both modes, as built) | E1, E2, E3, E4, E5, E6, E18 | E7, E8, E9, E10, E11, E12, E13, E15, E17, E19 |
| Narrow (for example the author side only, with the teacher's check; student use later) | E1, E2, E3, E6 for the author side | E13 for what the student would hear; E8 for a printed sheet end to end; E9 for teachers too |
| Defer (no deployment until named evidence exists) | E7, E8, E9, E10, E15 name evidence that does not exist yet | E1 to E6 show what already works |
| Stop | E7 and E9 if the touch goal or user testing cannot be met | E1 to E6; no file records a reason the need itself is gone |

The "Narrow" example is the one the course prompt gives; it is not a recommendation.
