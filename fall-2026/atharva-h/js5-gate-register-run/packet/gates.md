# 5. Gates

**The approval gate (JS5)** is the main one: [APPROVAL.md](../APPROVAL.md) — says: "The approval predicate"
- **It's bound to a fingerprint, an expiry, and a scope:** [APPROVAL.md](../APPROVAL.md) — says: "The fingerprint"
- **It refuses and defers, and never approves:** [eval/FINDINGS.md](../eval/FINDINGS.md) — says: "Gate refused"
- **It was tested against a set built to embarrass it,** and it was fooled on role fit four times: [eval/FINDINGS.md](../eval/FINDINGS.md) — says: "The four misses are role fit, which the gate doesn't judge"
- **A forged approval was caught and the check fixed:** [FAILURE.md](../FAILURE.md) — says: "Atharva's review decision (2026-12-08, verbatim): accepted."

**The gates before it, still in force:**

| Gate | From | Link |
|---|---|---|
| The permission policy: hosts, methods, and paths | JS2 | [JS2 PERMISSIONS.md](../../js2-loop-tools-diff/PERMISSIONS.md) — says: "Every network request, read, write, and delete goes through it" |
| Board identity: the board's own name must match the employer | JS2 | [JS2 WRONG_ANSWER.md](../../js2-loop-tools-diff/WRONG_ANSWER.md) — says: "The independent check" |
| The filter's reject rules, and the evidence rules | JS3 | [JS3 FILTER.md](../../js3-filter-tool-score/FILTER.md) — says: "Evidence rules" |
| The evidence checks, C1 and C3 | JS4 | [JS4 EVIDENCE.md](../../js4-plan-evidence-memory/EVIDENCE.md) — says: "How independent are these checks?" |

**Who cleared which gate:** that goes in the sign-off (`SIGNOFF.md`, not written yet).
