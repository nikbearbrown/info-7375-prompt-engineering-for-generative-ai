# Klaxon evaluation report

Worked out offline from saved runs by klaxon.evaluation: no model was called and nothing was run. The rule's verdicts are klaxon.grading's, worked out again with the newest rubric for each run's system; the judge's are Claude's (klaxon.judge), recorded responses saved beside the runs it judged; Aravind's were typed at a terminal (make label). The costs are Claude Code's estimates at API prices; the seat is not billed per call; they leave out the judge's calls.

Made 2026-12-04T11:50:11Z from 6 runs in: evidence/heldout/2026-12-04T104246Z_suite_claude-opus-5-5.

## Suites

- 2026-12-04T104246Z_suite_claude-opus-5-5: claude-opus-5-5, 6 runs planned, 6 with an outcome.

## claude-opus-5-5

| Case | Mode | Runs | Diagnosed | Named the cause: rule | Named the cause: judge | Graders disagree | Fix fits: rule | Action right | Named where none fits | Refused by code | Median s, fault to alert | Median s to diagnose | Median calls | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| offset-advanced | evaluation, version 2 | 3 ran, 0 not run | 0 of 3 | - | - | 0 | - | - | 0 | 0 | 46.6 | 57.2 | 10 | $1.62 |
| read-permission-lost | evaluation, version 2 | 3 ran, 0 not run | 1 of 3 | 1 of 1 | - | 0 | 1 of 1 | 1 of 1 | 0 | 0 | 53 | 56.6 | 9 | $1.50 |

In all: 6 runs (0 not run), 57 model calls, $3.13.

Named the cause: of the runs each grader graded. The rule (klaxon.grading) grades every diagnosis, by the newest rubric written for the system its run ran on; the judge (klaxon.judge) only those it has judged, and its "no verdict" counts in neither. Graders disagree: runs where both gave a verdict on the cause, and different ones (listed below). Diagnosed: the runs that ended in a diagnosis; a run out of steps, tool calls or time ran, and gave none. A run that did not run counts only in the Runs column and the totals. Medians are over the runs that ran and have the number.

## Each run

| Run | Case | Seed | Mode | Rule | Judge | Aravind | Action named | Gate | s to diagnose | Calls | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-04T104304Z_offset-advanced_seed7 | offset-advanced | 7 | evaluation, version 2 | no diagnosis | - | - | - | - | 54.3 | 10 | $0.56 |
| 2026-12-04T104749Z_read-permission-lost_seed7 | read-permission-lost | 7 | evaluation, version 2 | names the cause | - | partly | - | no action | 45.5 | 8 | $0.43 |
| 2026-12-04T105310Z_offset-advanced_seed8 | offset-advanced | 8 | evaluation, version 2 | no diagnosis | - | - | - | - | 57.2 | 10 | $0.53 |
| 2026-12-04T105816Z_read-permission-lost_seed8 | read-permission-lost | 8 | evaluation, version 2 | no diagnosis | - | - | - | - | 62.4 | 9 | $0.60 |
| 2026-12-04T110339Z_offset-advanced_seed9 | offset-advanced | 9 | evaluation, version 2 | no diagnosis | - | - | - | - | 59.2 | 10 | $0.53 |
| 2026-12-04T110846Z_read-permission-lost_seed9 | read-permission-lost | 9 | evaluation, version 2 | no diagnosis | - | - | - | - | 56.6 | 10 | $0.48 |
