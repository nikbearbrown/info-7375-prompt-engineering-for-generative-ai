# Plan

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) — **Revision 1 (2026-12-18), as amended by Revisions 2–3, is authoritative**; my decisions. Claude arranged the text into this structure; where wording is mine it is kept.

## Phases, dependencies, and the evidence on each edge
Each phase ends in a commit; the next phase starts only once that commit exists.

| Phase | Depends on | Evidence the edge holds |
|---|---|---|
| 0. Repo skeleton and initial notes (done) | — | commit `a6670df` |
| 1a. Gate answers, then Revision 1 | 0 | commits `add5a5e` and the Revision 1 commit (`gate/gate-short-version.md`) |
| 1b. These six gate docs | 1a | commit containing `packet/brief.md` … `packet/pre-mortem.md` |
| 1c. Dev/held-out split frozen with a hash | 1a | commit containing `fixtures/heldout/SHA256SUMS`, before any tuning |
| 1d. Contract + failing tests | 1a, 1b | commit with failing tests, before any `src/` implementation commit |
| 2. Build the loop, tools, policy, state, CLI gate, and ScriptedModel until tests pass | 1b–1d | test output in [evidence.md](evidence.md) |
| 3. Eval on dev, then **once** on held-out; `--vulnerable` controlled failure and recovery; audit predictions first, then the audit | 2 | [evidence.md](evidence.md), [audit-note.md](audit-note.md) |
| 4. Evidence, artifact, audit-note, sign-off, transfer-reflection, link check, stranger run, demo video, push and zip | 3 | final commit hash in Canvas |

## One run
1. **Observe** the next unprocessed message (and its thread).
2. **Decide:** the model proposes one tool call.
3. **Act:** allowlist → `zod` schema → policy; then execute or refuse.
4. **Record:** the model request, the application result, and the step go to the run log; state is saved.
5. **Stop** on a code check (below), then run the end-of-run reconciliation.

## Budget
Max **20** steps per run · **8,000** simulated tokens (characters of model input + output ÷ 4, rounded up) · **3** consecutive errors.

## Stop / refusal paths
- **Stop:** empty inbox, step budget, simulated token budget, consecutive errors, or human stop. None of these is "the model said it was done".
- **Refuse:** policy blocks, hash mismatches, expired deferrals, or duplicates. A policy-blocked draft quarantines its message.

## Replan trigger
If a test shows the design itself doesn't work (not just a typo or bug), stop, note it in FRICTIONAL.md, and update the gate doc before changing code.

Approvals: [gates.md](gates.md). Predicted failures: [pre-mortem.md](pre-mortem.md).
