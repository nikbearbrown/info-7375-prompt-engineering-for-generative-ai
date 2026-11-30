# SOURCES — Job-Search Agent 4

## What I built on
- **My JS3 code, at commit `6c2dde8`** (`../js3-filter-tool-score/`, submitted 2026-11-25).
  - **Copied unchanged into this folder:** `adapters.py`, `text.py`, `policy.py`, `loop.py`, and `filter.py` (v1.2, frozen). `tools.py` was copied with only its User-Agent changed.
  - **Used here as frozen inputs:** JS3's saved raw responses (2026-11-20 and 2026-11-25) and its saved claims, copied from the commit's blobs into `baseline/`.
  - **At run time,** JS4 doesn't read or write the JS3 folder.
- **My JS1 persona:** `../js1-contract-and-watch/persona/resume.json`, Riley Navarro, who is fictional.
- **Not used:** the Reallocation Engine's liveness check, which needs Playwright and opens career pages outside my allow-list, and the instructor's Lectern.
- **Course materials:**
  - the Job-Search Agent 4 brief, Chapters 10–12
  - the course AI policy: [AI Policy for Professor Bear's Courses | Using AI Responsibly in Class](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz)

## Public endpoints
- **What was used:** the same three as JS3, read-only.

| System | Endpoint |
|---|---|
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true` (job list) |
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{token}` (the board's own name, for identity) |
| Ashby | `https://api.ashbyhq.com/posting-api/job-board/{token}` |
| Lever | `https://api.lever.co/v0/postings/{token}?mode=json` |

- **Where the behavior described comes from:** the saved responses in `baseline/` and `runs/*/raw/`.

**Python standard library modules used:** `json`, `gzip`, `datetime`, `hashlib`, `fcntl`, `os`, `re`, `subprocess`, `threading`, `copy`, `datetime`, `time`, `argparse`, `traceback`, `tempfile`, `shutil`, `glob`, `urllib`, `socket`, `html.parser`, `unittest`, and `unittest.mock`.

## What Claude Code contributed
- **When:** I used Claude Code (desktop app, Claude Opus 5.5) in sessions on 2026-11-30.
- **Where the code calls Claude:** only `claims_step.py`, through `claude -p`. It made one live call in each live run (day 2 and day 3), and each call's prompt and result are saved in `runs/*/claims.json`.
- **The reviewer:** a separate fresh Claude subagent, which reviewed PLAN.md v1.0.

| Part | Claude Code | Me |
|---|---|---|
| `PLAN.md` | Gave the 25 interview questions in one list, with a recommendation for each. Wrote v1.0 from my answers. Checked my factual answers (board counts, the retry delay, and the 12-to-14-board trap, re-run in a scratch copy). Replaced my SQLite answer, as I had instructed. Wrote v1.1, v1.2, and v1.3 from my decisions. | Answered all 25 questions, many more specifically than the recommendations. Found the board-list trap. Decided on every review finding: accepted #1–4 and #9–10, revised the fixes for #5–8, and chose #10 as the counterexample with its threshold. Adopted v1.2. |
| The review | A fresh subagent wrote the report. Claude, in my session, re-ran findings #1, #2, #3, and #5 before I decided, and corrected its own false line saying #4 and #6–10 had been checked. | Decided what to accept and how each fix should change |
| Baseline | Froze the 23 files from commit `6c2dde8`, checked three ways against JS3's own trace sizes | Gave the 23-file count, and required the hashes be frozen before the run |
| Code and tests | Wrote every Python file and all 34 tests. Ran the smoke run, the tests, the live run, and the demonstrations. Found and fixed its own `BadGzipFile` bug (T7) and two mistakes in its own tests. | — |
| Live runs | Ran day 2 after my "yes". After I asked why the pay fix and the version history weren't there from the start, admitted that both were its own gaps. Found the memory absence bug while preparing the second run. Wrote v1.3, re-checked day 2's saved data, and ran day 3. | Approved v1.2 and the first run. Pushed for the two improvements, and approved v1.3 and the day-3 run ("yes do both now"). |
| Documents | Drafted `README.md`, `EVIDENCE.md`, `MEMORY.md`, `review/tests.md`, this file, `SIGNOFF.md`, and the `FRICTIONAL.md` entries | **Pending:** review them, and sign `SIGNOFF.md` |

I am responsible for everything submitted here and can explain any part of it.
