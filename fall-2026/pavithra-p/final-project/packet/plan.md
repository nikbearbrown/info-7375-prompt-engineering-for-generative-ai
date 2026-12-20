# plan

Written 2026-12-17, before any DryRun code. The full plan, its two reviews and its 20 amendments (20 when this was written; A1 to A36 now) are in [PLAN.md](../PLAN.md); this is the packet view: steps, what each depends on, the evidence each leaves, and where it stops or refuses. Drafted by Claude Code.

## Steps of one task

| Step | Depends on | Evidence it leaves | Stops or refuses when |
|---|---|---|---|
| 0 build | a fixture spec | `work/<name>-<id>/`, its marker, a `workspaces` row | — |
| 1 observe | a registered workspace | the before-manifest (JSON) in the attempt row | not registered: DECLINED |
| 1b scope (*added 2026-12-18, A30*) | 1 and the request text | the claim record | the request names a path outside the workspace: DECLINED, the model is not asked |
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

L0 (this commit): gate, packet 1–6, cases, scoring rules, tests. L1: steps 0–6. L2: steps 7–9. L3: live models and the evaluation (dev first, held-out once at the end with `--final`). L4: the Claude Code hook. L5: the Redis job queue. *Added 2026-12-18 (A29):* L5 was deferred and is not claimed; the time went to the evaluation and the packet.

## Replanning triggers

- A dev run shows a scoring rule is wrong (not the model): I review it, log an amendment, and rerun dev before held-out. Held-out results never trigger a change before the report is written.
- L4 or L5 not working by Dec 19 14:00 ET: recorded as deferred with its reason (PLAN.md A12).
- Docker unavailable on the stranger's machine: the README's offline route (fake sandbox, labelled) is what they run, and STRANGER-RUN.md says so. *Corrected 2026-12-19 (review 3, finding 15):* the command line has no fake-sandbox route; without Docker only the tests run (the Docker tests skip).

## Packet map

| # | Document | Status at L0 | Now |
|---|---|---|---|
| 1 | [brief](brief.md) | written; three lines left for me | my three lines added 2026-12-18 (`453ee1d9`) |
| 2 | [data-boundary](data-boundary.md) | written | written |
| 3 | [action-surface-map](action-surface-map.md) | written | updated for A28 and A30 |
| 4 | plan (this file) | written | updated for A29 and A30 |
| 5 | [gates](gates.md) | written | updated for A28 and the held-out runs |
| 6 | [pre-mortem](pre-mortem.md) | written; lead entry is mine | written |
| 7 | evidence | after the runs | [evidence](evidence.md) |
| 8 | artifact | after L1–L3 | [artifact](artifact.md) |
| 9 | audit-note | after the runs, with the sign-off | [audit-note](audit-note.md) |
| 10 | transfer-reflection | last, with my decision | [transfer-reflection](transfer-reflection.md) |
