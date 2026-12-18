# Plan

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) (authoritative; my decisions, 2026-12-18). Claude arranged the text into this structure; the decisions are mine (Omkar Salian).

## Project steps, dependencies, and the evidence on each edge
Each phase ends in a commit; the next phase starts only once that commit exists.

| Step | Depends on | Evidence that the edge holds |
|---|---|---|
| 0. Setup and repo skeleton (done) | — | commit `a6670df` |
| 1a. Gate answers locked | 0 | commit `add5a5e` (`gate/gate-short-version.md`) |
| 1b. Six gate documents (this packet) | 1a | commit containing `packet/brief.md` … `packet/pre-mortem.md` |
| 1c. Dev/held-out split frozen | 1a | commit containing the held-out SHA-256 manifest, earlier than any tuning commit |
| 1d. Contract + failing tests | 1a, 1b | commit with tests failing, before any `src/` implementation commit |
| 2. Implement loop, tools, policy, state, gate CLI, `ScriptedModel` until tests pass | 1b, 1c, 1d | test run output saved in [evidence.md](evidence.md) |
| 3. Eval on dev, then **once** on held-out; controlled failure with `--vulnerable`; audit after predictions | 2 | eval output, casebook entry, reviewer response — [evidence.md](evidence.md), [audit-note.md](audit-note.md) |
| 4. Evidence, artifact, audit note with sign-off, transfer reflection, link check, stranger run, recording, push, zip | 3 | final commit hash in Canvas |

## One run of the agent
1. **Observe:** take the next unprocessed message (and its thread).
2. **Decide:** the model proposes one tool call.
3. **Act:** the call is checked against the allowlist, the `zod` schema and the policy, then executed or refused.
4. **Record:** the model request, the application result, and the step are logged; state is saved.
5. **Stop** when a code-enforced condition fires (below); then run the end-of-run reconciliation.

## Budget
Max 25 steps per run · max 10,000 simulated tokens per run (characters of model input + output ÷ 4, rounded up) · max 3 consecutive errors. Defaults are adjustable via config for tests.

## Stop conditions (none is "the model said done")
`inbox_empty` · `step_budget` · `token_budget` · `error_limit` · human stops the run at the gate.

## Refusal paths
Refuse immediately on: unknown/malformed tool call, outside-domain recipient, synthetic ID pattern in a draft, reply to a message the phishing check flags, send without a matching unexpired approval, hash mismatch, expired deferral, duplicate send. Each refusal is logged; a policy-blocked draft quarantines its message.

## Replanning trigger
If a contract test fails in a way that shows the design itself is wrong — not just a bug in the implementation — stop, log it in `FRICTIONAL.md`, and update the gate doc before editing code.

Approvals are handled by [gates.md](gates.md); predicted failures are in [pre-mortem.md](pre-mortem.md).
