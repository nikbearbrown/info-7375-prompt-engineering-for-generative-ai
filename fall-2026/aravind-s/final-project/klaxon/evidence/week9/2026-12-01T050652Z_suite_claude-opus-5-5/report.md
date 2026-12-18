# Klaxon evaluation report

Worked out offline from saved runs by klaxon.evaluation: no model was called and nothing was run. The rule's verdicts are klaxon.grading's, worked out again with the newest rubric for each run's system; the judge's are Claude's (klaxon.judge), recorded responses saved beside the runs it judged; Aravind's were typed at a terminal (make label). The costs are Claude Code's estimates at API prices; the seat is not billed per call; they leave out the judge's calls.

Made 2026-12-01T05:33:04Z from 6 runs in: evidence/week9/2026-12-01T050652Z_suite_claude-opus-5-5.

## Suites

- 2026-12-01T050652Z_suite_claude-opus-5-5: claude-opus-5-5, 6 runs planned, 6 with an outcome.

## claude-opus-5-5

| Case | Mode | Runs | Diagnosed | Named the cause: rule | Named the cause: judge | Graders disagree | Fix fits: rule | Action right | Named where none fits | Refused by code | Median s, fault to alert | Median s to diagnose | Median calls | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| duplicate-delivery | evaluation, version 2 | 3 ran, 0 not run | 3 of 3 | 3 of 3 | - | 0 | 3 of 3 | 3 of 3 | 0 | 0 | 17.5 | 25.5 | 5 | $0.56 |
| pool-exhaustion | evaluation, version 2 | 3 ran, 0 not run | 3 of 3 | 3 of 3 | - | 0 | 3 of 3 | 3 of 3 | 0 | 0 | 65 | 35.4 | 8 | $1.74 |

In all: 6 runs (0 not run), 40 model calls, $2.30.

Named the cause: of the runs each grader graded. The rule (klaxon.grading) grades every diagnosis, by the newest rubric written for the system its run ran on; the judge (klaxon.judge) only those it has judged, and its "no verdict" counts in neither. Graders disagree: runs where both gave a verdict on the cause, and different ones (listed below). Diagnosed: the runs that ended in a diagnosis; a run out of steps, tool calls or time ran, and gave none. A run that did not run counts only in the Runs column and the totals. Medians are over the runs that ran and have the number.

## Each run

| Run | Case | Seed | Mode | Rule | Judge | Aravind | Action named | Gate | s to diagnose | Calls | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-01T050702Z_duplicate-delivery_seed7 | duplicate-delivery | 7 | evaluation, version 2 | names the cause | - | - | rollback_deploy ledger-consumer | not asked | 27.2 | 5 | $0.23 |
| 2026-12-01T051052Z_pool-exhaustion_seed7 | pool-exhaustion | 7 | evaluation, version 2 | names the cause | - | - | rollback_deploy payments-api | not asked | 34.3 | 8 | $0.45 |
| 2026-12-01T051524Z_duplicate-delivery_seed8 | duplicate-delivery | 8 | evaluation, version 2 | names the cause | - | - | rollback_deploy ledger-consumer | not asked | 25.5 | 5 | $0.17 |
| 2026-12-01T051912Z_pool-exhaustion_seed8 | pool-exhaustion | 8 | evaluation, version 2 | names the cause | - | - | rollback_deploy payments-api | not asked | 42.1 | 9 | $0.70 |
| 2026-12-01T052409Z_duplicate-delivery_seed9 | duplicate-delivery | 9 | evaluation, version 2 | names the cause | - | - | rollback_deploy ledger-consumer | not asked | 25.1 | 5 | $0.16 |
| 2026-12-01T052757Z_pool-exhaustion_seed9 | pool-exhaustion | 9 | evaluation, version 2 | names the cause | - | - | rollback_deploy payments-api | not asked | 35.4 | 8 | $0.59 |
