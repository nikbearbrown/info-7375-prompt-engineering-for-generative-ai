# Frictional: Job-Search Agent 5

Pavithra Prasad · INFO 7375 · JS5 · 2026-12-12 to 2026-12-13 (times ET unless marked UTC)

## What I tried and expected

I started from my JS4 agent, copied unchanged (158 files, checked against f7b22a6 in MANIFEST.sha256), and added a gate in front of its shortlist: a fingerprinted proposal, my review at my own terminal, and a release that runs an independent live check first.

My predictions were written in my own words and committed alone before any code or run (`9b1993f6`, 2026-12-12 13:05).

Expected: "I expect the shortlist to become smaller after my review. A posting passing the JS4 filter does not necessarily mean it is suitable for Rohan."

## Where it got hard, and what I did

* 2026-12-12: PLAN.md v1.0 was reviewed by a fresh Claude agent and by ChatGPT. My response to each of their 40 points is in review/RESPONSES.md, and v1.1 was written from them (`b9cb8d8b`).
* 2026-12-12: the test for two releases at once failed. Both threads wrote the same temporary file name, and one crashed. Each writer now gets its own temporary name, and the test passes.
* 2026-12-12, 18:17 UTC: a live check outside the agent found that a Spotify posting on my JS4 Day 2 shortlist (ced2c220) had already closed. Nothing planted it.
* 2026-12-12: a rehearsal of the drill on a scratch copy showed that the Pinterest posting I had predicted with (7838591) would never reach the independent check: triage escalates it first, for its office days. The drill uses the closed Spotify posting instead, and the plan says it was already seen closed (A1, `4b7fc119`).
* 2026-12-12: the evaluation set's expected results were committed at 14:00:52 (`33030649`) and the set ran 3 seconds later: 16 of 20 matched, 9 of 13 real and 7 of 7 planted. The filter kept an iOS job that requires Swift on skills listed only as nice to have, and dropped two fitting jobs one point under its threshold.
* 2026-12-13: instead of a second ChatGPT review of v1.1, a fresh Claude agent checked each accepted point against v1.1. 25 of 40 were fully done, 15 only partly, and it found 5 places where v1.1 contradicted itself. The fixes are amendment A4, and v1.1 stayed as reviewed (`b9cb8d8b`, then `4b7fc119`).

## What I checked myself

* (to come: my checks MANUAL-01 to MANUAL-04)
* I approved every commit before it was made.

## Who did what

* I wrote my predictions, my five tests and my attention budget, sent the plan to ChatGPT, chose the drill posting, confirmed the expected result of every evaluation case, chose to skip a second ChatGPT review, and approved each commit.
* Claude Code drafted the plan, APPROVAL.md and REGISTER.md, proposed the evaluation cases and their reasons, wrote the code and tests, and ran every check and run.
* A fresh Claude agent and ChatGPT reviewed the plan, and a fresh Claude agent checked v1.1 against those reviews.
* Claude Code drafted the dated entries in this log from what I did and decided. My Expected and Learned lines are my own words.
* I accepted most review points and rejected the reviewers' score estimates (review/RESPONSES.md). I changed the drill posting.

## What I learned, and what is still open

Learned: (to come, in my words)

Still open: (to come)

## Where to find it

* PREDICTIONS.md (`9b1993f6`), PLAN.md and its amendments, review/
* APPROVAL.md, REGISTER.md
* evalset/cases.json, evalset/results.md
