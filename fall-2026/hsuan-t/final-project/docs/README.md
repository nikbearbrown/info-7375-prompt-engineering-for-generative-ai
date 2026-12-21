# The packet

The ten documents the brief asks for, in evidence-chain order, plus the sign-off and the driver's
seat. Each link in these files is a claim; `scripts/check_links.py` checks that each target exists,
and Claude opened each target and read it on 2026-12-20 (log: `evidence/f11-check-links.txt`).

| # | Document | What it holds |
|---|---|---|
| 1 | [01-brief.md](01-brief.md) | need, owner, who is affected, success, not for, inappropriate when, must-never |
| 2 | [02-data-boundary.md](02-data-boundary.md) | every source and file, labeled; retention and deletion; others' data; site terms |
| 3 | [03-action-surface-map.md](03-action-surface-map.md) | what it can read, write and send, and the authority each needs; pause |
| 4 | [04-plan.md](04-plan.md) | steps, dependencies, evidence on each edge, stop and refusal paths |
| 5 | [05-gates.md](05-gates.md) | each human approval, what the approver saw, Cleared by |
| 6 | [06-premortem.md](06-premortem.md) | the predicted failure, written before the trigger |
| 7 | [07-evidence.md](07-evidence.md) | commands and results: code inspection, fixture output, model output, human observation |
| 8 | [08-artifact.md](08-artifact.md) | the working system and how to run it |
| 9 | [09-audit-note.md](09-audit-note.md) | predictions, reviewer findings (Isaac judges), failed cases, Gap Account |
| 10 | [10-transfer-reflection.md](10-transfer-reflection.md) | hand to an agent / keep practicing; ship, narrow, defer or stop (Isaac) |
| — | [SIGN-OFF.md](SIGN-OFF.md) | checked, how, not checked, not claimed, signed or withheld (Isaac) |
| — | [DRIVERS-SEAT.md](DRIVERS-SEAT.md) | what Claude did, what Isaac did, why that part stays his |

Supporting files: [GATE.md](../GATE.md), [EVAL_REPORT.md](../EVAL_REPORT.md),
[failure/PREMORTEM.md](../failure/PREMORTEM.md), [failure/RECOVERY_REVIEW.md](../failure/RECOVERY_REVIEW.md),
[audit/PREDICTIONS.md](../audit/PREDICTIONS.md), [audit/reviewer-raw.txt](../audit/reviewer-raw.txt),
[labels/LABELING_RULE.md](../labels/LABELING_RULE.md).

**Labels used in all of these:** SEEDED = made-up data; PLANTED = a corruption added on purpose;
LIVE = real boards. Past tense is used only for what ran.
