# plan — Job-Search Agent 5

_Index page compiled by Claude (2026-12-13); the linked documents are the content and their authors are named there._

JS5 reuses the JS4 plan: [JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) (steps §2, dependencies §3, stop conditions §5, budgets §8), copied unchanged as [../PLAN.md](../PLAN.md) because the JS4 run gate reads it. The plan invokes the gates in [gates.md](gates.md).

**JS5 steps as they happened** (from `git log`, ET):

| When | Commit | Step |
|---|---|---|
| 2026-12-10 17:43 | 130e959 | start from JS4 at 391432db, 210 tests pass |
| 2026-12-11 18:02 | 73d98d3 | suite made self-contained |
| 2026-12-13 15:19 | 7f3c8d3 | APPROVAL.md committed before any gate code |
| 2026-12-13 15:21 | 4c24a5b, 953a750, d8ce1b6 | gate, eval runner, claim/link checkers |
| 2026-12-13 15:22 | 84f3a0c | live day and today's proposal |
| 2026-12-13 15:33 | 46734a4 | REGISTER.md |
| 2026-12-13 15:33 | 94ae3bb | evaluation set committed before running it |
| 2026-12-13 15:42 | 581b8d7 | evaluation set run |
| 2026-12-13 15:56 | 5e4441f | controlled-failure prediction committed before the trigger |
| 2026-12-13 15:57 | e878f95 | trigger (seeded) |
| 2026-12-13 16:12 | 94464a9, dc0197d | hand check recorded; recovery |
