# SOURCES — Job-Search Agent 4

## What I started from

- **My Job-Search Agent 3** (`../js3-filter-tool-score/`, commit `4eeb811c`): `policy.py`, `text.py`,
  `filter.py` and `FILTER.md` v1.0 copied unchanged except the package name; `fetch.py` with a new
  User-Agent; the board parsers from `js3/collect.py`; the `claude -p` calling pattern. JS3's raw
  responses of 2026-11-26 16:27 UTC are the input of the seeded day 1.
- **My Job-Search Agent 1** (`../js1-contract-and-watch/`): the fictional persona Priya Nair.
- **Not used:** Reallocation Engine code, Lectern code, classmates' JS4 folders.

## Public endpoints (no login, GET only)

- `https://boards-api.greenhouse.io/v1/boards/{anthropic,figma}/jobs?content=true` and the per-job
  endpoint `https://boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>`
- `https://api.ashbyhq.com/posting-api/job-board/openai`

Live GETs on 2026-12-09: day 2 (3 board GETs + 33 per-job GETs) and the three premortem runs (each
up to 3 board GETs; the simulated-failure watcher made none; per-job GETs for the other watcher).
I did not read each company's site terms beyond the APIs being published for job boards.

## Claude responses in this folder (all real, 2026-12-09, saved raw with UTC start times)

| file | calls | what |
|---|---|---|
| `review/claude-review-plan-v0.1.json` | 1 | plan review (03:18:42) |
| `review/attempt1-failed-auth-2026-12-09T030109Z.json` | 1 | failed attempt (login expired) |
| `out/runs/*day2-live/W*/claims.jsonl` | 10 | claim reads |
| `out/runs/*day2-live/claude_summary.json` | 1 | run summary |
| `out/injection/*.json` | 1 | injection test on a SEEDED posting |

## What Claude Code contributed (desktop app, Claude Opus 5.5, 2026-12-09)

| Part | Claude Code | Me (Saloni) |
|---|---|---|
| Setup | created the branch from my JS3 branch | asked for JS4 to be completed and submitted |
| PLAN.md | drafted v0.1 and v0.2; ran the review; checked each criticism against the code and saved data | _confirm each review row (PLAN §8)_ |
| Code, tests, runs | wrote all of it and ran every run in README "What ran" | — |
| Later findings C9–C11 | found by reading day-2 output; changed the checks; re-checked saved replies | _accept or reject_ |
| EVIDENCE / MEMORY / PREMORTEM | drafted from the run files | _decide which checks count as independent_ |
| FRICTIONAL.md | Part B timeline | Part A |
| SIGNOFF.md | draft, marked withheld | _edit, then sign or withhold_ |
