# Plan

How a DataSentry run moves from step to step, using one real run, [yellow-v2-2](../runs/2026-12-18_043719_yellow-v2-2/), as the example. The rules for each step are in [CONTRACT.md](../CONTRACT.md); this page only says what each step needs before it can start, which record proves it happened, and where a run can stop or be refused.

## The steps, their dependencies and the evidence on each edge

| # | Step | Depends on | The record that proves it happened (yellow-v2-2) |
|---|---|---|---|
| 1 | I prepare the table: the clean copy, its description and docs | My cleaning rules | [data.json](../results/2026-12-18-v2-data/data.json) (hashes), [MANIFEST-v2.json](../heldout/MANIFEST-v2.json), [version-2-decisions.md](version-2-decisions.md) |
| 2 | The planner reads the schema, profiles and docs, and submits a plan | Step 1 | [exam/plan.json](../runs/2026-12-18_043719_yellow-v2-2/exam/plan.json), [trace.jsonl](../runs/2026-12-18_043719_yellow-v2-2/trace.jsonl) |
| 3 | The plan check accepts or refuses the plan ([§6](../CONTRACT.md#6-the-plan-check)) | Step 2 | [exam/plan-check.json](../runs/2026-12-18_043719_yellow-v2-2/exam/plan-check.json) |
| 4 | The stop point: the spec and plan are written, then the run pauses ([§7](../CONTRACT.md#7-the-stop-point)) | Step 3 accepted | [stop-point.json](../runs/2026-12-18_043719_yellow-v2-2/stop-point.json) |
| 5 | Code plants the defects and writes the answer keys | Step 3 accepted | [planted-25/answer_key.json](../runs/2026-12-18_043719_yellow-v2-2/exam/planted-25/answer_key.json), [planted-99/answer_key.json](../runs/2026-12-18_043719_yellow-v2-2/exam/planted-99/answer_key.json) |
| 6 | The writer works in rounds: write checks, test them on the clean copy, read the report, submit | Steps 4 and 5 | [round1/checks.py](../runs/2026-12-18_043719_yellow-v2-2/round1/checks.py), [dev-report.json](../runs/2026-12-18_043719_yellow-v2-2/round1/dev-report.json), [frozen.json](../runs/2026-12-18_043719_yellow-v2-2/round1/frozen.json), [trace.jsonl](../runs/2026-12-18_043719_yellow-v2-2/trace.jsonl) |
| 7 | The harness scores both seeds against the pass line ([§9](../CONTRACT.md#9-the-pass-line)) | Step 6 frozen | [harness-score-25.json](../runs/2026-12-18_043719_yellow-v2-2/round1/harness-score-25.json), [harness-score-99.json](../runs/2026-12-18_043719_yellow-v2-2/round1/harness-score-99.json), [state.json](../runs/2026-12-18_043719_yellow-v2-2/state.json) |
| 8 | Yellow October is scored before the gate (yellow only) | Step 7 passed | [heldout-yellow-2026-10-v2.json](../runs/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-10-v2.json) |
| 9 | I decide at the gate ([§14](../CONTRACT.md#14-the-human-gate-one-gate)) | Steps 7 and 8 | [gate/view-2026-12-18_044041.md](../runs/2026-12-18_043719_yellow-v2-2/gate/view-2026-12-18_044041.md), [gate-log.jsonl](../approved/gate-log.jsonl), [approval.json](../approved/2026-12-18_043719_yellow-v2-2/approval.json) |
| 10 | The after-approval month is scored once ([§16](../CONTRACT.md#16-how-success-is-judged-and-what-it-is-not-for)) | Step 9 approved | [heldout-yellow-2026-06-v2.json](../approved/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-06-v2.json) |

Green runs follow the same steps without step 8: nothing held out is scored before green's gate, and green October is scored only after an approval.

Two steps changed after version 1. Version 2 added the pause at step 4: 3 minutes before the writer's first round and 1 minute before each later round. Before that, the stop point was a file the run wrote but never waited on. The file-access guard in step 6 was added after the independent review (test in `b8afd4a3`, fix in `818b6e86`); every recorded run used the earlier code ([audit note, finding 1](09-audit-note.md)).

## Stop and refusal paths

Every way a run can end is recorded in its `state.json` ([§13](../CONTRACT.md#13-when-a-run-stops)). None of them is "the model said it was done": submitting a plan ends the planner's turn, and submitting checks ends a round, but neither ends the run.

- **Before planting:** the plan check refuses the plan, or the planner returns no valid plan. Nothing is planted.
- **At the stop point:** I create `STOP` in the run folder, and its text is recorded as the reason.
- **During writing:** write_checks refuses code that breaks the code policy, the file-access guard, the headroom and date rule, or the comment rule ([§12](../CONTRACT.md#12-what-the-checks-code-may-contain)). The writer gets the reason and can fix it within the round's tool budget ([§10](../CONTRACT.md#10-the-budget)); a refused write still counts against that budget. If the budget runs out, the round ends: the harness freezes and scores the last checks written, and if none were written, the run ends.
- **The run ends** when:
  - the pass line is met;
  - the writer rounds are used up;
  - the clean copy passes, so the clean-copy feedback has nothing left to report;
  - no usable checks were written;
  - a scorer, harness or tool error occurs (recorded as an error, never as a pass);
  - a protected file changes;
  - a budget limit is used up: the 4 model calls, the 900-second limit per call, or the 60-minute wall clock. Two of these are enforced less strictly than stated ([audit note, finding 11](09-audit-note.md)).
- **At the gate:** I approve, refuse or defer. Only an approval goes on to step 10. An approval stops counting if anything it's bound to changes. What it's bound to, and the gaps the review found, are in [§14](../CONTRACT.md#14-the-human-gate-one-gate) and the [audit note](09-audit-note.md) (findings 2 and 12).
- **After approval:** the scorer refuses an after-approval set before approval, and refuses to score it a second time ([§15](../CONTRACT.md#15-must-never)).
