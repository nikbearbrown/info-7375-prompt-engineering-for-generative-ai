# Gates

> Drafted by Claude on 2026-12-17 from Lavanya R's gate rules
> ([notes/2026-12-15-loop-and-gate-rules.md](../notes/2026-12-15-loop-and-gate-rules.md), items 4–6, and
> [notes/2026-12-15-fixture-plan-v1.md](../notes/2026-12-15-fixture-plan-v1.md), section 2) and the code at
> commit `318041a2`; updated 2026-12-20 to what was used. Checked by Lavanya R on 2026-12-20.

## Gate 1: run approval (one README)

- **What the approver sees** ([`checker/gate.py`](../checker/gate.py) `render`): README path and SHA-256,
  Docker image, network, limits (20 steps, 40 Claude calls, 10 minutes), every permission refused or
  enforced, and a table of every step: order, README line, exact command, promised output,
  dependency, and what preflight decided.
- **Binding**: everything on the screen is hashed into a fingerprint. To record a choice, the approver
  types the first 8 characters of it, so the record proves which screen was answered.
- **Choices**: approve runs exactly what was shown; refuse ends with nothing run; defer runs nothing
  until a later decision.
- **Expiry**: one approval, one run, marked used before anything executes. Any change to the README,
  commands, dependencies, image, permissions or limits makes the approval invalid.
- **While pending**: nothing runs. `run` refuses without an approval file.
- **Rollback**: nothing to roll back outside the container, which is deleted at the end.
- **Evidence it held**: 2026-12-15, Lavanya R approved the smoke run
  ([transcript](../evidence/gate/2026-12-15-smoke-decide-terminal.txt),
  [approval](../out/smoke-gate-2026-12-15/approval.json)); a second run on the same approval was refused.

## Gate 2: batch approval (a set of fixtures)

- One screen ([`checker/batch.py`](../checker/batch.py) `render_batch`) shows every fixture's README hash,
  network environment and step table, with one code for the whole screen.
- Each fixture runs once, in its own container, with its own budget and clock.
- A fixture that changed since approval needs a fresh approval.
  Only the changed fixture is blocked; the others stay approved while they and their settings remain identical
  (Lavanya R's decision 6a, [notes/2026-12-19-answer-key-decisions.md](../notes/2026-12-19-answer-key-decisions.md)).
- Tests: [`tests/test_batch_gate.py`](../tests/test_batch_gate.py).
- **Used:** 2026-12-19, first dev screen (`80db0a4a`) refused in writing ([refused](../out/dev-2026-12-19/REFUSED.md)); `24a2fa2b` approved and run; 2026-12-20, `67187aee` (dev rerun) and `0d736e53` (held-out, run once) approved and run ([transcripts](../evidence/gate/)).
- The screen lists what Claude is sent when a step fails (output, nearby README lines, working directory, file names), so adding that flow on 2026-12-19 changed every fingerprint and needed new approvals.

## Gate 3: signal-list changes

Adding a phrase to a warning or network list changes verdicts, so each addition needs Lavanya R's
review and approval, recorded with the reason. Used once, 2026-12-19, after the controlled failure: three phrases approved
([decision](../notes/2026-12-19-recovery-and-d04-decisions.md), item 2), recorded in `ADDITIONS` in [`checker/signals.py`](../checker/signals.py).
Tuning was frozen on 2026-12-20 before the held-out run ([freeze](../notes/2026-12-20-path-rule-freeze-audit-predictions.md), item 2).

## What is not gated

- The step-listing call to Claude happens before Gate 1, because the gate needs the step list. It
  sends README text only and runs nothing.
- The baseline runs without a gate (see [action-surface map](action-surface-map.md)).
