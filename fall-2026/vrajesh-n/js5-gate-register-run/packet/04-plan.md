# 04 Plan

The plan for the run itself is JS4's PLAN.md (steps S0 to S12, acyclic, evidence on each edge, stop paths, budgets). JS5 adds one stage after the shortlist exists: **propose, fingerprint, recheck, approve, decide**. The stage is specified in APPROVAL.md before any gate code was written (`e97c862c`) and was built test-first (`review/1-red-before-code.txt`).

1. `gate propose` builds the proposal and its fingerprint from a saved listing day.
2. The gate re-reads every item from its source file (hash, id, title, verdict, labels, url, quotes).
3. The gate asks each posting's own endpoint whether it is live.
4. A person approves at a terminal, for that fingerprint.
5. `gate decide` answers APPROVED, REFUSED, DEFERRED or ESCALATED.

- [JS4 plan, v2 with its machine-readable plan block](../../js4-plan-evidence-memory/PLAN.md) | expect: "json plan"
- [JS5 APPROVAL.md, written first](../APPROVAL.md) | expect: "written 2026-12-06, before any gate code"
- [Red before code](../review/1-red-before-code.txt) | expect: "No module named 'gate'"
