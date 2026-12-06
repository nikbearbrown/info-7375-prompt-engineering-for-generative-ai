# SOURCES — Job-Search Agent 4

## What I built on

| Source | What I used | Checked |
|---|---|---|
| My JS3 folder, `../js3-filter-tool-score` (at `f06442e`) | `agent/`, `tests/`, `config/`, `FILTER.md` v1.1, `GATE.md`, `persona/`, `score/prompts/score-v2.md`, `score/context/`, `mcp/`, `prompts/`, and the live run `runs/2026-11-24T220432Z-live` with `CORPUS.sha256`, copied unchanged (`4484358`) | JS3's 150 tests pass here; the replayed raw files match `CORPUS.sha256` |
| Instructor's collector, Lectern (`fall-2026/nik-bear-brown/lectern/sources.json`) | via JS2: the board endpoint patterns | live, 2026-12-06 |
| Greenhouse Job Board API, "Retrieve a job" (docs.greenhouse.io/job-board.html, redirected from developers.greenhouse.io) | the per-posting URL for C1b | read 2026-12-06 by a Claude web-fetch subagent; used live (10 GETs) |
| Lever Postings API README (github.com/lever/postings-api), "Get a specific job posting" | the per-posting URL for C1b | read 2026-12-06 (same); used live |
| Ashby Public Job Posting API (developers.ashbyhq.com/docs/public-job-posting-api, page updated 2026-10-23) | that only the whole-board endpoint is documented, so there is no C1b for Ashby | read 2026-12-06 (same) |
| Claude Code CLI 2.1.312 `--help` | the flags in PLAN.md §2, including why `--bare` was not used | read 2026-12-06 |
| Course brief, Job-Search Agent 4 (Canvas) | the requirements | — |

The Reallocation Engine was not used. Classmates' JS4 folders were not read.

## What Claude contributed

**Tools:**
- **Claude Code** in the Claude desktop app, model Claude Opus 5.5 (`claude-opus-5-5`), one session on 2026-12-06.
- **Subagents of that session:**
  - the PLAN.md reviewer, given only the plan (`review/review-v0.md`);
  - a web-fetch subagent that read the three API pages.
- **Claude as a component**, through `claude -p` with my NEU claude.ai login, every reply saved verbatim with its start time:
  - worker B: 12 judgments and 1 gate probe (`out/judge/`);
  - the claims generator: 1 call and 1 gate probe (`out/claims/`);
  - the injection demo: 1 call (`out/injection/reply.json`).

| Part | Claude | Me |
|---|---|---|
| PLAN.md | drafted v0 and v1, and the §9 decision table | chose the second worker (the Claude judge); decided on every review point (accepted Claude's recommendations, W10 partly rejected); chose CE1 as the counterexample |
| The review | the subagent wrote it; Claude summarized each point with a recommendation and how to check it | accepted the recommendations; confirmed W1/CE1 from my own terminal (it happened to me) |
| PREMORTEM.md | offered three ideas; wrote the trigger design and expected results | picked "lost update" |
| CLI login | diagnosed that my `.zshrc` key (26 characters) was not a real key and was hiding the expired login | ran `claude auth login` in my own Terminal |
| All code and tests | wrote all of it; found its own equation bug when the first day-1 run stopped | — |
| Runs | ran every command and every Claude call | — |
| Findings | the 284 absences, the 3 possible reposts, the footer deciding A's keep, and the gap in the quote check under injection | — |
| Documents | first drafts of README, EVIDENCE, MEMORY, SOURCES and FRICTIONAL, including a draft of my "In my own words" answers from my chat messages | three hand checks in my browser; edited the "In my own words" draft (cut three sentences, reworded one); the sign-off decision |

## What I accepted, modified or rejected from Claude

- **Accepted:** 12 of the 13 review points as recommended; Claude's premortem wording; every design choice in the code.
- **Partly rejected:** review point W10's "test that only Lavanya edits budgets". I agreed with Claude that no file test can show who edited a file, so the plan states the limit instead.
- **Modified:** Claude's draft of my FRICTIONAL "In my own words" answers. I removed the CE1 link from #1, changed "sentence starters" to "some pointers" in #2, and removed two "would do differently" items from #4.
