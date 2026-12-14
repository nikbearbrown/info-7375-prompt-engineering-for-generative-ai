# SOURCES — Job-Search Agent 4

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-05

## Data

| What | Where from | When | Label |
|---|---|---|---|
| Day 1 input: `runs/replay-source/*.json` (not committed; hashes and byte counts in `manifest.json`) | the raw board responses my JS2 agent fetched (JS2 folder `runs/live/evidence/`) | fetched 2026-11-10 23:43 UTC | **replayed** |
| Day 2 input: `runs/day2-live-20261205/evidence/*.json` (not committed; sha256 in `trace-A.jsonl`, `trace-B.jsonl`) | public APIs: Greenhouse `pinterest`, `databricks`; Ashby `ramp`; Lever `palantir`, on the JS2 allow-list | 2026-12-05 23:08 UTC | **live** |
| Day 2 per-posting lookups (6) | Greenhouse `/v1/boards/databricks/jobs/{id}` | 2026-12-05 23:08:26–27 UTC | live |
| Premortem injection posting | **a fixture I wrote** for the test (`agent/premortem.py`) | 2026-12-05 | fixture, not from any board |
| `persona/resume.json` | fictional persona from JS1 | 2026-10 | fictional |

No real résumé, contact, tracker or transcript is in this folder. The agent never applies, emails, messages or logs in; it only sends GET requests to the allow-listed public endpoints.

## Code

| What | Origin |
|---|---|
| `agent/policy.py`, `agent/tools.py` and the rest of JS2's agent | my JS2 submission (GitHub `47bab91`) |
| `filter/filter-v4.json`, `agent/filter.py`, the MCP server, `audit/` | my JS3 submission (GitHub `daf23e6`, local `0c9ae9a`); used unchanged |
| `agent/store.py`, `checks.py`, `worker.py`, `commit.py`, `js4.py`, `prepare_replay.py`, `premortem.py`, `memdiff.py`; `tests/test_store.py`, `tests/test_checks.py` | new for JS4, written by Claude in this session |
| JS3's README, SOURCES and FRICTIONAL | kept as `JS3-README.md`, `JS3-SOURCES.md`, `JS3-FRICTIONAL.md` |

## The plan review

`review/review-claude-2026-12-05.md` is the unedited answer of **a separate Claude Code session** (Claude Code CLI 2.1.314, model claude-opus-5-5, no tools, the plan as its only input), run 2026-12-05 17:58 EST. The raw JSON result, with the session id and cost, is `review/review-raw.json`.

## What Claude contributed

The course allows Claude, and asks that its contribution be named. I used Claude Code (model claude-opus-5-5) for the whole assignment, on 2026-12-05.

**Claude did:**
- drafted PLAN v1 and, after the review, PLAN v2;
- proposed which review findings to accept, modify or reject (`review/RESPONSE.md`);
- wrote PREMORTEM §1–3 before the store code, and §4 after the triggers ran;
- wrote all new code and tests listed above, and ran every command;
- found the checker errors in R2 by reading the 14 failures, and the limits in R1, R3, R5 and R6;
- wrote the first drafts of EVIDENCE, WORKERS, the memory diff, README and FRICTIONAL.

**I did:**
- chose to continue from JS3, to have the plan reviewed by a separate Claude session, to fetch live for day 2, and to split the workers by board group;
- accepted Claude's proposed handling of the review findings, and chose finding 1 as the counterexample;
- ran the Claude login myself, for the review session;
- read and approved the documents, and signed (or withheld) the sign-off in README.

**What I am responsible for.** Every judgment in the sign-off is mine. Where I accepted Claude's proposal without changing it, the documents say so rather than presenting it as my own idea.
