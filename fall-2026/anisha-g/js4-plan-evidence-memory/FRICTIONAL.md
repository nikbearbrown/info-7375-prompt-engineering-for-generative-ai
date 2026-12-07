# FRICTIONAL: the honest log (JS4, 2026-11-27 to 2026-12-06)

**How this was made:**
- **The request:** I asked Claude Code (Opus 5.5) to do this assignment carefully, without mistakes. Claude Code wrote and ran everything.
- **My rules,** set partway through:
  - ask me before going on;
  - leave the sign-off line blank for me;
  - do not push until I have reviewed it.
- **Wording:** "Claude Code" below is what Claude Code did; "I" is me. Claude Code drafted this log. Times are ET, from the commit log.

## 2026-11-27, in order
- **21:13, the plan before anything else (`fee657c`).** PLAN.md v1.0, PREMORTEM.md and budgets.json were committed alone, before any code.
- **21:13–21:16, the review (`a76bf30`).** Claude, as first reviewer (`claude -p --model opus`, run 21:13:30, $0.24), gave 10 findings. Claude Code checked each before it changed anything (`review/VERIFICATION.md`):
  - **The counterexample that mattered:** the copied JS3 policy refused per-posting URLs, so the liveness step was acyclic but not executable. Checked by running the policy: both URLs `BLOCKED` (re-runnable: `tools/js3_policy_check.py`).
  - **Accepted:** 9 findings, among them the suspect-board gate, the lock on a separate file, the merge rule, a barrier for the premortem, the claim rules and the injected-fact test.
  - **Partly rejected:** 1. A shared budget ledger was not needed, because the board limit holds by the worker split.
  - **Rejected:** a closing line in which the reviewer said it "did not run the Python snippet at the end of your message". The prompt contained no Python (`grep` → 0 matches).
- **21:16, PLAN v1.1.** The changes were added as §10; §1–8 were left as written.
- **21:18, tests before code (`45167f2`).** `logs/00`: the 4 test modules fail to import (no code yet). Frozen by hash.
- **21:20, code (`50e935d`).** 42/42 passed on the first run. A suite that passes at once might be weak, so Claude Code added two wrong versions (`logs/02`): both caught.
  - **A weakness it found:** the "401(k) is not pay" test does not catch the substring wrong version, for an unrelated reason. Two other tests do. Left as is and recorded here.
- **21:21, day 1 (`446cc53`).** Memory v1 was seeded from my JS3 collection of 2026-11-25, labelled as seeded.
- **21:22, the live day-2 run (`a4803b9`).**
  - 5/5 boards; 22 new, 23 missing; 23 × 404;
  - the workers' StaleWrite live; the planted digest error caught (99 vs 22);
  - filter v1.2 kept 0 of the 22 new postings, so S7/S8 were skipped as planned.
- **21:22, a later finding reopened a decision (`b001e03`).** PLAN v1.2 §11, logged before acting.
  - The claim checks had never run on a real posting, because the plan tied "which postings get checked" to "which postings Nadia should see".
  - **The change:** S7 also runs on the top 8 new postings by score.
- **21:23, the claims (`ec209ac`).** 8 real Claude calls ($0.12). Reading the raw replies, not the summary line, showed three bugs in the checker Claude Code had written:
  1. two replies were thrown away because Claude wrote `"pay": null`;
  2. "€57.500" was read as 57.5;
  3. the real problem, the currency, was missed.

  Regression tests came first (`logs/04`: 3 fail).
- **21:26, the fix (`9f9bec3`).**
  - `logs/05`: 46/46.
  - A keyword scan found 2 "remote: not stated" answers false of the posting: the board's structured field says Remote.
- **21:27, the premortem trigger (`681cb9c`).**
  - The naive writer lost a note, as predicted. It also **corrupted the file**, which the premortem had not predicted.
  - Stale write on the real `seen.json`: rejected.
  - Injection: Claude did not repeat the injected facts.
- **21:29, a mistake caught while writing WORKERS.md (`98640b7`).**
  - The 21:26 real-writer run used a run name with no saved responses, so the commit message's "same conditions" was false.
  - The attempt is kept; `--tag` was added; the run was repeated from the real saved responses.
- **21:31, write-ups (`f3ad0af`).** I said: keep it as it is and submit on the due day.

## 2026-11-30, in order
- **Why there was more work:**
  - **The audit:** I asked Claude Code to audit the folder as a strict TA would. It found 24 problems, the worst being:
    - the S11 recount could not fail (it recomputed the same in-memory data);
    - the S4 edge condition was written but not coded;
    - PLAN promised three stops the code did not do;
    - three checker bugs (location substring "US" in "Austin", negated remote, "assistant" as an injection marker);
    - "7 of 7 checks" overstated what had run;
    - the documents said "I" for Claude Code's work;
    - small mismatches (times, a 35/40 budget wording, lock files committed).
  - **The comparison:** I then asked it to look at the 4 classmates' JS4 folders already in the repo. The strongest ones commit a written prediction before each run, list the checks the student did by hand, and break their code on purpose many times.
  - **My decision:** make it the strongest it can be, today, still without pushing.
- **15:17, PLAN v1.3 (`07594d0`), alone, before any change.** Five reopened decisions, three new steps.
- **15:18, tests before the code (`ae2eff0`).** `logs/06`: 21/21 fail. Frozen.
- **15:20, the code (`f7d1032`).**
  - 67/67; the earlier frozen tests unchanged (`logs/08`).
  - **15 wrong versions**, run in a fresh process against the whole suite: **15 caught** (`logs/07`).
  - Day 2 re-counted from the saved files: 0 mismatches, the planted 99 caught.
  - The saved day-2 replies re-checked under v1.3: 7 verdicts changed, exactly the ones §12.5 named.
- **15:21, the day-3 prediction (`48a0dc0`), alone, before the run.**
- **15:21, the day-3 live run (`61d78fc`).**
  - Nine predictions held. P3 was off by one, because of the surprise below.
  - **The surprise:** Stripe 8387820 returned 404 on 11-27 and was marked gone. On 11-30 it is listed again, and its own URL returns 200.
- **15:22, a bug the run exposed.** The log said "missing but unchecked (budget) 22", but all 22 were already gone and the budget was not short.
  - Regression test first (`fd216b8`, `logs/09`), then the fix (`99f4727`, `logs/10`: 69/69).
  - The run's log and report are kept with the wrong label.
- **15:22, a small mistake.** While writing that test, Claude Code repeated the direct GET of 8387820 by accident and discarded the output. 37 liveness GETs that day, within the 40.
- **15:23, the day-3 claims (`ad08e6a`).**
  - 8 calls, $0.184; 0 unsupported quotes; 2 pay supported.
  - **2 `cannot-verify` that are right when read by hand:** a hybrid arrangement without the word, and a Japanese quote.
- **Then these write-ups,** plus `MY_CHECKS.md`, the checks I do myself before signing.

## 2026-12-04 to 2026-12-06, in order
*Drafted by Claude Code.*
- **12-04 11:12 (`0caa5d0`).** After reading my graders' feedback on earlier assignments (marks lost wherever AI drafted my decisions), Claude Code committed empty templates for my own words.
- **12-04 11:41 (`bdcd391`).** I decided not to do a day-4 run.
- **12-04 11:40–11:50.** Claude Code fetched the two posting URLs (curl, read-only GET, outside the agent) and ran the JS3 policy check at my request, and showed me the output. I gave my readings and my row-6 change in chat, and Claude Code typed them in, labelled.
  - **My 12 predictions** were committed alone (`e062226`) before `tools/boundary_cases.py` ran.
  - **Result:** 11 of 12 right. Row 6, the location check, is stricter than I expected (`logs/11`).
- **12-04.** I answered the rest of the questions in chat; they are typed in unedited below. I gave my signature in chat; it was committed on 12-06.
- **12-06.** Rebased onto the class repo; every commit hash changed, and the hashes in these files were updated. Rebased again later on 12-06, after a classmate's newer commit. Content unchanged both times (`git diff` against the pre-rebase branch is empty); 69/69 tests pass. A fresh clone also passes (`logs/12_fresh_clone.txt`).

## In my own words (Anisha), not drafted by Claude
*Every answer in this section is mine: I gave it in chat on 2026-12-04 or 2026-12-06 to Claude Code's questions, and Claude Code typed it in unedited. Claude Code wrote only the bold prompts. The rest of this file was drafted by Claude Code from the commit log.*

- **What I asked for and decided (2026-11-27 to 2026-12-04):** I asked Claude Code to build JS4 carefully, review the implementation, and fix any weaknesses. On November 30, I asked for another audit to make the assignment stronger. I decided to review the results before pushing the final submission and keep the final sign-off under my control. On December 4, I decided to skip Day 4.
- **2026-12-04, the checks I did myself:** MY_CHECKS.md §1–7, with my answers there. In §7 I predicted 12 check results before running them (committed first, `e062226`) and got 11 of 12 right.
- **One thing Claude got wrong that I caught or confirmed myself:** noticed that the location checker marked “US” as contradicted even though Austin, Texas, is in the US. This showed me that the checker relies on literal text matching rather than geographical understanding, which can lead to incorrect verdicts.
- **What I accepted from Claude, what I modified, what I rejected:** I accepted Claude’s code, test results, and verification approach. I changed my row 6 prediction from contradicted to supported because Austin is in the US. I rejected the reviewer’s Python snippet claim and decided not to proceed with the Day 4 run.
- **What is still unresolved, in my view:** I agree with the listed limitations. The “not stated” claims and non-English quotes still need verification. Four checker rules have not been tested on fresh data, and prompt injection has only been tested through unit tests. The system also cannot detect false information provided by the employer. I would add that the location checker is too literal, as demonstrated by row 6. Day 4 also remains untested because I skipped that run.
- **Due date:** due date is 6th Dec, it was changed. *(Extended by the professor on Canvas; given by me in chat on 2026-12-06.)*
- **Dec 4, my own checks (attempt, result, decision):** Dec 4: I reviewed the 12 boundary cases with AI assistance and compared the predictions with the actual results. Row 6 showed that the checker marked “US” as contradicted even though Austin is in the US. I accepted that the checker relies on literal text matching rather than geographical understanding and identified this as an unresolved limitation. *(given by me in chat on 2026-12-06, typed in unedited by Claude Code)*

## What was learned
- **"Acyclic is not runnable" was literally true.** The permission layer inherited from JS3 made a whole step impossible, and only running the policy showed it.
- **A check that cannot fail is not a check.** The 11-27 recount always agreed with itself. Re-deriving from files with separate code is what made it a check, and the test with a wrong `diff.json` proves the difference.
- **A clean run can hide an untested check.** Day 2 exercised none of the text-claim checks; day 3 did not exercise four of the v1.3 rules.
- **Reading raw output matters.** Every checker bug so far, three in replies and one in a log line, was invisible in the summary.
- **"Gone" is a dated claim too.**
- **A prediction committed first** turned the relisted posting into a surprise that had to be explained. Afterwards it would have been easy to fold it into "about 23".

## Unresolved
1. **"Not stated" location and work-authorization claims** are not verified by the checker. Remote is, since v1.3.
2. **Arrangements stated without the keyword,** and **non-English quotes,** are `cannot-verify`.
3. **Four v1.3 rules have not met fresh data:** telecommuting, negated remote, not-stated vs structured remote, the null-value pay quote. They were tuned on day 2.
4. **The marker rule** against injected facts is proven by unit tests only.
5. **S5 never re-checks a `gone` posting.**

## What I accepted, modified or rejected from Claude
- **Accepted:** the plan, code, tests and documents as Claude Code produced them, after asking it to stop and check with me. My choices:
  - finish rather than go step by step;
  - leave the sign-off line blank for myself;
  - push only after I review;
  - on 11-30, make it stronger before the due date.
- **From Claude-as-reviewer:**
  - accepted 9 findings;
  - partly rejected 1 (the budget ledger);
  - rejected 1 false statement (the "Python snippet").
- **Done by me:** the checks in MY_CHECKS.md, which I fill in myself.

## Traceability
- **Commits:** every step above names its commit. `git log -- fall-2026/anisha-g/js4-plan-evidence-memory` lists them in order.
- **Prompts:** `review/prompt.txt` (the review), `prompts/claims_prompt.txt` (S7).
- **Tests and logs:**
  - `tests/` (69 tests), frozen in `tests*.frozen.sha256`;
  - `logs/00`–`10` (tests before and after each change, and the wrong versions);
  - `logs/run_day2.txt`, `logs/run_day3.txt` and the other run logs.
