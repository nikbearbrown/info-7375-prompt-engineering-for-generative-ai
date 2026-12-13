# SOURCES.md

Job-Search Agent 5. Deepak Kumaran T S, INFO 7375, fall 2026. Compiled by Claude Code (claude-opus-5-5) on 2026-12-13.

The "read by Deepak" column comes from my AskUserQuestion answer on 2026-12-13. I chose all four groups offered: "Course AI policy page, GitHub posting + Frictional pages, The JS5 brief on Canvas, Board API docs/responses" (chosen from options drafted by Claude Code). Endpoint behavior in this folder is only what was fetched and committed in this session.

## Assignment and course

| source | where | accessed | read by Deepak |
|---|---|---|---|
| Job-Search Agent 5 brief (Canvas) | copied into private/ASSIGNMENT.md; the full brief is also inside the published reviewer prompt, evidence/audit-review/prompt.md | 2026-12-13 | yes |
| Course AI policy | https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md (quoted in REGISTER.md, Data) | 2026-12-13 | yes |
| GitHub posting rules | https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/github-submission.md (quoted in REGISTER.md, Data) | 2026-12-13 | yes |
| Frictional page | https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/frictional.md (quoted in REGISTER.md, Data) | 2026-12-13 | yes |
| My JS2 and JS4 grades and TA feedback | pasted into this session; kept in private/ only (my decision: grades stay private) | 2026-12-13 | yes (my own) |

## Starting point (my earlier work)

| source | where | accessed |
|---|---|---|
| JS4 agent, personal repo commit 0791f57 | imported by `git archive`: 201 files (evidence/import/js4_import_0c.txt) and 38 files (evidence/import/js4_import_0d.txt), cmp identical | 2026-12-13 |
| JS2 GATE.md and POLICY.md at b2ac533; JS3 FILTER.md and AUDIT.md at 25da6f5; JS4 EVIDENCE.md at 0791f57 | linked by permalink from packet/ and REPORT.md; read with `git show` by scripts/link_check.py and scripts/claims_check.py | 2026-12-13 |

## Endpoints (public, GET only, allow-listed hosts, through jobwatch/tools.py and policy.check())

| endpoint | used by | accessed | evidence |
|---|---|---|---|
| https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true (list) | day-3 loop | 2026-12-13 | runs/20261213T205808Z/raw/greenhouse_stripe_attempt1.body |
| https://boards-api.greenhouse.io/v1/boards/stripe-js2-nonexistent/jobs?content=true (deliberate 404) | day-3 loop | 2026-12-13 | runs/20261213T205808Z/raw/greenhouse_stripe-js2-nonexistent_attempt1.body |
| https://api.eu.lever.co/v0/postings/lever?mode=json | day-3 loop | 2026-12-13 | runs/20261213T205808Z/raw/lever_lever_attempt1.body |
| https://api.lever.co/v0/postings/palantir?mode=json | day-3 loop | 2026-12-13 | runs/20261213T205808Z/raw/lever_palantir_attempt1.body |
| https://api.ashbyhq.com/posting-api/job-board/linear and https://api.ashbyhq.com/posting-api/job-board/notion | day-3 loop; notion again as the fresh lookup for one evaluation item | 2026-12-13 | runs/20261213T205808Z/raw/ashby_linear_attempt1.body, ashby_notion_attempt1.body; evaluation/day3-real/lookup-bodies/ |
| https://boards-api.greenhouse.io/v1/boards/stripe/jobs/{id} (per posting) | `lookup`, `gate --fresh`, `evaluate`, scripts/verdicts_demo.py | 2026-12-13 | proposals/20261213T205808Z-v1/lookup-bodies/, evaluation/day3-real/lookup-bodies/, evidence/phase4/verdicts_demo.json |
| https://api.lever.co/v0/postings/palantir/{id} (per posting) | same | 2026-12-13 | same |

The SEEDED closure in the controlled failure sent no request for its one item. Its 404 body is a real body captured by the evaluation run (CONTROLLED_FAILURE.md, Triggered).

## Model sessions (every Claude output in this folder carries its model and date)

| session | model | date | what it produced |
|---|---|---|---|
| Claude Code 2.1.346 (this session) | claude-opus-5-5 | 2026-12-13 | the code, tests, scripts and drafts named in README.md, Credits; the options in every AskUserQuestion |
| Audit reviewer: a fresh `claude -p` session, no tools, one turn | claude-opus-5-5 (`modelUsage` in evidence/audit-review/response.json) | 2026-12-13, started 21:19:09Z | evidence/audit-review/response.json and response.md |
| claude.ai chat that drafted the master prompt (private/CLAUDE_CODE_PROMPT.md) | not recorded | not recorded | the phase plan Claude Code followed |
