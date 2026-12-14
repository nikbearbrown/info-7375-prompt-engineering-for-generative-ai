# 5. Gates

| gate | from | evidence |
|---|---|---|
| permission policy (hosts, paths, methods) | JS2 | [19 predicted boundary cases](../../js2-loop-tools-diff/POLICY.md) <!--says: Boundary-test table--> |
| filter (role word + topic + US) | JS3 | [filter-v1.2](../../js3-filter-tool-score/FILTER.md) <!--says: filter-v1.2--> |
| summary must equal the trace; compare-and-swap memory | JS4 | [evidence matrix](../../js4-plan-evidence-memory/EVIDENCE.md) <!--says: fails differently--> |
| **human approval, bound to a fingerprint, 48 h, scope, fresh liveness** | JS5 | [APPROVAL.md](../APPROVAL.md) <!--says: recomputed now, not copied from the proposal file-->; real approval and demo in `../runs/20261214T002429Z/gate-demo.json` |

**Who cleared which gate:**
- **APPROVAL.md** and **REGISTER.md**: Aditya, in chat on 2026-12-13.
- **The shortlist** (5 approve, 1 defer): Aditya, in chat at 19:28 EST, recorded verbatim in `approvals/db4f1202….json`.
- **The act step:** `gate.verify`, against a fresh listing at 19:28.
