# 04 · Plan

> **State: drafted by Claude Code from the build record on 2026-12-18.** The plan was written **after** steps 1 to 3 were built; it describes what was done and what is left, not a plan made before the work. Each step lists the evidence on its edge to the next step, the stop and refusal paths, and what makes it re-plan.

## Steps, dependencies and the evidence on each edge

| # | Step | Depends on | Evidence that it is done | State |
|---|---|---|---|---|
| 1 | Contract, decision records and tests, written before any implementation | the brief | the contract tests existed and were red before the code ([STEP-1.md](STEP-1.md)) | done 2026-12-10 |
| 2 | The loop, the ledger, the budget, the policy, and the adapters (scanner, re-scanner, editor, Claude adapter) | 1 | contract suite green; adapter tests green on local fixtures ([STEP-2.md](STEP-2.md)) | done 2026-12-10 |
| 3 | The human gate, signed approvals and the PR opener behind a GitHub App (code only) | 2 | gate and opener tests green; the App itself **not created** at the time ([STEP-3.md](STEP-3.md)); created on 2026-12-20 and installed only on the private throwaway repository ([07-evidence.md](07-evidence.md#the-human-gate-experiments-2026-12-20-one-refusal-one-approval)) | done 2026-12-10 (code) |
| R | Remediation after a premortem and two reviews: network rules, blank pages, duplicate PRs, moved base, `run_aborted`, content lint, layout ceiling, redirects, encoded separators | 3 | each fix seen failing first, then passing; [07-evidence.md](07-evidence.md); ADR-0013 to ADR-0019 | done 2026-12-17 and 2026-12-18 (local fixtures) |
| 4 | Evaluation: development and held-out pages, nine planted failures, calibration of the layout tolerance, the controlled failure with a real model, a person with a screen reader on the held-out pages | R | a saved run on the development set, a calibration record frozen before the held-out set, a sealed held-out run, the PF-04 run with its prediction written first | **not done** |
| 5 | Pilot on a few real repositories whose maintainers agreed | 4, a created GitHub App, branch protection, consent | opened pull requests and the maintainers' answers | **not done** |

## Stop and refusal paths of a run

A run ends for exactly three reasons ([CONTRACT.md](CONTRACT.md) section 5): a clean re-scan (the latest tool observation has no violations on every configured page and viewport), an exhausted budget (steps or dollars, both caps required, no defaults), or a refusal (a policy denial, nothing eligible, or a person refusing the diff). "The model said it is done" is recorded and ignored. A tool failure spends a step and the loop moves on. An unexpected exception is recorded as `run_aborted` and re-thrown (it is not a stop reason). The first denial ends the run and nothing is published from a denied run. A refused fix is never offered again. A violation already in an opened pull request is not proposed again until a person releases it.

## Budgets

`budget.maxSteps`, `budget.maxUsdMicros` and `budget.reserveUsdMicrosPerModelCall` are required in the run configuration. No values are chosen for a real run; contract section 5.1 gives a starting point for development only. `maxLayoutDiffRatio` has **no value**: it must be at least 0 and below 1, calibrated on the development set only, and frozen before the held-out set runs ([CONTRACT.md](CONTRACT.md) section 7.6).

## Re-plan triggers

- A review finding or a failed check changes the contract: write or change the test first, then the code, then the contract and a decision record.
- The controlled failure with a real model does not behave as predicted: stop, record the prediction and the observation side by side, and do not edit the prediction.
- A maintainer declines, or the GitHub App cannot be created: the pilot is dropped and the evaluation stays on synthetic pages.
- The calibration cannot be done on the development set: the layout check stays a fail-closed placeholder and results are reported with that limit.

## What is left before 2026-12-20 11:59 pm ET (my list)

1. ~~The documents marked **[MY INPUT]**, **[MY VERIFICATION REQUIRED]** or **[MY SIGN-OFF REQUIRED]** and the transfer reflection ([10](10-transfer-reflection.md)).~~ Done on 2026-12-20: the personal-input items in the submission documentation have been completed. Historical records and explicitly retained annotations are distinguished from unresolved personal-input placeholders.
2. The five-minute recording, with its filename and SHA-256.
3. ~~A stranger run, or the written reason there was none.~~ Done on 2026-12-20: one independent, agent-driven stranger run ([STRANGER-RUN.md](../STRANGER-RUN.md)).
4. ~~The Frictional entries only I can write ([FRICTIONAL.md](../FRICTIONAL.md)).~~ Done on 2026-12-20: the entries I supplied are recorded there, and the 2026-12-20 expectation is marked "Not recorded" because none was written down.
5. ~~The decision on the open findings in [09-audit-note.md](09-audit-note.md) and the sign-off.~~ Done on 2026-12-20: my judgments of the findings and the Narrow decision ([10](10-transfer-reflection.md) section 4) are recorded, and the findings marked open stay open. The author sign-off is recorded in [09-audit-note.md](09-audit-note.md) section 5, withheld as an independent safety certification.
