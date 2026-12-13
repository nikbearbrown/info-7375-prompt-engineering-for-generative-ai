# 05 Gates

| Gate | Who or what clears it | What it checks | Where |
|---|---|---|---|
| Plan check (JS4 S0) | code | the plan is acyclic and its budgets equal the code's | `earlybird/plan.py` |
| Independent verifier (JS4 S10) | code, a separate path from the generator | the summary and the memory candidate against the raw files | `earlybird/verify.py` |
| Hash-bound commit (JS4 S11) | code | the verdict is for exactly this summary and memory | `earlybird/agent.py` `commit_guard` |
| **Approval gate (JS5)** | **a person, for a fingerprint** | approver, fingerprint, expiry, scope, pause, live recheck | `gate/approval.py` |

Answers and precedence: REFUSED, then ESCALATED, then DEFERRED, then APPROVED.

- [Approval predicate](../APPROVAL.md) | expect: "The approval predicate: when a yes counts"
- [The verifier, JS4](../../js4-plan-evidence-memory/earlybird/verify.py) | expect: "imports nothing"
- [Gate tests](../tests/test_gate.py) | expect: "test_precedence_a_dead_posting_beats_a_deferral"
