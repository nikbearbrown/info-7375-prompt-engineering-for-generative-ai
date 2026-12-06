# 04 · Plan

**The run's plan, written before it ran, and what changed.**

The step-by-step run (S0–S11), its acyclic order, the evidence on each edge, its stop rules and its
budgets come from Job-Search Agent 4. That plan was reviewed, and one counterexample changed it:
[JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "a failed board's memory erased" --> .
This layer adds the steps after S11:

| Step | What | Evidence handed on |
|---|---|---|
| G1 evaluate | every posting → propose / refuse / defer / escalate | `gate-evaluation.json`: each posting's answer and its reasons |
| G2 propose | at most 10 items, with a fingerprint and a 72-hour expiry | `proposal.json`, whose fingerprint can be recomputed |
| G3 decide | **Smit** approves, refuses or defers | `approval.json`, holding his decision and the fingerprint he saw |
| G4 use | copy to `private/` only if the approval counts **now** | `use-log.jsonl`, recording every attempt |

The rules for G1–G4 were committed before the gate code: [APPROVAL.md](../APPROVAL.md) <!-- says: "written before any gate code exists" --> .
