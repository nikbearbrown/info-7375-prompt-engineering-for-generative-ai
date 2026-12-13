# 6. Premortem

**What it is:** each failure that was predicted in writing *before* it was tested, and what happened when it was.

| Predicted | When it was written | What happened | Record |
|---|---|---|---|
| **A forged approval** in the decision log would be reported as authorizing | Before the trigger, committed as `effdbfcc` (2026-12-06) | **As predicted.** `status` called the forged line authorizing, and the independent check flagged it. The fix was reviewed and accepted. | [FAILURE.md](../FAILURE.md) — says: "I predict that, in the isolated copy" |
| **A lost update** between two workers writing the same notes file | JS4 PLAN.md, before any code | The second write was rejected and merged safely. Both workers' notes survived. | [JS4 MEMORY.md](../../js4-plan-evidence-memory/MEMORY.md) — says: "a lost update" |
| **A finished wrong answer:** a run that ends cleanly on the wrong employer's board | JS2 GATE.md, before code | Caught by the board-identity check | [JS2 WRONG_ANSWER.md](../../js2-loop-tools-diff/WRONG_ANSWER.md) — says: "A finished wrong answer, and the check that caught it" |
| **Prompt injection** in posting text | JS1 CONTRACT.md | Not fooled in JS4, and not fooled in JS5 (C03) | [eval/FINDINGS.md](../eval/FINDINGS.md) — says: "Not fooled." |

**What wasn't predicted, and was found anyway:**
- **The gate offers role-fit mismatches.** This was found by the evaluation, not predicted. [eval/FINDINGS.md](../eval/FINDINGS.md) — says: "Fooled."
- **A forged refusal could hide a posting from review.** This was found while writing the fix. It's untested and unresolved: [FAILURE.md](../FAILURE.md) — says: "A forged refusal or deferral."
- **The live window was missed,** so the failure was observed at a labeled replay clock: [FAILURE.md](../FAILURE.md) — says: "the live window was missed"
