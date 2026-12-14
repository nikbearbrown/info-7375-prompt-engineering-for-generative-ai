# Day 4 (LIVE) — Omkar's predictions, written BEFORE the run

**[Omkar]** The "My prediction" and "Why" columns are Omkar's, typed by him before day 4 ran. Claude Code froze this file (sha256 + time in `evidence/TIMELINE.md`) before starting the run, and then added the "Actual" column from the run's `counts.json` and `REPORT.md`. The predictions are never edited after the freeze.

For reference only, day 3's values (2026-11-28 18:34 UTC, `runs/2026-11-28T18-34-29Z-day3-live/counts.json`) are given. Day 4 runs on the same 8 boards, a few days later.

| # | What | Day 3 (18:34Z, Nov 28) | My prediction for day 4 | Why | Actual (filled after the run) |
|---|---|---:|---|---|---|
| 1 | Run status (COMPLETE / INCOMPLETE / HALT) and the reason | INCOMPLETE (Webflow Greenhouse board empty → suspect) | COMPLETE: "all 8 boards are healthy" | (in the previous column) || **INCOMPLETE**: 2 boards suspect (HubSpot shrank 141 → 65; Webflow Greenhouse still 0) and 208 lookups over the cap |
| 2 | `postings_collected` (all 8 boards) | 1,113 | no number given: "8 boards listed today." | (in the previous column) || **1,053** |
| 3 | `new` (postings not seen before) | 0 | no number given: "new roles every-time no duplicates" | (in the previous column) || **116** |
| 4 | `not_listed` (in memory, missing from the board list) | 0 | no number given: "jobs in memory as live that are missing from today's list." | (in the previous column) || **106** |
| 5 | `gone_confirmed` (a 404 from the per-posting lookup) | 0 | no number given: "200 means its still alive" | (in the previous column) || **41** |
| 6 | `lookups` (per-posting requests) | 7 | no number given: "one request per not-listed job `not_listed_unverified` from day 2. It stops at 12 per board. Anything over the cap becomes `not_checked`." | (in the previous column) || **48** (+ 208 over the cap: `not_checked`) |
| 7 | `claims_contradicted` (Claude's claims the checks reject) | 4 of 32 | no number given: "come s from summary that claude does" | (in the previous column) || **6** of 33 |
| 8 | A stale write rejected? Which watcher? | yes, 1 (G) | no outcome given: "g has 5 boards and al has 3 board" | (in the previous column) || **yes, G** (read v6, current v7), then rebased as v8 |
| 9 | `memory_version_after` | 6 | no number given: "goes up by 1 for each accepted write, rebased ones included." | (in the previous column) || **v8** |

**What Omkar wrote before the run, verbatim** (written before 2026-12-06 08:07 UTC; not signed separately). Only line 1 is a prediction (COMPLETE). Lines 2–9 describe how each count is made (Claude Code had listed those facts for him) and give no number or outcome; they are recorded as he wrote them, and nothing was added after the run.

> * Status: all 8 boards are healthy
> * Collected: 8 boards listed today.
> * New: new roles every-time no duplicates
> * Not listed: jobs in memory as live that are missing from today's list.
> * Lookups: one request per not-listed job `not_listed_unverified` from day 2. It stops at 12 per board. Anything over the cap becomes `not_checked`.
> * Gone:200 means its still alive
> * Contradicted: come s from summary that claude does
> * Stale write: g has 5 boards and al has 3 board
> * Memory version: goes up by 1 for each accepted write, rebased ones included.

**Actual values** were added by Claude Code after the run, from `runs/2026-12-06T08-07-19Z-day4-live/counts.json` and `REPORT.md` (day 4 started 2026-12-06T08:07:19Z, after the freeze at 08:07:12Z). Line 1, the one prediction, was wrong: the run was INCOMPLETE, not COMPLETE.

**Omkar's comparison, after the run (2026-12-06):**

I thought all 8 boards would come back healthy on Day 4, so seeing HubSpot drop from 141 postings to 65 and get marked suspect so the run ended up INCOMPLETE definitely caught me off guard. Once I saw it, though, it made sense: live job boards aren't static, and a drop that steep is a real warning sign rather than something to shrug off. Even when HubSpot's posting count dropped from 141 to 65 on Day 4, all 157 saved records stayed untouched and unmarked as gone because the guard held.

Going through this made me look twice at how much weight I put on smooth runs or passing checks. Even when the pipeline and tests behave cleanly, live board data can shift under you, and flagging a suspect drop to mark the run INCOMPLETE actually helps by keeping bad or partial data from blending in as normal.
