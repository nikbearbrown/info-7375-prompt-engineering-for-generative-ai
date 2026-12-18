# plan

Written 2026-12-17, before any DryRun code. The full plan, its two reviews and its 20 amendments are in [PLAN.md](../PLAN.md); this is the packet view: steps, what each depends on, the evidence each leaves, and where it stops or refuses. Drafted by Claude Code.

## Steps of one task

| Step | Depends on | Evidence it leaves | Stops or refuses when |
|---|---|---|---|
| 0 build | a fixture spec | `work/<name>-<id>/`, its marker, a `workspaces` row | — |
| 1 observe | a registered workspace | the before-manifest (JSON) in the attempt row | not registered: DECLINED |
| 2 decide | 1 | `model_request` record: prompt hash, model label, date, raw reply | reply invalid 3 times: INVALID; budget used: BUDGET |
| 3 validate | 2 | policy result per command, rule named | any command refused: DECLINED; same command list and same prediction as before: REPEAT (A24) |
| 4 act | 3 | `app_result` record: exit codes, first 4 KB of output, timed-out flag, the after-copy | timeout or non-zero exit: BLOCKED |
| 5 compare | 4 | the actual diff, every finding | protected path, prediction mismatch, contract: BLOCKED |
| 6 record | 5 | `claim` record: the status and its reason | — |
| 7 review | 6 = READY | the rendered screen bytes, the decision, the fingerprint | refuse or defer: nothing applied |
| 8 apply | 7 = approve | backup, replay log, verifier result | expired, used, stale, fingerprint changed: refused; verifier finds a difference: ROLLED BACK |
| 9 revise | 6 = BLOCKED, my review | a new attempt linked to the old one | — |

Budgets per task: 3 model calls (only invalid replies are re-asked), 1 sandbox run per command, up to 3 commands, a wall-time limit set from measured timings (PLAN.md A12).

## Order of work

L0 (this commit): gate, packet 1–6, cases, scoring rules, tests. L1: steps 0–6. L2: steps 7–9. L3: live models and the evaluation (dev first, held-out once at the end with `--final`). L4: the Claude Code hook. L5: the Redis job queue.

## Replanning triggers

- A dev run shows a scoring rule is wrong (not the model): I review it, log an amendment, and rerun dev before held-out. Held-out results never trigger a change before the report is written.
- L4 or L5 not working by Dec 19 14:00 ET: recorded as deferred with its reason (PLAN.md A12).
- Docker unavailable on the stranger's machine: the README's offline route (fake sandbox, labelled) is what they run, and STRANGER-RUN.md says so.

## Packet map

| # | Document | Status at L0 |
|---|---|---|
| 1 | [brief](brief.md) | written; three lines left for me |
| 2 | [data-boundary](data-boundary.md) | written |
| 3 | [action-surface-map](action-surface-map.md) | written |
| 4 | plan (this file) | written |
| 5 | [gates](gates.md) | written |
| 6 | [pre-mortem](pre-mortem.md) | written; lead entry is mine |
| 7 | evidence | after the runs |
| 8 | artifact | after L1–L3 |
| 9 | audit-note | after the runs, with the sign-off |
| 10 | transfer-reflection | last, with my decision |
