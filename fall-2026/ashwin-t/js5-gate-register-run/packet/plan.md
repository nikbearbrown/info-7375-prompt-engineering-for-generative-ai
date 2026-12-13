# 4. Plan

JS5's plan was the brief's step order, with each judgment of mine committed before the code or run it is about.
The order actually followed (commits on branch `ashwin-t/js5-gate-register-run`, times ET, 2026-12-13 unless noted).
"Run by Ashwin" means he typed the command in his own terminal. "Run by Claude Code at Ashwin's instruction" means
he gave the command and his statement in the chat and Claude Code executed it unchanged. "Run by Claude Code"
means Claude Code ran it as part of the build, without a command from him.

| Commit | Time | What | Who acted |
|---|---|---|---|
| `8c3f3c5a` | Dec 10 18:36 | copy JS4's agent | Claude Code |
| `07a2d4c9` | 13:56:03 | prediction for the first live run ([MY-WORDS.md](../MY-WORDS.md)) | Ashwin |
| `a2cd8fdd` | 13:56:51 | first JS5 live run (run started 13:56:41) | run by Ashwin |
| `e1e771bb` | 13:57:57 | [APPROVAL.md](../APPROVAL.md) A1–A6, before any gate code | Ashwin |
| `2f877e83` | 14:01:29 | G1–G4, blind evaluation labels ([eval/LABELS.md](../eval/LABELS.md)) | Ashwin |
| `15cf41ca` | 14:06:30 | [REGISTER.md](../REGISTER.md) and the failure prediction ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md)) | Ashwin |
| `86b0ce1c`, `c694e370`, `64b073ec` | 14:08:35 | gate, evaluation, trigger code | Claude Code (a subagent built gate and evaluation) |
| `16098aae` | 14:13:40 | gate show on the first run | run by Ashwin |
| `16098aae` | 14:13:40 | approval of `3236ffbc…` | Ashwin's statement; run by Claude Code at Ashwin's instruction |
| `16098aae` | 14:13:40 | SIMULATED 404 trigger | run by Ashwin |
| `f66d8859` | 14:14:15 | recovery live collection | run by Ashwin |
| `7ef88450` | 14:19:42 | fix: a missing run folder is "not yet", not a crash | Claude Code |
| `6c56ed2f` | 14:21:40 | gate show on the recovery run, and the live release | run by Ashwin |
| `6c56ed2f` | 14:21:40 | approval of `fc3984e4…` | Ashwin's statement; run by Claude Code at Ashwin's instruction |
| `951b9e6c` | 14:24:28 | recovery review, evaluation findings, audit predictions | Ashwin |
| `eb2510f9` | 14:25:44 | PLANTED change demo | run by Claude Code |
| `9c48b8ad`, `c3d13f2c` | 14:27–14:28 | claim check and the packet documents | Claude Code |
| `d310a140` | 14:28:51 | Claude review of the folder | started by Claude Code |
| `cfc5249f` | 14:30:43 | rulings on the 15 findings | Ashwin |
| `ce32c952` … `6eb66103`, `74949cfe` | 14:33–14:43 | fixes F1–F9, F13 | Claude Code (a subagent built F8/F13) |
| `c826b77c` | 14:48:35 | evaluation v2 | run by Claude Code |
| `07ababa0`, `4c7f6203` | 14:48–14:49 | REGISTER version 2, the R5 decision, Gap Account, transfer reflection | Ashwin |
| `6f7353a0`, `f9f30a13` | 14:51:22 | the R5 deferral code; evaluation v3 | Claude Code; run by Claude Code |
| `2f16d793` | 16:05:23 | the full test suite at `6fa98d85` (73 OK) | run by Ashwin; output saved by Claude Code |

The earlier, fuller plan with stop conditions and budgets is JS4's [PLAN.md](../../js4-plan-evidence-memory/PLAN.md)
(drafted by Claude Code; my own decisions are [MY-DECISIONS.md Part A](../../js4-plan-evidence-memory/MY-DECISIONS.md)).
JS5 keeps its budgets ([config/budgets.json](../config/budgets.json)).

**Honest note on timing.** The first live run ran before APPROVAL.md existed; that is allowed (a run approves
nothing), and its prediction was committed first. The gate code was built after APPROVAL.md and G1–G4.
