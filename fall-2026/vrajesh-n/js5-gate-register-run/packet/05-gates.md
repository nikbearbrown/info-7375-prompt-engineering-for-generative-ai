# 05 Gates

| Gate | Who or what clears it | What it checks | Where |
|---|---|---|---|
| Plan check (JS4 S0) | code | the plan is acyclic and its budgets equal the code's | `earlybird/plan.py` |
| Verifier (JS4 S10) | code; JS4 `verify.py` avoids importing the rule and claims modules | the summary and the memory candidate against the raw files | `earlybird/verify.py` |
| Hash-bound commit (JS4 S11) | code | the verdict is for exactly this summary and memory | `earlybird/agent.py` `commit_guard` |
| **Approval gate (JS5)** | **a name in `approvers.json` at a console, for a fingerprint** | approver, fingerprint, expiry (at most 24 h out), listings no older than 14 days, scope and day, pause, live recheck, record hash, record schema and decision | `gate/approval.py` |

Answers and precedence: REFUSED, then ESCALATED, then DEFERRED, then APPROVED.

Honest limits: the gate's re-read of each posting reuses `rule.judge` and `claims.label_claims`, the same code the proposal builder used, so it catches tampering and nondeterminism, not a bug in R1-R5. Only the live lookup of the board's own endpoint is an independent source. The approval is a hash-checked file, not a signature.

- [Approval predicate](../APPROVAL.md) | expect: "The approval predicate: when a yes counts"
- [The verifier, JS4](../../js4-plan-evidence-memory/earlybird/verify.py) | expect: "imports nothing"
- [Gate tests](../tests/test_gate.py) | expect: "test_an_escalation_beats_a_deferral"
