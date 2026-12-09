# FRICTIONAL — Job-Search Agent 4

## Part A — my entries (Saloni, in my own words)

> _To write. Prompts, not text: which review criticism you checked yourself and whether you agree;
> what you think of C9 (the "independent" isRemote check being wrong); which checks you count as
> independent and why; what is still unresolved. Give each entry an "Evidence:" line with a commit,
> file or test._

## Part B — timeline (drafted by Claude Code from git and the run files)

All times 2026-12-09 UTC.

| UTC | What | Evidence |
|---|---|---|
| 02:59 | Branch `saloni-m/js4-plan-evidence-memory` from my pushed JS3 branch. PLAN.md v0.1 written and committed before any JS4 code. | `da091f76` |
| 03:01 | First review attempt failed: the Claude CLI login had expired. Kept, not deleted. Code and tests were written while waiting — after the plan, but **before** the review, so some code had to change after it. | `review/attempt1-*`, `235a8e33` |
| ~03:10 | Saloni's first login attempt in the terminal failed (`claude` resolved to something not executable); a second tab with the full path worked. | session |
| 03:18 | Review: 8 criticisms. Claude Code checked them against the code and JS3's saved data; 6 adopted, 2 partly. The truncated-200 counterexample (item 4) changed the plan and the premortem. Tests were written in the same session as the code, not before. | PLAN §8–9, `0e9ea4be` |
| 03:23 | Day 1 (seeded) and day 2 (live). A stale write happened without being staged. | `out/runs/`, `334ceb6a` |
| after 03:24 | Reading day-2 output: the Ashby `isRemote` field I had picked as the independent check contradicted the posting's own `workplaceType` and text; Claude was right. Also a too-narrow office term, and one reply with trailing text. Logged as C9–C11 after the run, not written into the plan as if known. Saved replies re-checked offline; originals kept. | PLAN §9, `verified-recheck.jsonl` |
| 03:26 | Premortem triggered three ways (simulated), after committing the day-2 results so the order is visible in git. | `out/runs/*premortem*` |
| 03:27 | Injection test (SEEDED posting). Claude pointed out a real prompt defect: `claims_v1.md` says "five things" and lists four. Not fixed: live and new are produced by code, but the prompt text is wrong. | `out/injection/` |

### Unresolved (drafted by Claude Code; Saloni to confirm)

- Each Claude reading ran once; run-to-run variation is unmeasured.
- Ashby liveness has no independent check.
- The merge rule lets a weaker source replace a stronger one with the same value (MEMORY.md §5).
- Pay in non-dollar currencies is not checked.
- No hand-labelled set of real postings checks the claim checks themselves.
