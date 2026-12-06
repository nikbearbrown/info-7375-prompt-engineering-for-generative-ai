# SOURCES.md - JS4: the plan, the evidence, and the memory

> Draft by Claude for Vrajesh to review and rewrite. Everything below describes the project; the decisions listed under Vrajesh are the ones he made in this session.

## What this work started from
- **Early Bird, JS2 and JS3.** JS4 copies from `js2-loop-tools-diff/` (board parsers `boards.py`, `tools.py`, `policy.py`, `gate.py`,
  the persona loader, the 10-board config) and `js3-filter-tool-score/` (the rule `rule.py` R1-R5 and the claim labeler `claims.py`;
  JS3 head `760bb18`). JS2's loop, watch, check and report code and JS3's MCP server are copied into the folder but are not on the JS4
  run path (listed in README.md).
- **Not started from the Reallocation Engine or Lectern.**

## Data
- **Seeded day `data/raw/2026-11-01/`**: 10 files, byte-identical to the listings JS2 fetched live from the public board endpoints on
  2026-11-01 (checked with `diff -rq` against the JS2 folder). JS4 replayed them from disk; **the replay is labeled seeded everywhere it appears.**
- **Live day `data/raw/2026-12-05/`**: fetched in this assignment from the same public endpoints (Ashby: commure; Greenhouse: stripe, figma, gleanwork,
  databricks, doordashusa, twitch, roblox; Lever: palantir; plus the deliberate typo board `stripe-typo`, which answered 404), plus
  single-posting lookup answers (all 10 lookups made answered 404).
- **Fictional postings** in `scripts/injection_demo.py` ("Example Corp") exist only in that script and its output. They are not on any real board.
- **Persona**: Rohan Desai, fictional. Vrajesh's real resume and contact details are not in this folder.
- Posting text belongs to the companies; it is kept as the evidence the claims are checked against.

## External software and specifications
- **Greenhouse, Lever and Ashby public job-board JSON endpoints** (URLs in `earlybird/boards.py` and `earlybird/liveness.py`). Read-only GET.
  Ashby has no single-posting endpoint, so no lookup is possible there; that is stated in the labels.
- **Python 3.13.3**, standard library only (`unittest`, `urllib`, `threading`, `json`, `hashlib`).
- **Claude Code** and the model **`claude-sonnet-5-5`** wrote the code and the drafts; a second, fresh Claude subagent (no memory of the
  build) reviewed PLAN.md v1 (see `PLAN.md` "Review 1").

## What Claude (Claude Code) contributed
Claude drafted the plan, wrote the code, tests, scripts and the documents, and ran the commands. Vrajesh made the choices and reviewed.
By part:

| Part | Claude | Vrajesh |
|---|---|---|
| `PLAN.md` v1 | drafted the steps, graph, evidence, stop paths, budgets and premortem | chose the Early Bird design, the two-worker design (same boards, two schemes), the two days (seeded 2026-11-01 plus a live run), and a fresh Claude subagent as reviewer |
| `PLAN.md` review log and v2 | ran the reviewer subagent, summarized its 8 findings, checked each, wrote the v2 change table and plan block | read the findings, wrote the "Check of Review 1" in his own words (2026-12-05), picked finding 4 (empty or truncated 200) as the counterexample, accepted v2 before any code was built |
| `earlybird/` (plan check, store, memory diff, lookups, workers, summary, verifier, loop) and `tests/` | wrote all of it; tests were written red before the code (`review/1-red-before-code.txt`) | read the outputs; he wrote no code |
| `scripts/` (mutation check, diff, recount, planted error, premortem, injection demo) | wrote and ran them | to review the outputs |
| The redirect fix in `tools.py` | wrote the failing test, then the fix, after an automated security review of commit `099bc66` flagged it | to review |
| Seeded and live runs | ran the commands | accepted the budgets in v2 (they live in `earlybird/gate.py`; only a reviewed commit by him may change them) |
| `README.md`, `evidence-matrix.md`, `SOURCES.md`, drafts of the sign-off and driver's seat | drafted | to review and rewrite |
| `FRICTIONAL.md`, the sign-off "Not claiming", "Why I sign" and "Signed or withheld" | will list the facts to prompt him | **his words, written by him** |

## What the reviewer and Claude found, and what changed
Details and the verbatim list are in `PLAN.md`. In short: the first plan did not stop a board that returned an empty 200 from marking every
remembered posting gone (finding 4); it did not bind the checked summary to the memory that was written; and it left the shared notes
unwritten by the workers. All three changed in v2. Findings that became tests are named in the build log at the end of `PLAN.md`.

## Not claimed
No part of this agent applies, emails, messages or logs in. Any Claude subagent output quoted in this folder is output Vrajesh received, on the date in `PLAN.md`.
