# SOURCES.md

## What I started from

- **My JS3,** `../js3-filter-tool-score/`, submitted at `879f70e` and copied unchanged as `32c2de8`. It in turn credits:
  - JS2;
  - the Reallocation Engine's greenhouse-watch scorer and the fictional persona Priya Nair;
  - the instructor's Lectern, for the audit format.
- **The assignment:** INFO 7375 "Job-Search Agent 4 — The Plan, the Evidence, and the Memory" (`assignments/` in the course repo).

## Data

- **Live:** public job boards, read-only, no login, on the JS2 allow-list.
  - Greenhouse: `boards-api.greenhouse.io/v1/boards/anthropic/jobs` and, for liveness, `…/jobs/{id}`;
  - Ashby: `api.ashbyhq.com/posting-api/job-board/{notion, perplexity}`.
- **Day 1:** a REPLAY of the saved Nov 20, 2026 live response.
- **Day 2:** live, Dec 6, 2026.
- **SEEDED:** the injection fixture from JS3, and the copies made for the premortem.

## Software

Python 3.12.9 (standard library) and pytest 8.3.3. Claude Code 2.1.330 (`claude -p`, model `claude-sonnet-5-5`), with no API key.

## What Hemanth decided

- **Proceed, with my defaults:** "today is the due date, work on js4 please". The plan's content, the claims (Q1 = a), the budgets, the workers and the premortem are therefore **Claude's recommended defaults, accepted by delegation**.
- **The review:** "agree", after checking each of the 7 criticisms against Claude's verdict and proposed fix.
- **The sign-off** (README).

## What Claude contributed (Claude Code, Opus 5.5, Dec 2 and Dec 6, 2026)

- **Drafts:** PLAN.md v1 and v2, PREMORTEM.md, and every document.
- **Code and tests:** all of it, in `js4/` and `tests/test_js4.py`.
- **Runs:** day 1, day 2, the planted error, the premortem trigger and the injection test.
- **The review step:** a separate fresh `claude -p` session wrote the plan review. Claude Code (this session) then assessed each criticism before Hemanth verified them.
