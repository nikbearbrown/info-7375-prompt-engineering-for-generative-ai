# SOURCES — Job-Search Agent 5

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

## Data

| What | Where from | When | Label |
|---|---|---|---|
| Day-3 listings: Greenhouse `pinterest`, `databricks`; Ashby `ramp`; Lever `palantir` | public APIs on the allow-list; raw responses not committed, with their SHA-256 in `runs/day3-live-20261213/trace-*.jsonl` | 2026-12-13 20:47 UTC | **live** |
| Per-posting lookups (Greenhouse and Lever API endpoints) | the same public APIs; status code only | 2026-12-13 20:47–21:25 UTC | live |
| Memory v1, v2 (JS4) | my JS4 runs | 2026-11-10 (replayed), 2026-12-05 (live) | labelled per fact |
| `eval/eval-set.jsonl`: 12 real cases | chosen by me with Claude from today's run and JS4's 404 list | 2026-12-13 | real |
| `eval/eval-set.jsonl`: 5 `posting` cases | **fixtures written for this test** | 2026-12-13 | **FIXTURE** |
| `persona/resume.json` (Mira) | fictional persona from JS1 | 2026-10 | synthetic |

## Code

| What | Origin |
|---|---|
| JS2 policy and tools, JS3 filter v4 and MCP server, JS4 store, workers, checks and commit step | my earlier submissions (JS2 `47bab91`, JS3 `daf23e6`, JS4 `737cc90`); unchanged |
| `agent/gate.py`, `agent/evalset.py`, `agent/claimcheck.py`, `agent/linkcheck.py`, `runs/audit/verify_findings.py`, `tests/test_approval_gate.py` | new for JS5, written by Claude in this session |
| JS4's README, SOURCES and FRICTIONAL | kept as `JS4-README.md`, `JS4-SOURCES.md`, `JS4-FRICTIONAL.md` |

## The review

`review/js5-review-claude-2026-12-13.md` is the unedited answer of **a separate Claude Code session**:
- Claude Code CLI 2.1.314, model claude-opus-5-5;
- no tools;
- its only input was the prompt and documents listed in its header;
- run 2026-12-13 21:06:57 UTC.

The raw JSON, with session id and cost, is in `review/js5-review-raw.json`.

## Not used

- **Madison** and **the Reallocation Engine**: I had no verified résumé source in this project. Mira is fictional, and the agent writes no outreach.

## What Claude contributed

The course allows Claude and asks that its contribution be named. I used Claude Code (model claude-opus-5-5) for the whole assignment, on 2026-12-13.

**Claude did:**
- drafted APPROVAL.md and the FAILURE.md prediction, before the code;
- wrote all new code and tests, the evaluation set (including the fixtures) and the review sheet;
- extracted the key facts of the 10 proposed postings into a table, which was the main thing I reviewed;
- ran every command except my decision;
- found that JS4's "gone" count double-counts;
- tested the reviewer's findings on copies, and proposed a judgement for each;
- drafted REGISTER, EVAL, REPORT, CLAIMS, the packet, AUDIT-NOTE, DECISION (from my answers), README and FRICTIONAL.

**I did:**
- chose to continue from JS4, to fetch live, to use a Claude reviewer, and not to use Madison;
- reviewed the proposal and **refused it, running the command myself**, with my own reasons for items 1, 4 and 9;
- judged items 2, 3, 5, 6, 7, 8 and 10 acceptable (and later accepted that 6 and 8 were my error);
- judged the 26 findings, accepting Claude's proposals and deciding #11 and #13 from my own facts;
- chose which findings to fix now;
- decided **narrow**, and chose the transfer reflection;
- signed or withheld the sign-off.
