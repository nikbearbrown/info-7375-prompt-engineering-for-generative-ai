# FRICTIONAL: the honest log (JS4, 2026-11-27)

**How this was made:** I asked Claude Code (Opus 5.5) to do this assignment carefully, without mistakes. Claude wrote and ran everything. I set three rules partway through: ask me before going on, leave the sign-off line blank for me, and do not push until I have reviewed it. Times below are ET from the commit log.

## What happened, in order
- **21:13, the plan before anything else (`509b48e`).** PLAN.md v1.0, PREMORTEM.md and budgets.json were committed alone, before any code.
- **21:13, the review.** Claude, as first reviewer (`claude -p --model opus`, $0.24), gave 10 findings. Each was checked before it changed anything (`review/VERIFICATION.md`):
  - **The counterexample that mattered:** the copied JS3 policy refused per-posting URLs, so the liveness step was acyclic but not executable. It was checked by running the policy: both URLs `BLOCKED`.
  - **Accepted:** 9 findings, the most consequential being the suspect-board gate, the lock on a separate file, the merge precedence rule, a barrier for the premortem, currency/number/negation rules, and the injected-fact test.
  - **Partly rejected:** 1. A shared budget ledger was unnecessary, because the board limit holds by the worker split.
  - **Rejected:** a closing line in which the reviewer said it "did not run the Python snippet at the end of your message". The prompt contained no Python (`grep` → 0 matches). The reviewer described something that was not there.
- **21:16, PLAN v1.1 (`62b53a1`).** The changes were added as §10. §1–8 were left as written.
- **21:18, tests before code (`56b98f2`).** `logs/00`: every module fails to import (no code yet). The tests were frozen by hash.
- **21:20, code (`3753f53`).** 42/42 tests passed on the first run. A suite that passes at once might be weak, so I added two wrong versions (`logs/02`): both are caught.
  - **A weakness I found:** the "401(k) is not pay" test does **not** catch the substring wrong version. That wrong version happens to miss "401000" for another reason (it only replaces a capital K). Two other tests catch it. I left the test as it is and recorded it here.
- **21:21, day 1 (`6bda432`).** Memory v1 was seeded from my JS3 collection of 2026-11-25, labelled as seeded, not re-fetched.
- **21:22, the live day-2 run (`62b76da`).**
  - 5/5 boards ok;
  - 22 new, 23 missing;
  - all 23 missing returned 404 on direct GET;
  - the workers' stale write was rejected live;
  - the planted digest error was caught (99 vs 22).
  - **Filter v1.2 kept 0 of the 22 new postings,** so S7 and S8 were skipped, as planned.
- **21:22, a later finding reopened a decision (`04fb3e2`).** PLAN v1.2 §11 was logged **before** acting on it. The claim checks had never run on a real posting, because I had tied "which postings get checked" to "which postings Nadia should see". From now on S7 also runs on the top 8 new postings by score, labelled `not shortlisted`.
- **21:23, the claims and my checker's mistakes (`f9df73f`).** 8 real Claude calls ($0.12). Reading the raw replies, not the summary line, showed three problems in **my** code:
  1. 2 replies were thrown away because Claude wrote `"pay": null`.
  2. A European "€57.500" was read as 57.5.
  3. The real problem in that claim, the **currency** (EUR reported as a USD number), was missed.

  Regression tests came first (`logs/04`: 3 fail).
- **21:26, the fix (`9cb3703`).** `logs/05`: 46/46. The saved replies were re-checked with no new calls. A keyword scan of Claude's "not stated" claims found that 2 "remote: not stated" answers are false of the posting: the board's structured field says Remote, and Claude never sees that field.
- **21:26, the premortem trigger (`2dcfe92`).** The naive writer lost a note, as predicted. It **also corrupted the file**, which I had not predicted. The trigger crashed my summary printer, which I then fixed without re-running, to keep the evidence.
  - Stale write on the real `seen.json`: rejected, file unchanged.
  - The injection test: Claude did not repeat the injected facts.
- **21:29, a mistake I caught while writing WORKERS.md (`8131a3b`).** The 21:26 real-writer premortem run used a run name with no saved responses, so every board was `failed`. The commit message for `2dcfe92` claimed "same conditions", which was false. I kept that attempt, added `--tag` so replays cannot overwrite a live log, and re-ran from the real saved responses: StaleWrite, then v2, both notes kept.

## What I checked, changed or learned
- **"Acyclic is not runnable" was literally true here.** The plan's order was fine. The permission layer, inherited from JS3, made a whole step impossible, and only running the policy showed it.
- **A clean run can hide an untested check.** The day-2 run was correct and still exercised none of the text-claim checks.
- **Reading raw replies matters.** Every problem in the claims was invisible in the one-line summary.
- **My premortem was right about the failure, and too mild about how bad it would be.**

## Unresolved
1. **My checker does not verify "not stated" claims.** The keyword scan is a separate, manual step.
2. **A pay quote with a null value is not flagged** (Klaviyo 8215613003).
3. **The marker rule against injected facts is proven by unit tests only.** Claude ignored the one live injection.
4. **The pending-delta path** (a second StaleWrite in S9) exists in code but was never triggered or tested.
5. **The remote check is too literal:** "50% Telecommuting permitted" is real support for "hybrid", and my check can't see it.

## What I accepted, modified or rejected from Claude
- **Accepted:** the plan, code, tests and documents as Claude produced them, after asking it to stop and check with me. I chose to finish (not step by step), to leave the sign-off line blank for myself, and to push only after I review.
- **From Claude-as-reviewer:**
  - accepted 9 findings;
  - partly rejected 1 (the budget ledger);
  - rejected 1 false statement (the "Python snippet").
- **Not yet independently re-done by me:** the checks in `review/VERIFICATION.md` and the runs. I read their outputs; I did not re-run them by hand.

## Traceability
- **Commits:** every step above names its commit. `git log -- fall-2026/anisha-g/js4-plan-evidence-memory` lists them in order.
- **Prompts:** `review/prompt.txt` (the review), `prompts/claims_prompt.txt` (S7).
- **Tests and logs:**
  - `tests/` (46 tests), frozen in `tests.frozen.sha256` and `tests.regression.frozen.sha256`;
  - `logs/00`–`05` (tests before and after);
  - `logs/run_day2.txt` and the other run logs.
