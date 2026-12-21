# SOURCES — Final Project
*Written by Claude Code (facts). What I used, what I wrote, what Claude contributed, and third-party licenses.*

## What I used
- **My own earlier work:** JS1–JS5 in `../` (the loop, policy, memory, filter v1.2, gate, claim checker), copied unchanged on 2026-12-21; my JS5 `APPROVAL.md` (my words).
- **Public data:** job postings from the public Greenhouse and Lever job-board APIs (`boards-api.greenhouse.io`, `api.lever.co`), fetched by GET only, read-only, for 5 boards. Raw responses are not committed. Postings belong to the companies that posted them.
- **Course material:** the final-project assignment and Chapter 15's ten-document packet.
- **Tools:** Python 3.14.7 standard library; git; shasum; Claude Code 2.1.353 (Opus 5.5).
- **Persona:** fictional (Nadia Okafor), from my earlier assignments.

## What I wrote (typed by me into the files)
Premortem; 5 deliberate failure cases and their expected answers; controlled-failure prediction and my review of the recovery; brief; 12 held-out blind labels; review prediction; my judgments of the 10 review findings and the decision to fix #1 and #2; plan; data-boundary labels and retention; transfer reflection and decision; sign-off and driver's seat; stranger run; FRICTIONAL. Every commit message says which part is mine.

## What Claude Code (Opus 5.5) contributed
- **Code:** `tests/test_failure_cases.py` (from my 5 answers), `tests/test_review_fixes.py` (from my decision on #1 and #2), the fixes in `js5/gate.py` (revocation) and `js5/approve.py` (confirm by fingerprint; login check), `tools/make_heldout.py`, `tools/final_trigger.py`, `tools/final_recover.py`, the dev/held-out split in `js5/evaluate.py` and `js5/labels.py`, the two fresh-copy bug fixes.
- **Runs it made:** the live collection (`js4.run dec21`), the recount, the development-set evaluation, the tests and wrong versions, the review.
- **The review:** `claude -p` with Opus, no tools, prompt in `review/prompt.txt` (built by Claude Code from 26 project files; my §6 was hidden from it), raw reply in `review/`; cost $0.49.
- **Documents:** packet 03, 05, 07, 08 (facts, each link checked), `tools/check_links.py` (from JS5), this file, the README.
- **Steering, disclosed:** the questions and section headings in my blank files were written by Claude Code. In chat, Claude Code summarised the review's findings in one line each before I judged them, and named which two it could fix quickly (#1 and #2); I chose to fix those two. Claude Code also suggested the narrowed approval command with the one id not on my must-skip list; I chose to run it.

## Third-party licenses
- No third-party code or packages. Python standard library (PSF License).
- Job-posting text remains the property of the posting companies; it is used read-only for a non-commercial course project and not redistributed beyond the corpus files needed to reproduce the evaluation.
