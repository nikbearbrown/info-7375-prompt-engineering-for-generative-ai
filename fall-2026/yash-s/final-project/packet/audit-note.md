# Audit note

*Packet document 9 of 10 (Chapter 15). The structure and the review method were drafted by Claude Code on 2026-12-19. **My predictions, my verdict on each finding and the Gap Account are mine.** My predictions are written and committed before the review runs: [review/run_review.py](../review/run_review.py) refuses to run until this file holds them, withholds this file from the reviewer, and stops if any prediction sentence appears in the reviewer's copy.*

## 1. Predictions, before the review

### My audit predictions

**P1.** Which part of the project do I expect the reviewer to judge weakest, and why?

**My prediction:** I expect the reviewer to identify the evaluation and authorization classification as the weakest parts of my project. Although the agent agreed with all 10 development labels, it agreed with only 21 of 30 held-out labels. The authorization rewording results were even weaker, with only 3 of 10 held-out variants handled correctly after development tuning. This suggests that the rules are too dependent on specific wording and do not reliably recognize equivalent authorization restrictions. I also expect concerns about the evaluation sample because none of the new development or held-out postings was labeled keep, making it impossible to measure misses on new data.

**P2.** Which claim in the README or the packet do I expect the reviewer to challenge?

**My prediction:** I expect the reviewer to challenge how strongly the project claims that the agent can identify suitable jobs and protect against incorrect decisions. The README reports strong development results, including 10 of 10 agreement and 53 of 53 JS5 regression agreement, but the held-out results are considerably weaker. I expect the reviewer to question whether the evaluation provides enough evidence of general reliability, especially since the held-out sample is deliberately enriched and contains no keep labels. The reviewer may also challenge the strength of the human-gate safety claims because GAP15 remains untested and the project has not completed a supervised live run against the current boards.

**P3.** How many findings do I expect, and how many of them will I judge genuine?

**My prediction:** I expect approximately 5–8 findings from the independent reviewer. I anticipate that around 4–6 will identify genuine weaknesses or limitations, particularly in authorization detection, evaluation coverage, suitability judgments involving implied seniority, and the difference between offline tests and live behavior. I expect some findings may be documentation concerns or false positives caused by the reviewer having read-only access and incomplete runtime context. I will judge each finding using its specific evidence rather than accepting or rejecting it simply because the reviewer reported it.

**P4.** What do I expect the reviewer will not be able to check with read-only access?

**My prediction:** I expect the reviewer to verify code structure, documented requirements, saved test results, commit history and recorded evidence, but not independently confirm every runtime behavior. With read-only access, the reviewer cannot operate the live approval gate, reproduce the controlled failure through an interactive browser, submit new decisions, or confirm how the system behaves against current live job boards. The reviewer also cannot independently verify my personal judgment when labeling postings, reviewing the restored card or deciding whether a result is acceptable. The reviewer can inspect the evidence of these actions, but that is different from observing or performing them independently.

## 2. The review method

One fresh Claude Code session, run once, reviews a read-only copy of the committed work. The method is JS5's, adapted ([run_review.py](../review/run_review.py)):

- **The copy** holds only committed files, each checked against its git blob: the brief, my JS1–JS5 folders and this folder. It leaves out this note, FRICTIONAL.md and the runner, and lists them in the copy's `WITHHELD.md`.
- **The session** runs with read-only tools only (Read, Grep, Glob), no MCP servers, no CLAUDE.md, skills or hooks, no saved session, a budget cap and an explicit model.
- **The prompt** is [independent-review-prompt.md](../review/independent-review-prompt.md). It asks for findings with severity, location and evidence; the brief's requirements found met; and what could not be checked.
- **Saved:** the response, byte for byte, and its metadata (model, cost, files read and the independence checks) in [review/](../review/). The raw session log stays in git-ignored `review/local-only/`.

The review has not run yet.

## 3. The findings and my verdicts

After the review: each finding, and my verdict on it (genuine or false positive), with my reason.

## 4. Failed cases

Recorded before the review, from the evidence ([evidence.md](evidence.md)):

- **The held-out evaluation, S1:** 0 of 8 agree. The agent proposed all eight; I labeled six needs_advice and two drop (B-19, B-29, the two wrong keeps). Its reason for each was "experience unknown: no mandatory year count".
- **B-28:** labeled needs_advice and skipped by the JS3 rules ("no matching role"), so it never reached my review.
- **My held-out rewording variants:** 3 of 10 agree after the tuning (RH01–RH04, RH06, RH07 and RH09 still wrong). The tuning fitted the development wording.
- **What the sample cannot show:** no held-out or new development posting is labeled keep, so misses on new data were not measured. The held-out sample is enriched, so its counts describe this sample, not the boards.
- **GAP15**, the one known gap that no test catches ([wrong_versions.py](../wrong_versions.py)): the second check of every condition at the moment of adding is skipped. It cannot matter today, because adding runs in the same request right after the checks.

## 5. Gap Account

After the review: what a reviewer of this kind, reading files only, could never reach.
