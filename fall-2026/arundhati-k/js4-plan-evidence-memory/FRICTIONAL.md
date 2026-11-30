# FRICTIONAL — Job-Search Agent 4 (honest log)

Entries are dated, written on the day, in my own words. Claude Code wrote only these prompts.
For each entry: what I tried · what happened · what I changed · pointer (file + commit).

*Entries below typed by me in chat on 2026-11-30 and copied here unedited.*

## 2026-11-30

### Early planning commit

I made an initial commit (`faa534ed`) while some sections of PLAN.md and PREMORTEM.md were still blank. This was too early to count as the completed planning gate. I kept the commit in the history rather than rewriting it, so the sequence of my work remains visible.

### Review changed my plan

Claude's review identified two important failure cases: a failed Notion board being counted as 174 removed postings, and 155 previously known postings being incorrectly labelled as new after the board recovered.

I ran both reproduction checks myself. The current code reported zero removals and marked Notion as incomplete in R1. In R2, it reported a gap and classified the 155 postings as returning after an unverified gap instead of new. I updated the plan to make the last successful snapshot the comparison point after a board failure.

The review also raised limited liveness-check coverage and the need to document budget changes. I added the budget change rule and recorded the liveness coverage as a limitation to monitor.

### Planning gate commit

After completing the review response, counterexample, and premortem predictions, I committed PLAN.md and PREMORTEM.md together as `e399cdc9`. This keeps the planning and prediction evidence ahead of the implementation and real test results.

---

## Prompts still open (written by Claude Code, 2026-11-26)

## Entry 1 — writing PLAN.md (date, commit)
- What was hardest to make into a testable edge condition?
- Did the review find a counterexample? What line did it change?

## Entry 2 — the premortem (date, commit)
- What did I predict would break? What actually happened when I triggered it?

## Entry 3 — the two-day diff / "fresh is not true" (date, commit)
- Which posting did memory call live that was gone? How did I confirm it?

## Entry 4 — the independence decision (date, commit)
- Which check did I decide is *not* independent, and why?
