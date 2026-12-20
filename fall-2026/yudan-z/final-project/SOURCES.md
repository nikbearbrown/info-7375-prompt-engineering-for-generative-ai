# SOURCES — Final project

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-20

## Data

| What | Where from | When | Label |
|---|---|---|---|
| Listings: Greenhouse `pinterest`, `databricks`; Ashby `ramp`; Lever `palantir` | public job-board APIs on the allow-list (`config/allowlist.json`); raw responses not committed (`runs/*/evidence/` is git-ignored) | 2026-12-20 00:37 UTC (run 1) and the second run | **live** |
| Per-posting lookups | the same public APIs; status code only | same runs | live |
| `eval/labelled.jsonl`, 71 rows | **my own labels**: JS3's 61 (16 held out, fixed in JS3) and my JS5 verdicts on 10 items, reused | labelled 2026-11 and 2026-12-13 | real |
| `eval/real-js5-items.jsonl`: 2 postings | real JS5 items #1 and #9, text as fetched on 2026-12-13 | 2026-12-13 | real |
| `eval/final-fixtures.jsonl`, `fixtures/demo/`, `fixtures/controlled-failure/` (except the real #9 text) | **written for this project by Claude** | 2026-12-19 | **SYNTHETIC** |
| `persona/resume.json` (Mira) | fictional persona from JS1 | 2026-10 | synthetic |

No real résumé, contact, e-mail or transcript of mine is in the repo.

## Code

| What | Origin |
|---|---|
| JS2 policy and tools, JS3 filter v4 and MCP server, JS4 store and workers, JS5 gate, eval and link checks | my earlier submissions (JS2 `47bab91`, JS3 `daf23e6`, JS4 `737cc90`, JS5 `616b676`); unchanged except where the commit log says so |
| `agent/final.py`, `agent/rules5.py`, `agent/evalfinal.py`, `tests/test_final.py`, `runs/import_js5_rejections.py`, `runs/audit-final/verify_findings.py`, `demo_walkthrough.py` | new for the final, **written by Claude** in this session |
| Libraries | Python 3.14 standard library only; no third-party packages |
| JS3–JS5 documents | moved unchanged into `history/` |

## The review

`review/final-review-claude-2026-12-20.md` is the unedited answer of **a separate Claude Code session**:
- Claude Code CLI 2.1.314, model claude-opus-5-5, no tools;
- its only input was `review/final-review-prompt.txt`;
- started 2026-12-20 01:32:53 UTC; session e16f9fae; USD 0.76 (raw JSON in `review/final-review-raw.json`).

## What Claude contributed

The course allows Claude and asks that its contribution be named. I used Claude Code (model claude-opus-5-5) for the whole final project, on 2026-12-19 and 2026-12-20.

**Claude did**
- wrote all new code, tests, fixtures and the demo helper;
- drafted every document in `packet/`, EVAL-FINAL, README, STRANGER-RUN, DEMO, this file and FRICTIONAL;
- drafted every prediction in the audit note (none were mine);
- ran the live runs, the evaluation, the controlled failure and the separate review, and reproduced the findings;
- proposed fixes and the reading of each finding.

**I did**
- chose the project (continue the job-search agent) and chose to reuse my earlier labels;
- set my own passphrase; Claude never saw it;
- made every gate decision myself, in my own terminal: refused the live proposal and rejected item 9 ("U.S. person"); refused the controlled-failure proposal and rejected item 3;
- judged the review's findings ("按你的建议": I accepted Claude's reading of all 21);
- decided **narrow**, and what to hand over and what to keep practising;
- ran the clean-clone test and recorded the demo myself;
- chose to narrate the recording in on-screen text instead of by voice.

**Where Claude was wrong and was corrected**
- It first credited one prediction to me; corrected before the review (`da609cb`).
- The review found 7 real bugs in Claude's code that its own tests had passed (`09-audit-note.md`).
- Its first README command assumed a Desktop folder that does not exist on my machine (`STRANGER-RUN.md`).
- Its first demo helper showed my Windows user name on screen, and its second failed because it did not account for memory (`DEMO.md`).

I am responsible for what I submit.
