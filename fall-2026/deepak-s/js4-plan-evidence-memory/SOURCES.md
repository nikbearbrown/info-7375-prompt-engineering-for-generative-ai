# SOURCES.md

Job-Search Agent 4. Deepak Kumaran T S, INFO 7375, fall 2026. Compiled by Claude Code
(claude-opus-5-5) on 2026-12-06. The "Read by Deepak" column is Deepak's answer to
AskUserQuestion decision 72 (chosen from options drafted by Claude Code). Neither Deepak nor Claude
Code read a documentation page for JS4 (decision 74). Endpoint behaviour in these files is only what
was captured or fetched in this session.

## Assignment and course

| source | where | accessed | read by Deepak |
|---|---|---|---|
| Job-Search Agent 4 brief (Canvas) | copied into private/ASSIGNMENT.md (not published) | 2026-12-06 | yes |
| Course text, Chapters 10–12 (planning, tool use and verification, memory and multiple agents) | course materials | before 2026-12-06 | yes |
| Due date moved to 2026-12-06, 11:59 pm ET | Deepak's answer (decision 5) | 2026-12-06 | (his own information) |

## Starting point (my earlier work)

| source | where | accessed | read by Deepak |
|---|---|---|---|
| JS3 agent, personal repo commit 25da6f5 | imported by `git archive` (commits e339ff6 with 150 files and 9e9085d with 2 data files; every blob identical to 25da6f5) | 2026-12-06 | not asked for JS4 |
| Day-1 run runs/20261125T200226Z and data/postings-20261125T200226Z.jsonl | a real fetch from 2026-11-25, imported from 25da6f5 | 2026-12-06 | not asked for JS4 |

## Endpoints (public, GET only, allow-listed hosts)

| endpoint | used by | accessed | evidence | read by Deepak |
|---|---|---|---|---|
| https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true (list) | the day-2 loop (S2) | 2026-12-06 | runs/20261206T190004Z/raw/greenhouse_stripe_attempt1.body | not read by Deepak |
| https://boards-api.greenhouse.io/v1/boards/stripe-js2-nonexistent/jobs?content=true (deliberate 404) | S2 | 2026-12-06 | runs/20261206T190004Z/raw/greenhouse_stripe-js2-nonexistent_attempt1.body | not read by Deepak |
| https://api.eu.lever.co/v0/postings/lever?mode=json | S2 | 2026-12-06 | runs/20261206T190004Z/raw/lever_lever_attempt1.body | not read by Deepak |
| https://api.lever.co/v0/postings/palantir?mode=json | S2 | 2026-12-06 | runs/20261206T190004Z/raw/lever_palantir_attempt1.body | not read by Deepak |
| https://api.ashbyhq.com/posting-api/job-board/linear and https://api.ashbyhq.com/posting-api/job-board/notion | S2 | 2026-12-06 | runs/20261206T190004Z/raw/ashby_linear_attempt1.body, ashby_notion_attempt1.body | not read by Deepak |
| https://boards-api.greenhouse.io/v1/boards/stripe/jobs/{id} (per posting) | the manual capture (3 GETs) and S5 (3 GETs) | 2026-12-06 | evidence/manual-capture/20261206T174236Z/ (01, 02, 06); runs/20261206T190004Z/js4/trace.jsonl | the manual capture: yes; the S5 trace lines: not read by Deepak |
| https://api.lever.co/v0/postings/palantir/{id} (per posting) | the manual capture (3 GETs) and S5 (3 GETs) | 2026-12-06 | evidence/manual-capture/20261206T174236Z/ (03, 04, 07); runs/20261206T190004Z/js4/trace.jsonl | the manual capture: yes; the S5 trace lines: not read by Deepak |
| https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=true | the manual capture (1 GET) | 2026-12-06 | evidence/manual-capture/20261206T174236Z/05-ashby-linear-list-comp.body | yes |

## Model sessions (every Claude output in this folder carries its model and date)

| session | model | date | what it produced | read by Deepak |
|---|---|---|---|---|
| Claude Code 2.1.337 (this session) | claude-opus-5-5 | 2026-12-06 | the code, tests, scripts and documents named in README "Credits"; the drafted options in every AskUserQuestion | the AskUserQuestion options, yes |
| Plan reviewer, round 1: a fresh `claude -p` session, no tools | claude-opus-5-5 (`modelUsage` in the raw response) | 2026-12-06, 18:01:13Z–18:02:17Z | evidence/plan-review/round1/response.json and response.txt | not read in full by Deepak; each criticism reached him summarized in AskUserQuestion |
| Plan reviewer, round 2: the same setup | claude-opus-5-5 | 2026-12-06, 18:20:46Z–18:22:31Z | evidence/plan-review/round2/response.json and response.txt | not read in full by Deepak; each criticism reached him summarized in AskUserQuestion |
| claude.ai chat that drafted the master prompt (private/CLAUDE_CODE_PROMPT.md) | not recorded (decision 73) | not recorded | the phase plan Claude Code followed | he pasted it into this session; whether he read it in full was not asked |

## Python standard library
The memory and notes lock uses `fcntl.flock` (jobwatch/tools.py `locked`). Claude Code wrote it from
its training knowledge of the Python standard library. No documentation page was fetched.
