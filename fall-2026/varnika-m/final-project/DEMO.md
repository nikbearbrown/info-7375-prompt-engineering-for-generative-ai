# DEMO — the recording (5 minutes or less)

**Status: film built on 2026-12-20; Varnika watched it ("looks good", 18:06) and uploaded it to YouTube herself (about 18:15).** Varnika chose Brutalist on her TA's and classmates' advice. The
film is 3:10 long, drawn in Manim from code. The narration is a **computer voice** (Kokoro `am_onyx`) reading a
first-person script in Varnika's name. Claude Code drafted the script from this folder's records, and Varnika approved
it. The film says it is a computer voice at the start and at the end. The sources, script, real outputs, fact check and
gate reports are in `fall-2026/varnika-m/final-project-demo/` on GitHub, next to this folder (not in the Canvas zip).

## Recording details

| Field | Value |
|---|---|
| Filename | `Mujumdar_Varnika_INFO7375_FinalProject_demo.mp4` |
| Length | 3:10 (189.8 s) |
| SHA-256 | `9e7f21bb3e15f1c61ff69c833b7ef150fe2c8962a84a6d2c372a3e555e3b6436` |
| Link | <https://youtu.be/K_7tksBwnZk> (YouTube, uploaded by Varnika on 2026-12-20; the description discloses the computer voice) |
| Made on | 2026-12-20, built at 18:00 Eastern with brutalist.art `b21f625` (re-built from 17:25 so the "drawing" labels appear with their pictures, at Varnika's request) |
| Narration | computer voice (Kokoro `am_onyx`), script approved by Varnika on 2026-12-20; two later wording changes listed in `../final-project-demo/README.md` |

The MP4 stays **out of GitHub** (`.gitignore` has `*.mp4`). Check that a copy is the same file with:

```bash
shasum -a 256 Mujumdar_Varnika_INFO7375_FinalProject_demo.mp4
```

## What the film shows, and where

| Time | Beat | The brief's point | On screen |
|---|---|---|---|
| 0:00 | B01 | what it is; it never applies or sends; who built it; the voice is a computer voice | drawing |
| 0:20 | B02 | **the loop**, in `agent/loop.py`: budget, four exits, the stop is code | real `LIMITS` and `EXIT_CODES` lines |
| 0:37 | B03 | today's live run (725 + 315 + 32; one board missing on purpose); the separate checker | real `check_run.py` output |
| 0:53 | B04 | **the tools and the permission policy**, in `agent/policy.py`: GET, HTTPS, three hosts, writes inside `jobs/`; covers the loop only | real policy lines |
| 1:12 | B05 | **state**: 78 new postings today | drawing |
| 1:20 | B06 | **the human gate**, in `final/gate.py`: 10 to review, 7 flagged, fingerprint, 24-hour expiry | real review-sheet lines |
| 1:40 | B07 | who can decide; Claude Code's shell refused; the check is a speed bump, not a lock; no decision yet | real 15:15 refusal |
| 1:58 | B08 | **the controlled failure** (SEEDED): JS5's gate wrote, the trail audit caught it, the final gate refused | real controlled-failure lines |
| 2:15 | B09 | **the held-out evaluation** and its weaknesses (9 of 11 seen before, H2 cannot fail, model labels, one over-flag) | drawing |
| 2:32 | B10 | the review's 10 findings, 4 fixed test-first; 166 tests on 3.9.6 and 3.12.14; 16 of 16 claims | real test and claims output |
| 2:49 | B11 | the decision (NARROW) and the withheld sign-off, from Varnika's own words | — |

**Not in the film:** a live screen recording (the terminal cards are outputs captured at 15:15, 16:57 and 17:07, not a
session filmed as it ran); a real gate decision (none made yet); Varnika's own clean-clone run.

## To see it run live

From `final-project/`, in your own terminal:

```bash
sed -n 383,437p agent/loop.py                                          # 1  the loop
python3 check_run.py jobs/runs/2026-12-20T200432Z.json                 # 2  the independent run check
sed -n 13,20p agent/policy.py                                          # 3  the allow-list
python3 -m final.gate show 2026-12-20T200432Z | head -30               # 4  the review sheet
python3 -m final.controlled_failure | grep -E "^==|apply:|FAIL|outcome"  # 5  the controlled failure (SEEDED temp sandboxes)
```

`python3 -m final.gate decide 2026-12-20T200432Z` makes a **real** decision, recorded in `runs/` and the gate log. Only
Varnika runs it, at her own terminal.
