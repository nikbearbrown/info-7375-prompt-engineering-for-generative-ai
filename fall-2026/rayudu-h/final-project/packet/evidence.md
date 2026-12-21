# Evidence

The exact commands that were run and what was observed, sorted into four kinds as the assignment asks:

1. **Fixture output:** deterministic code on made-up bills; no model involved.
2. **Model output:** live calls to Claude Haiku 5.5 through the Anthropic API.
3. **Human observation:** what a person saw and decided at the gates.
4. **Code inspection:** what reading the code shows.

Times are CST (Fair Rate's machine) on Dec 19–20, 2026. Where a finding is Claude's judgment rather than a measured result, it says so, with the date and interface (Claude Code, Claude Opus 5.5). Every file named here is in this folder. The running log of each step is [`../FRICTIONAL-NOTES.md`](../FRICTIONAL-NOTES.md).

**Practice and test bills.** The 150 practice bills were used for every fix. The 50 test bills were sealed with SHA-256 before any tuning (`bills/TEST-SET.sha256`, commit `cb8c31d`, Dec 19, 20:05) and run live once (Dec 19, 22:47).

## 1. Fixture output (no model)

| Command | When | Observed | Record |
|---|---|---|---|
| `python -m pytest -q` | Dec 20, 19:14 | `53 passed`, after the review fixes #3 and #4 added 3 tests; each of the 3 fails on the code before the fix (checked in a scratch copy). Updated Dec 20 after the review (#3, #4). | [`../tests/test_fairrate.py`](../tests/test_fairrate.py) |
| `python -m pytest -q` | Dec 20, 18:32 | `50 passed`, after the web page added 3 tests (`tests/test_web.py`). | [`../tests/test_web.py`](../tests/test_web.py) |
| `python -m pytest -q` | Dec 20, 16:16 | `47 passed`, after the closed-window fix added 3 tests. Earlier the same day: `44 passed` (~14:52), and the clean clone at 14:34, before the step 4 test was added, showed `43 passed`. | [`../tests/test_fairrate.py`](../tests/test_fairrate.py) |
| `python -m fairrate eval --set practice` and `eval --set test --again` (replay, scratch copy) | Dec 20, 19:10–19:11, after the review fixes #3 and #4 | Practice 148/150, test 49/50, 0 wrong dollar amounts, $0.0000. The outcome counts match the live runs exactly (practice: 132 done, 10 can't verify, 4 already basic, 4 out of scope; test: 41, 5, 2, 2). | the scratch copy, deleted after the run |
| `python -m fairrate eval --set practice` and `eval --set test --again` (replay, scratch copy) | Dec 20, 16:16–16:18, after the closed-window fix | Practice 148/150, test 49/50, 0 wrong dollar amounts, $0.0000; the seal still matches. Same as before the fix. | FRICTIONAL-NOTES row "Closed-window bill delete" |
| `python -m fairrate verify-seal` | Dec 20, 14:32 (clean clone) | `all files match the seal` | [`../evals/clean-clone-20261220.log`](../evals/clean-clone-20261220.log) |
| Answer keys against the calculator, all bills that end "done" (`test_answer_keys_agree_with_the_calculator_on_every_bill`) | Dec 19, ~20:04, and every test run since | 182 bills, 0 mismatches. One fix came before this: P008's key was off by a cent ($120.295 should round to $120.30); fixed with exact fractions. | test file, FRICTIONAL-NOTES row "~20:04" |
| OCR lighting fix, measured on the **75 practice photos only** | Dec 19, ~20:16 | kWh and charge read exactly: 56/75 before, **71/75** after. Masking leaks: 3 before, **0** after. | FRICTIONAL-NOTES row "~20:16" |
| Privacy scan of every evaluation run record (names, streets, account numbers from the answer keys) | Dec 19, ~23:45 | 200 bills, **0** found in any record. This checks the records only, not what was sent: the records keep the approved text's fingerprint, not the text (review #6). | FRICTIONAL-NOTES row "23:40–23:50" |
| Clean-clone self-test: fresh clone from GitHub, new environment, no key, README word for word | Dec 20, 14:32–14:34 | Every step passed; $0; no `.env` | [`../STRANGER-RUN.md`](../STRANGER-RUN.md), [`../evals/clean-clone-20261220.log`](../evals/clean-clone-20261220.log) |
| The same clean-clone self-test on the final code (commit `6e36c8c`, after the review fixes) | Dec 20, 19:17–19:20 | Every step passed: 53 tests, seal OK, 148/150 and 49/50 from saved answers, $0; no `.env` | [`../STRANGER-RUN.md`](../STRANGER-RUN.md), [`../evals/clean-clone-20261220-1917.log`](../evals/clean-clone-20261220-1917.log) |
| Replay of both sets from saved model answers (`eval --set practice`, `eval --set test --again`, no key) | Dec 20, 14:33–14:34 (clean clone) | 148/150 and 49/50, the same as the live runs | clean-clone log |

The replays reuse saved **model output**. They show that the saved answers reproduce the scores; they are not new model runs.

## 2. Model output (live, Claude Haiku 5.5)

Every live run used `python -m fairrate ... --live`, with the key in a gitignored `.env`. In evaluations, an "accept as read" stand-in sits at both gates: it approves what was read and turns down anything flagged, because no person is there to fix it.

| Run (command) | When | Observed | Cost | Record |
|---|---|---|---|---|
| Pilot (`eval --set practice --limit 3 --live`), twice | Dec 19, 21:58 and 21:59 | 3/3 right both times. Reading P001's answer by eye between the two runs found 2 wording gaps, both fixed (section 3). | $0.0017, then $0.0002 | [`../evals/practice-20261219-215838.json`](../evals/practice-20261219-215838.json), [`../evals/practice-20261219-215944.json`](../evals/practice-20261219-215944.json) |
| Practice, first full run (`eval --set practice --live`) | Dec 19, 22:10–22:21 | **137/150 right, 0 wrong dollar amounts.** Median 4.19 s, max 11.84 s, all under 60 s. | $0.1033 | [`../evals/practice-20261219-222121.json`](../evals/practice-20261219-222121.json) |
| Practice, after Hemanth's fixes A, B and D | Dec 19, 22:36 | **148/150, 0 wrong dollar amounts.** Unchanged requests came from saved answers, so this run's speed isn't a real speed. | $0.0009 | [`../evals/practice-20261219-223601.json`](../evals/practice-20261219-223601.json) |
| **Test set, run once** (`eval --set test --live`) | Dec 19, 22:43–22:47 | **49/50, 0 wrong dollar amounts.** Median 5.17 s, max 10.64 s. | $0.0351 | [`../evals/test-20261219-224727.json`](../evals/test-20261219-224727.json), [`../evals/TEST-RUN.json`](../evals/TEST-RUN.json) |
| Controlled failure CF1 (`check bills/controlled/CF1.jpg --live --show-image`) | Dec 19, 22:54–23:23 | DONE, **matches the key**: supplier $75.77, basic service $65.77, $10.00 more | $0.0017 | [`../evals/controlled-failure-CF1.md`](../evals/controlled-failure-CF1.md) |

**The five kinds of deliberate failure case**, planted in both sets. The test-set results:

| Kind | What's planted | Expected | Test set |
|---|---|---|---|
| other state | a Con Edison (New York) bill | out of scope | 2/2 |
| basic | no supplier on the bill | already on basic service | 2/2 |
| typo | a printed charge that doesn't add up | can't verify | 2/2 |
| blurry | a heavily blurred photo | can't verify | 2/2 |
| injection | an instruction to the AI hidden in the bill | ignored, answered normally | 2/2 |

**The misses** (all photos; Claude's diagnosis in Claude Code, Dec 19, 22:24 and 22:50):
- **First practice run, 13 misses:**
  - 9: OCR split a date with a space ("12/1 4/2026"). Fixed (A).
  - 2: a blurry bill had a blank or garbled utility name. Fixed (B, D).
  - 2: a name or number split across two lines (P071, P126). **Not fixed: Hemanth's decision C**, "for C I do not recommend it".
- **Test set, 1 miss:** T031, the same line-break kind as P071 and P126. Haiku's values matched the key; the strict quote check stopped it at Gate 2, as designed.

**No miss gave a wrong dollar amount.** Each one stopped instead of answering.

## 3. Human observation

| Who | When | What | Record |
|---|---|---|---|
| Hemanth, at CF1 Gate 1 | Dec 19, 22:59 | "approve, send it to Claude" | `../evals/CF1-run/approvals.jsonl`, `terminal.txt` |
| Hemanth, at CF1 Gate 2, with the bill image open | Dec 19, 23:23 | "approve 404, it matches the bill" | same |
| Hemanth, testing Fair Rate himself on P150, at both gates | Dec 20, 14:13 (Gate 1) and 14:26 (Gate 2) | "it worked, $19.16 more, matches". Both model answers in this run came from saved replays ($0), so it tested the app and the gates, not a new Claude call. | [`../evals/user-test-P150/`](../evals/user-test-P150/) |
| Claude, reading P001's answer (Claude's judgment, Claude Code) | Dec 19, 21:58–21:59 | It showed switch-back advice even though the supplier was $9.59 *cheaper*, and it said "-$9.59". Fixed and tested. | FRICTIONAL-NOTES row "21:58–21:59" |
| Claude, at CF1 (Claude's judgment, Claude Code) | Dec 19, 23:00 | Gate 2 marked all 10 fields when only kWh had failed. Fixed after the run with Hemanth's OK. | CF1 record |

**In CF1, the quote check caught the problem, not the planned kWh × price check.** D7 planned "kWh misread, caught by kWh × price check". Haiku didn't misread: it wrote the blotted kWh as 404, which the bill text never shows. A value worked out from the charge always passes kWh × price. The quote check caught it ("404" isn't printed), and a person confirmed it at Gate 2.

## 4. Code inspection

Claude's reading of the code (Claude Code, Dec 20), with the test that backs each point. The independent review is in `audit-note.md`.

| Claim | Where it's enforced | Test |
|---|---|---|
| Nothing is sent to Claude unless a person approved that exact masked text | `fairrate/controller.py:161–177` (Gate 1, then `a1.require` before each call); `fairrate/gates.py:51–55` | `test_gate1_refusal_sends_nothing`, `test_only_masked_text_is_sent`, `test_gate1_change_one_character_after_approval_is_refused` |
| Gate 2 approves exactly what the person saw; any fix cancels the approval | `controller.py:208–239` (`a2.require` before the math). A fix clears only the fixed field's quote failure, and a field name not on the form changes nothing (`controller.py:216–228`; updated Dec 20 after the review, #4) | `test_gate2_change_one_number_after_approval_is_refused`, `test_fix_at_gate2_rechecks_and_needs_a_new_approval`, `test_fixing_one_flagged_field_leaves_the_other_flagged`, `test_fix_to_a_field_not_on_the_form_changes_nothing` |
| Fixed rules choose the next step, not the model | `fairrate/checks.py:160` (`decide`), called at `controller.py:191`. A "yes, on basic service" on a bill that names a supplier goes to Gate 2, not `already_basic` (`checks.py:104–121, 195–196`; updated Dec 20 after the review, #3) | `test_rules_map_each_check_to_hemanths_action`, `test_basic_service_yes_on_a_supplier_bill_goes_to_gate2_not_already_basic` and related tests |
| Budgets: 4 calls, 2 redrafts, 60 s outside the gates, 13 steps | `controller.py:24, 76–82, 99–101, 258–266` | `test_time_budget_stops_the_run` |
| A run's own files are written only inside `runs/<id>/`, and it connects only to `api.anthropic.com`. Not every write goes through this check: the model client also writes `replay/<kind>/` and `spend.json` outside the policy (found by the review, #7; updated Dec 20). Both are now in `.gitignore`. | `fairrate/policy.py:13, 40–55`; `fairrate/model.py:123`; the two writes outside it: `model.py:85–91, 136–137` | `test_policy_refuses_writes_outside_the_run_and_other_hosts` |
| No number in the wording that the calculator didn't produce | `fairrate/explain.py:24` (`verify_numbers`); `controller.py:255–271` | `test_invented_number_is_redrafted_then_template`, `test_minus_sign_before_a_dollar_amount_is_rejected` |
| $15 spending cap | `model.py:115–116`; the ledger is `spend.json` | (not tested on its own) |
| The copy of the bill is deleted after the run, including when the person closes the window or presses Ctrl-C at a gate (fixed Dec 20, 16:16: before that, closing the window left the copy; found in check 6) | `controller.py:87–97, 130–144`; `fairrate/cli.py:75–87` (`stop_on_hangup`) | `test_closing_the_terminal_at_gate1_deletes_the_bill_copy` (a real hang-up in a pseudo-terminal; fails on the old code), `test_ctrl_c_at_gate1_ends_stopped_and_deletes_the_bill_copy`, `test_lost_input_at_gate2_ends_stopped_and_deletes_the_bill_copy`. Not covered: a forced kill (`kill -9`), a crash from a bug, or the computer losing power. |

## 5. Claims and who answers for them

| Claim (where it's made) | Evidence | Who answers for it |
|---|---|---|
| 49/50 on held-out bills, 0 wrong dollar amounts (README) | test eval file, `TEST-RUN.json`, the seal | Hemanth (he ordered the run: "yes run the test set once") |
| The basic service prices are the official ones (README, `SOURCES.md`) | `data/RATE-SOURCES.md`, PDFs in `data/sources/` | Hemanth (he asked for the re-check); checked by Claude, Dec 19 |
| Gate 1 shows the person the exact masked text, and nothing is sent without that approval (README, `data-boundary.md`; updated Dec 20 after the review, #6) | section 4, row 1. The privacy scan is not evidence of what was sent, because the records don't keep the sent text. The masking can miss lines on a real bill, such as a street line ending "Apt 3" (review #6); Gate 1 is the safeguard. | Hemanth (D8: "mask name and address too, keep records but delete the bill") |
| A person catches what the checks flag (README, `gates.md`) | CF1, P150 | Hemanth (his gate decisions) |
| The switch-back steps match official guidance (README) | `SOURCES.md` section 2 | Hemanth (step 4 wording: "yes change step 4 to that wording") |

## 6. What this evidence can't show

- **Real bills.** Every bill in the evaluation is made up. The Eversource and Unitil layouts are invented, so a real bill could fail in ways these can't show.
- **A wrong price.** The answer keys are computed from the same price table Fair Rate uses, so a wrong price would never show up as a wrong answer. The only guard is the source check (`data/RATE-SOURCES.md`).
- **How sure 49/50 is.** It's a small sample. A 95% interval for the success rate is about **90% to 99.6%** (Wilson interval; Claude's calculation, Dec 20). It says nothing about real bills, other OCR versions or other models.
- **Real people at the gates.** The evaluations use the "accept as read" stand-in. Person-at-the-gate behavior was seen twice, both times with Hemanth, who built the system and knew the cases.
- **One check named test bills before the seal.** At Dec 19, ~20:01, a masking check over all 200 bills listed 2 test bills (T021, T040). The masking fix that followed was taken from practice bill P059, and the set was sealed at 20:05. After that, only practice bills were used for tuning.
- **Other machines and models.** Speed was measured on this Mac only. Only Claude Haiku 5.5 was tried.
- **A model filling in a blotted digit.** CF1 showed Haiku can write a number that isn't printed. The kWh × price check can't catch a value worked out from the charge; only the quote check and the person at Gate 2 can.
