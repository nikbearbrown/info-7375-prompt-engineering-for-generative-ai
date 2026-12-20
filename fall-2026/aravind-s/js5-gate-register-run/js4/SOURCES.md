# Sources (JS4)

*Moved here from the repo root on 2026-12-09, when JS5's SOURCES took its place; links adjusted, text unchanged.*

JS3's sources are in [js3/SOURCES.md](../js3/SOURCES.md), JS2's in [js2/SOURCES.md](../js2/SOURCES.md) and JS1's in
[js1/SOURCES.md](../js1/SOURCES.md); what they list still applies to the code JS4 builds on.

**AI use:** I built JS4 with Claude Code as my AI coding agent, including a fresh read-only review of my plan and the
organizing of my rough notes; the decisions, approvals, independence calls, premortem prediction, my test's expected
results and the sign-off are mine.

## What JS4 started from

My own JS3 agent, final commit `06fe1f7` (2026-11-24): JS2's loop and GATE.md, FILTER.md v1.1, the memory the earlier
runs left in `state/` and the saved answers of 2026-11-20. No code from Lectern or the Reallocation Engine.

## What was read or used

- The JS4 brief, "The Plan, the Evidence, and the Memory" (INFO 7375, Fall 2026).
- The course's Frictional guide, for FRICTIONAL.md ("AI can organize your notes; you must supply the actual
  experience").
- Three public job-board APIs, read without a login, through the readers JS2's loop already had:
  `https://api.ashbyhq.com/posting-api/job-board/openai`,
  `https://boards-api.greenhouse.io/v1/boards/verkada/jobs?content=true` (and the made-up board
  `no-such-board-js2-test`, which answers HTTP 404 on purpose) and
  `https://api.lever.co/v0/postings/palantir?mode=json`.
- Python's standard library only (3.12.14, and macOS's own 3.9.6 for the tests), and git.
