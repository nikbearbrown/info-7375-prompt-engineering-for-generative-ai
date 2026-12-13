# 4. Plan

JS5's plan was the brief's step order, with each judgment of mine committed before the code or run it is about.
The order actually followed (commits on branch `ashwin-t/js5-gate-register-run`, times ET, 2026-12-13 unless noted):

| Commit | Time | What | Whose words |
|---|---|---|---|
| `8c3f3c5a` | Dec 10 18:36 | copy JS4's agent | Claude Code |
| `07a2d4c9` | 13:56:03 | prediction for the first live run ([MY-WORDS.md](../MY-WORDS.md)) | Ashwin |
| `a2cd8fdd` | 13:56:51 | first JS5 live run (run started 13:56:41) | run by Ashwin |
| `e1e771bb` | 13:57:57 | [APPROVAL.md](../APPROVAL.md) A1–A6, before any gate code | Ashwin |
| `2f877e83` | 14:01:29 | G1–G4, blind evaluation labels ([eval/LABELS.md](../eval/LABELS.md)) | Ashwin |
| `15cf41ca` | 14:06:30 | [REGISTER.md](../REGISTER.md) and the failure prediction ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md)) | Ashwin |
| `86b0ce1c`, `c694e370`, `64b073ec` | 14:08:35 | gate, evaluation, trigger code | Claude Code (a subagent built gate and evaluation) |
| `16098aae` … `6c56ed2f` | 14:09–14:22 | the supervised run: show, approve, trigger, recovery, release | run by Ashwin; approvals in his words |
| `951b9e6c` | 14:24:28 | recovery review, evaluation findings, audit predictions | Ashwin |

The earlier, fuller plan with stop conditions and budgets is JS4's [PLAN.md](../../js4-plan-evidence-memory/PLAN.md)
(drafted by Claude Code; my own decisions are [MY-DECISIONS.md Part A](../../js4-plan-evidence-memory/MY-DECISIONS.md)).
JS5 keeps its budgets ([config/budgets.json](../config/budgets.json)).

**Honest note on timing.** The first live run ran before APPROVAL.md existed; that is allowed (a run approves
nothing), and its prediction was committed first. The gate code was built after APPROVAL.md and G1–G4.
