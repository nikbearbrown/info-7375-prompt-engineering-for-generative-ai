# Frictional: Job-Search Agent 4

Pavithra Prasad · INFO 7375 · JS4 · 2026-11-30 to 2026-12-06 (times UTC unless marked ET)

## What I tried and expected

I started from my JS3 agent. The plan came first: PLAN.md v1.0 was reviewed by a fresh Claude agent and by ChatGPT, I made three checks of my own ("1 yes, 2 yes, 3 no"), and I approved v1.1 ("Approve, commit", `0cbad1d`) before any code. I chose the premortem failure and predicted it before the build: "I think the notebook stays safe" (`e6e3c53`).

Expected (written on 2026-12-06, after the runs): I expected the two watchers to interfere with each other's writes to the shared memory and potentially overwrite each other's results without a proper version check.

## Where it got hard, and what I did

* 2026-11-30: the review found that my real Day 0 data needed 14 Claude calls against a budget of 9. The shortlist became 4 postings per watcher, and stored answers are reused instead of asked again (`0cbad1d`).
* 2026-11-30: the assignment was postponed and I paused before any run. The new run dates are logged in PLAN.md section 9 (A1), not edited into the plan (`04a7daa`).
* 2026-12-05, Day 1: Claude wrapped 2 of its 8 answers in a code fence, and the strict parser rejected them. I kept prompt `claims-v1` for Day 2 so Day 2 tests the reviewed plan (A3, `e2068e5`).
* 2026-12-05: C5 caught Claude saying pay "not stated" for a Ramp posting whose own pay field says 189,000 to 330,000 USD. Claude was right about the text; the pay was in a field it never sees (`e2068e5`).
* 2026-12-05: all 4 injection flags were false alarms, set off by headings like "Who You Are" (A4, `1bcc539`).
* 2026-12-05: the remote check said "cannot tell" for a Pinterest posting whose text says the office is only 1 to 2 times a quarter. My decision is in EVIDENCE.md section 5 (`e2068e5`).
* 2026-12-06, Day 2 (20:58 ET): the four board lists were identical to their Day 1 snapshots. The agent has no cache, and a curl fetch of two of the boards outside the agent gave the same hashes (`evidence/curl-check-2026-12-07.txt`). Day 2 still moved 16 postings from "cannot tell" to gone (`1bcc539`).
* 2026-12-06: after Day 2, 6 JS3 tool-server tests failed. They had been failing since the Day 1 run, because the JS3 tool server reads the newest folder in `runs/`, which became a JS4 run. Only the JS4 tests had been re-run after Day 1. Fixed in `agent/collection.py` (`8f5edb1`).
* 2026-12-06: a strict review of the whole folder (a fresh Claude agent) found that the location check accepted one shared word, so "San Diego" passed against "San Francisco". The rule now needs every place word; re-running it on the 12 saved claims changed 0 results (A6). It also found a sentence in EVIDENCE.md saying the list and the posting URL disagreed on Day 1. They agreed; it was memory that the URL contradicted. Corrected.
* 2026-12-06: ChatGPT reviewed the finished folder and found that C6 checks numbers, not meaning: it accepted Claude's Day 1 summary "572 listed postings that include 57 new and 26 gone", though gone postings are not listed. Recorded as a limit; the run output is unchanged. It also found wording that claimed more than two snapshots can show, and a deadline sentence in the plan that is stronger than the code (A7). Corrected.

## What I checked myself

* My three checks on PLAN.md v1.0 (section 8).
* My premortem prediction, made before the build. It held: all five conditions passed after a real SIGKILL.
* 2026-12-06, by hand in my browser: https://boards-api.greenhouse.io/v1/boards/pinterest/jobs/8129662 answered {"status":404,"error":"Job not found"}, which matches memory v5 ("gone").
* 2026-12-06, by hand in my browser: https://boards-api.greenhouse.io/v1/boards/figma/jobs/5691911004?pay_transparency=true shows pay_input_ranges with min_cents 15300000, max_cents 37600000, USD, "Annual Base Salary Range", which matches C5's "supported" (153,000 to 376,000).
* I approved every commit before it was made.

## Who did what

* I approved the plan, made the three checks, chose the premortem failure and made the prediction, moved the run dates, decided to keep `claims-v1` for Day 2, made the decision in EVIDENCE.md section 5, signed the sign-off, and wrote my reflection lines.
* Claude Code drafted the plan and the documents, wrote the code and tests, ran every run, and found the A3 and A4 issues, the unchanged boards, and the broken JS3 tests.
* Claude (`claude -p`) wrote the claims and the run summaries that the checks judge.
* A fresh Claude agent and ChatGPT reviewed the plan, and a fresh Claude agent reviewed the finished folder as a strict TA.
* Claude Code drafted the dated entries in this log from what I did and decided. The Expected and Learned lines, my decision in EVIDENCE.md section 5 and my driver's seat line are my own words. Two phrases come from corrections Claude Code suggested ("left the travel requirement out of its one-word answer", "Claude's 'not stated' pay answer"), which I adopted.
* I accepted the reviewed design, the 4-per-watcher shortlist and the strict parser.
* I changed the run dates and kept the plan's text as it was reviewed, logging the changes in section 9.
* I rejected changing the claims prompt before Day 2, although it cost 2 answers (A3), and I disagreed with C3's "cannot tell" for Pinterest 7697137 (EVIDENCE.md section 5).

## What I learned, and what is still open

Learned: What surprised me was that C5 challenged Claude's “not stated” pay answer by reading a structured salary field that Claude never received. The 42 postings that disappeared in 11 days also showed why remembered information needs to be verified again before being trusted.

Still open:
* A `claims-v2` prompt that asks for no code fence (A3); proposed, not done.
* A pattern list with fewer false alarms (A4); proposed, not done.
* Ramp postings can be shown "not listed" but never gone.
* 19 postings are still "cannot tell" because of the lookup budget.

## Where to find it

* Commits:
  * `eb711bb` the plan draft, before review;
  * `0cbad1d` the reviews and the reviewed plan;
  * `e6e3c53` the premortem, before the build;
  * `9be450e` the JS3 starting point;
  * `04a7daa` the moved run dates;
  * `e2f2551` the JS4 build;
  * `e2068e5` Day 1, the premortem trigger and the injection demo;
  * `8f5edb1` the fix for the 6 broken JS3 tests;
  * `1bcc539` Day 2, the two-day diff and the documents;
  * the final commit (my lines, the location fix and the saved checks) is in the Canvas submission.
* My key prompts: "1 yes, 2 yes, 3 no", "Approve, commit", "I think the notebook stays safe", "Yes, commit", "start Day 2".
* Runs: Day 1 `20261205T231819Z`, premortem `20261205T231947Z-premortem`, injection `20261205T231957Z-injection`, Day 2 `20261207T015823Z`.
* Tests: 222 (159 from JS3, 63 for JS4), run with `python3 -m unittest discover -s tests -t .`.
