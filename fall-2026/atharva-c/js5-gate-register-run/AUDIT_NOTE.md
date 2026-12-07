# AUDIT_NOTE.md — predicted findings, the review, my rulings, the Gap Account

## 1. Predicted findings (committed before the reviewer saw anything)

*Drafted by Claude on 2026-12-07 for me to confirm; committed before the review was run. If a predicted finding is not raised, that is recorded too.*

| # | I predict the reviewer will find | Why I expect it |
| :--- | :--- | :--- |
| A | **One author everywhere.** Claude wrote the generator, the verifier, the gate, the tests and the evaluation runner, so "independent check" means a different code path, not a different author | Same as JS4's driver's-seat note |
| B | **The approver is not authenticated.** Anyone at the keyboard can type `--approver atharva` | `agent/approve.py` says so itself |
| C | **The rules moved after the trigger.** Gate v1.1 (P8, P9) and verify v1.4 were changed after the run they judge | Logged, but a reviewer may see it as goalpost-moving |
| D | **The recheck shares the parser it checks.** A change in a field `postings.py` does not read (Lever `allLocations`, `workplaceType`, the application form) changes neither hash | JS4 SIGNOFF Not checked #8 |
| E | **Thin numbers.** The 24-hour expiry and the 8-item budget are argued, not measured | APPROVAL.md says "a guess I can defend" |
| F | **The evaluation set is weaker than it looks.** Its categories were assigned by a rule, and its 5 dead rows were all dropped by the filter before liveness mattered | APPROVAL.md results |

---

## 2. The review

*Added after the review was run.*
