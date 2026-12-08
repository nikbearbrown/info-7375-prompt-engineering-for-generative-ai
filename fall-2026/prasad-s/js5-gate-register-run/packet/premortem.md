# premortem

Chapter 15: stale state, invalid calls, injection, duplicate actions, privacy exposure, misleading success and other project-specific failures, each with detection, owner, response and residual risk.

- **JS4's premortem**, carried in: the shared memory's failure, two runs from one state version with the second write rejected as stale, [predicted](../PREMORTEM.md#2-the-prediction), [triggered](../PREMORTEM.md#3-the-trigger) and [observed](../PREMORTEM.md#6-result). Posting text as data, not instructions, in [its §5](../PREMORTEM.md#5-posting-text-in-the-notes).
- **JS5's controlled failure.** Predicted before it ran ([its prediction](../tests/expected/supervised_run_2026-12-07.md#8-the-controlled-failure-a-lost-approved-copy-v11-planmd-a3); [PLAN.md A3](../PLAN.md#a3--2026-12-07-the-controlled-failure-runs-form)): a lost approved copy. Detection: the approval command's check, which did not cause the loss. Owner: me. Response: restore the copy from git, verified because its name is its own SHA-256. Residual risk: a copy lost from the history too could not be restored this way, and the approval would then stop counting, a failure that fails safe.
- **The other failures JS5 predicted**, each with its record: stale state (gate_cases A4, C11); invalid calls (fooling attempts 3 and 4, in [the supervised run](../tests/expected/supervised_run_2026-12-07.md#3-fooling-attempts-2-3-4-6-and-7)); duplicate actions (approving twice, gate_cases B3); privacy exposure (the staging scan, [REGISTER.md §1](../REGISTER.md#1-data)); and misleading success: P2 was empty, so no real run's proposal reached the gate ([Run 3's record](../tests/expected/run3_2026-12-06.md#3-the-gates-answer)), and the evaluation matched every prediction because it was built from limits already known ([eval_set.md §6](../tests/expected/eval_set.md#6-results-logged-2026-12-06-after-the-run)).
- **Where it is judged.** The [audit-note](audit-note.md) shows which predicted failures were demonstrated.

## Changelog
- **v1 — 2026-12-08.** Drafted by Claude (Claude.ai) in the review chat at my request, from the record it links; every link is checked by tools/check_claims.py; the decisions are mine.
