# FRICTIONAL — Job-Search Agent 4

Two parts. **Part 1 is Shreyash's, in his words.** **Part 2 is Claude Code's log**, the agent that
worked with him in the session.

Part 2 was written afterwards, not kept as the work went:
- entries 1–14 at about 17:35–17:39 EST (first committed in `ee1ce0b`, 17:39:26);
- entries 15–17 at about 18:11–18:13 EST (first committed in the commit after `469f417`, at 18:13:30).

Both batches were written from the session, the commit log and the run files. The times in the
"When" column are when each thing happened, read from commits and file stamps. All times are EST on
2026-11-30 unless they say UTC.

## Part 1 — Shreyash, in his own words

*Pasted by Shreyash into the session at 19:15 EST on 2026-11-30, unchanged:*

I expected two watchers to make the results more reliable. What surprised me was that both could make the same mistake even when checking different boards. I accepted the idea of splitting the boards but rejected treating their agreement as independent proof. What is still unresolved is how to make the second check truly independent.

*Four entries written by Shreyash on 2026-12-06 and pasted at 20:13 EST, word for word. The headings are
his. The "When" and "Links" lines in brackets were added by Claude Code from the record.*

**Entry 1 — Two watchers**
*[When: the watcher decisions on 2026-11-30, from 15:16 to 17:05; his reasoning at 19:15. Links:
WATCHERS.md section 2; `evidence/shreyash-inputs-2026-11-30.md`, rows 1, 4 and 6.]*

I thought having two watchers would make the results more reliable. I learned that even if they check different boards, they can still make the same mistake because they use the same code. I accepted splitting the boards but did not accept their agreement as independent proof.

**Entry 2 — Checking the results myself**
*[When: 2026-12-01 (runs 1–16) and 2026-12-06 (runs 17–23). Links:
`evidence/commands-run-by-shreyash-2026-11-30.txt`; commits `f31232b` to `44923b9`.]*

I did not want to trust the results just because Claude said the tests passed. I ran all 274 tests myself, checked the planted salary error and opened both Klaviyo endpoints. The results matched the report. I learned that checking the original source is better than just trusting the agent's summary.

**Entry 3 — Day 3 predictions**
*[When: 2026-12-06. The predictions were committed at 19:22:28 EST (`a63b7d5`), before Day 3 ran (`3621c73`).
Links: `evidence/day3-predictions-by-shreyash-2026-12-06.md`; `runs/20261206-day3-LIVE/report.md`.]*

Before Day 3, I made four predictions. Three were correct, but I was wrong about at least one new posting passing the filter. There were 30 new postings, and none passed. I learned that finding more jobs does not mean finding more suitable jobs.

**Entry 4 — What is still unresolved**
*[Links: EVIDENCE.md section 5, "Where the checks and the producers still share a failure"; README.md,
"Not checked".]*

The checks are useful, but Claude wrote the code and the tests, so both could miss the same problem. I trust the agent to collect and filter postings, but I would still check important details myself. Making the verification more independent is something I still need to work on.

*His own checks, recorded by Claude Code as they happen (outputs in
`evidence/commands-run-by-shreyash-2026-11-30.txt`):*
- *Between 18:13 and 19:13 EST he ran `python3 -m unittest -v tests.test_js4_plan` (12 OK): his check
  of review finding F1.*
- *On 2026-11-30 at 19:15 EST he wrote: "I will run the unit tests, check the planted error and open both Klaviyo links myself."*
- *On 2026-12-01 he ran `sed -n 43,45p jsagent/loop.py` (read at 20:41:36 EST): his check of review finding F2.
  His first three commands that day failed, because the shell started in `~/Github`, not in this folder.*
- *On 2026-12-01, read at 20:42:58 EST, he ran the planted-pay check: FAILED CHECK, as it should. The same command was meant to
  show the test suite's result line, but Claude Code's command hid it (zsh sent the tests' printed
  output into the pipe too).*
- *Read at 20:44:29 EST, with a corrected command, he ran the whole suite: 274 tests, OK (1 expected failure).*
- *He ran it twice more (runs 9–10, the same result). Read at 20:46:03 EST, he asked the endpoint of the gone Klaviyo
  posting (Head of Sales, ANZ) himself: `404`.*
- *Read at 20:47:20 EST, he asked the live Klaviyo posting himself and got its title and "$148,000 — $222,000". Two earlier
  tries failed on Claude Code's one-liner, which unescaped the HTML only once (runs 12, 14).*
- *On 2026-12-06 at 19:18 EST, with his checks done and matching the report, he signed the sign-off ("Sign it").*
- *On 2026-12-06, before Day 3 ran, he predicted four things about it (committed in `a63b7d5`, 19:22:28 EST).
  Three held. The one that did not: he expected at least one new posting to be kept, and none was.*
- *At 19:25 EST he re-signed the sign-off after Day 3 changed two of its lines ("Sign it").*
- *At 19:27–19:28 EST he re-ran five checks on the final code (commit `40ecc5c`): all 274 tests, check-plan, notes
  verify with the Day 2 → Day 3 diff, check-report on Day 3, and the planted-pay copy. All five gave the expected
  result (runs 17–22). He chose to add them to the record ("Add them, rebuild").*
- *On 2026-12-06, read at 20:02:55 EST, in a scratch copy, he changed one saved 2026-11-25 file and ran
  `check-plan --seeded`. It refused, which is his check of review finding F8 (run 23).*
- *At 20:52 EST, after running the whole suite on commit ee31775 (run 24), he signed the changed sign-off again ("Sign it").*

## Part 2 — Claude Code's log

| # | When | What was tried, and what was expected | Friction, and the response | Accepted / changed / rejected | Learned or unresolved | Trace |
|---|---|---|---|---|---|---|
| 1 | 15:02–15:09 | Start from the JS3 agent unchanged, so the JS2 loop's tested exits and policy carry over | 4 JS3 tests failed in the new folder: they read `data/corpus.jsonl` and JS3's run folder. Both were copied, and all 203 passed. The first commit message said "24 test modules"; there are 20. It was amended before anything was pushed. | — | Copying "only what is used" broke tests that read data. A test's inputs are part of what is used. | `137aa4b` |
| 2 | 15:10–15:16 | Ask Shreyash the plan's six decisions before writing any of the plan, each with a default (JS3's grading noted how little of the text was his) | He answered all six, five with "OK" plus his own sentence. The defaults behind each "OK" were not quoted in v1; the review caught this (F11), and v2 quotes them in Appendix B. | — | An "OK" means nothing without the text it accepts. | PLAN.md section 0, Appendix B |
| 3 | 15:16–15:21 | PLAN.md v1 committed before any JS4 code or run; expected a reviewer to find a few gaps | — | — | — | `ef600c7` |
| 4 | 15:21–15:24 | A fresh `claude -p` session (Opus 5.5, no tools, no settings) as first reviewer, told to find counterexamples | It found **12**, more than expected. Claude Code checked each against the code and all held; F6 held for sentences but not for bare numbers. The worst, F1: the plan's own need rule made the SEEDED day unable to write anything. That was an acyclic plan, written minutes earlier (v1 was committed at 15:21:20 and the review began at 15:21:52) by the same agent that knew "acyclic is not runnable". | Accepted all 12 (Shreyash's decision). Rejected none. F6 partly: the fix (a separate decoder) was kept because whole sentences failed, 171 of 171 on Oscar. | A reviewer that can read the code finds what the author's checklist misses. F3 was a real bug in the inherited JS2 state (equal sequence numbers raise `TypeError`), invisible with one writer. | `plan/review-*.json`, `plan/review-verification-2026-11-30.txt`, `91e1255` |
| 5 | 15:27–15:41 | Put the review's decisions to Shreyash as a four-question dialog | He picked the recommended option each time. Those are his decisions, but the option wording is Claude Code's, and the files say so. | — | Dialog choices are quick, but they produce fewer of his own words than typed answers do. | `evidence/shreyash-inputs-2026-11-30.md` rows 2–4 |
| 6 | 15:45–17:09 | Ask for approval of v2 and his first independence judgment, before any analysis | The dialog was answered by 17:05. When writing `plan/APPROVED.json`, Claude Code first typed "answered between 15:45 and 15:50", **a guess**. It read the clock before committing, saw 17:05, and corrected the record. | — | Never write a time that was not read from a clock. | `plan/APPROVED.json`, `0970d5f` |
| 7 | 17:06–17:12 | Tests before code: 33 tests for the store, the plan check and the decoder, all failing on import | The first run after writing the code showed one failure and one error. (a) `init` wrote an attempt record; the code was changed and the test kept. (b) A test fixture gave two writers the same source id with different content; the store refused it, which is the rule working, so **the test** was fixed. Both are recorded. | — | A test that fails can be wrong too; the record has to say which side changed. | `evidence/js4-tests-before-code-*`, `evidence/js4-tests-after-*`, `ba5fa43` |
| 8 | 17:21–17:26 | A first end-to-end SEEDED run, on a scratch copy outside the repo so a bug cannot reach the real notes | Three checks were wrong on real data. Sponsorship read EEO text ("citizenship") as work authorization, 4 of 5 times. Location read "based in North America" as a restriction. The instruction-text flag fired on "You are an AI-native technical leader". The same run also **found a real problem**: Linear's location claim rests on its pay sentence, JS3's false friend 4. | Changed all three checks, and added the pay-quote rule, before the real Day 1. The first run's output is kept. | A check that fails on noise is as useless as one that never fails. The real catch only showed because the check was run on real postings. | `evidence/smoke-run-1/`, `3f3ccdd` |
| 9 | 17:28 | Day 1 on the real notes, with the barrier: Shreyash's premortem, forced | It went as predicted. Both watchers read v0000; B's write was rejected as stale, B re-read and compared (no overlap), and wrote v0002 with both watchers' facts. | — | — | `0eed65b`, MEMORY.md section 3 |
| 10 | 17:29 | The planted 99, T2 (the wrong store), T3 (watcher A twice), the injection test | The planted 99 was caught in the JSON and in the Markdown. T2 lost all 302 of A's postings; E9 caught it and halted the run. **Unexpected:** afterwards, `notes verify` saw nothing wrong. T3 withdrew as designed. In the injection test, only the planted posting differed. | — | At the time, this was written up as an inherent limit. Entry 15 shows it was not: it was a missing check. | `5121999`, WATCHERS.md section 3 |
| 11 | 17:30–17:31 | Day 2, live | 13 postings the notes listed answered 404 on their own endpoints: fresh is not true. One Lever lookup timed out after 10 s; that posting stays `not-listed` (one miss), not gone. The live run did not race: B read after A wrote. | — | Whether the watchers race depends on timing; only the barrier makes it certain. | `528aac7`, MEMORY.md section 7 |
| 12 | 17:31–17:32 | Read Day 2's report | For postings already in the notes, the "new" line said "new to the notes, not newly posted". The result was right and the sentence wrong. The test was written first (and failed), then the code was fixed. Day 2's report is left as written. | — | — | `evidence/new-wording-test-before-fix.txt`, `528aac7` |
| 13 | 17:33–17:35 | Tally results for EVIDENCE.md | The "newly posted" check compared dates **as text** across different UTC offsets, which is wrong near a day boundary. It was fixed test-first. No Day 1 or Day 2 result changed: every kept posting's board date is weeks before the previous check. | — | Named clocks are not enough if they are compared as strings. | `evidence/clock-test-before-fix.txt` |
| 14 | 17:36–17:39 | Write the documents | v2's E10 ("byte-identical to the rendering") contradicted section 9 ("imports nothing from the code that wrote the report"). As built, P10 reads every number back out of the Markdown. Logged as v2.1, pending Shreyash's approval. | Changed the plan's text, not its executable part (the approval hashes still match). | A plan can contradict itself and still pass review. | PLAN.md section 13 |

| 15 | 17:41–18:02 | An independent review of `ee1ce0b`: a Claude Code helper agent told to grade as a strict TA, on copies, changing nothing | It found 15 issues, four of them serious:<br>1. **Revision rule 3 was never enforced.** Replaying 2026-11-25 after Day 2 would have turned 13 gone postings back into listed.<br>2. **T2's lost update was not an inherent limit.** It was a missing parent check, and E9's catch had depended on a field the wrong store happened to leave out.<br>3. **check-report covered less than the docs said.** A planted pay claim passed.<br>4. **The location check** excused "remote, but you must live near NYC" when it was one sentence.<br>Also: E5 trusted the filter's own field; P0 never read permissions; P8b was not its own step; two commands wrote outside `runs/`; FRICTIONAL.md had times that do not hold (17:45 in a file committed at 17:39:26), "an hour earlier" for minutes, and "kept during the work"; Shreyash had not verified the criticisms himself. | **Accepted** findings 1–4, 7, 9 and 10 as code fixes, and 8, 11–13 and 15 as document fixes. Findings **5 and 14** are Shreyash's to do. **6**, the push, is pending. **Not changed:**<br>- the folder's size, which is explained;<br>- P8b's automatic second proposal, which is disclosed as a departure from Chapter 12;<br>- the injection text naming "this board", which is disclosed rather than re-run. | Four places in my write-ups called a missing check an inherent limit: README, MEMORY.md, this log and the sign-off draft. A reviewer that reruns the commands finds that kind of overclaim. | `evidence/ta-review-2026-11-30.md` |
| 16 | 18:03–18:10 | Fix the findings test-first, then recheck both days read-only | 12 of 14 new tests failed and then all passed. **Making the runner follow Appendix A's order exposed a dependency the plan never declared.** P4's code read P3's output, but the plan runs P4 first. The code was fixed so the approved plan stays true. A test written before the fix assumed the old E5 inputs and was adjusted; this is recorded. | — | The recheck found no change to any Day 1 or Day 2 claim result, all 32 edges holding, and the T2 notes now failing verify. | `469f417`, `evidence/review-fix-tests-*`, `evidence/recheck-after-review-fixes-2026-11-30.txt` |
| 17 | 18:09–18:13 | Plant a pay number in Day 2's report; rewrite the documents | The planted $99,000 was caught. PLAN.md v2.2 logs the reopened decision (F12) instead of editing v2's sentences. | — | — | `evidence/planted-day2-check-report-output.txt`, PLAN.md section 13 |

| 18 | 2026-12-06, 19:21–19:30 | Day 3, with Shreyash's predictions first | His four choices came from a dialog of Claude Code's questions, with no reasons in the notes. They were committed before the run. The run raced without the barrier, which the fixed code handled (stale, re-read, v0006). The lookup budget (12 for A) ran out before 6 Oscar postings that had dropped off the list could be asked. | — | Prediction 3 missed: 30 new postings, none kept. The kept list has not changed in 11 days. | `a63b7d5`, `runs/20261206-day3-LIVE/`, `evidence/day3-predictions-by-shreyash-2026-12-06.md` |

| 19 | 2026-12-06, the evening, to 20:00 | Shreyash asked for a grade while he wrote his entries. A helper agent graded commit `13ed797` as the TA would, and estimated 96/100 (`evidence/grade-estimate-2026-12-06.md`). | It found a **flaky test**. The T3 race failed in 2 of 17 suite runs: two copies of watcher A could give their barrier files the same name, because macOS's clock ticks coarsely, about 83 ns. Then one file replaced the other, and both copies waited 30 s. It also found stale lines: "five versions" where there are seven; Day 3's "15 more", where one of the 15 had been not-listed; Day 3's lookups missing from SOURCES.md; input row 15; the run table out of order; and the sign-off's "not yet re-run by Shreyash". | Fixed by Claude Code: the process id is now in both barrier names. That run failed 1 of 20 times before the fix and 0 of 30 after (`evidence/t3-flaky-race-before-and-after-2026-12-06.txt`). The stale lines are corrected. The sign-off's text changed, so it needs his signature again. | The rest of what it found is his to write: his own lines on F1 and F2, the five independence calls, and the reason for approving v2.2. | `evidence/grade-estimate-2026-12-06.md` |

**Still unresolved:**
- A notes change that is declared, well-formed and wrong. Undeclared ones are caught now.
- Whether `os.link` is atomic on a network file system or between machines.
- "Still listed" for Ashby postings.
- The checks and the producers share an author (Claude Code).
- No check here reads a source outside the employer's own board.
