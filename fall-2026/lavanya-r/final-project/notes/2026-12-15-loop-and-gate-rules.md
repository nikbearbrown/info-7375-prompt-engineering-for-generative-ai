# Loop budget, stops and gate rules

**Lavanya R · written 2026-12-15, before the loop and the gate existed.**

Loop budget and stops

1. Limits per README run
   * 20 steps
   * 40 Claude calls, including retries
   * 10 minutes total, including Docker startup and retries
2. Stop early when the time or call budget runs out, the container becomes unusable, or no remaining step can run usefully. After a fail or blocked step, continue only with independent steps.
3. Invalid Claude reply
Retry once with the validation error. If the second reply also breaks the contract, mark the step blocked and record the validation failure. Continue with independent steps if the budget allows.

The gate

4. What the approver sees
The README version, exact commands and line numbers, execution order, dependencies, preflight findings, Docker image, permissions, network access, and run limits.
5. Approval choices
   * Approve starts the run using the reviewed instructions.
   * Refuse ends the run without executing commands.
   * Defer pauses the run until the approver decides.
6. Approval expiry
Approval applies to one run of the reviewed README and execution settings. If the README, commands, dependencies, Docker image, permissions, or limits change, approval becomes invalid and the gate must be shown again.

## Confirmations (Lavanya R, 2026-12-15, after the loop and gate were built)

All three are correct.

1. 40 calls includes step extraction and verdict judging, including retries. This means a run may reach the call limit before completing all 20 steps.
2. 10 minutes starts when the approver approves, including Docker startup. Review time is excluded.
3. Invalid step list twice means stop before the gate and report the validation failure. No commands run.
