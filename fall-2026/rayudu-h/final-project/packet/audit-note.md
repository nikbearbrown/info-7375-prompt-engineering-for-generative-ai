# Audit note

> **Authorship.** Claude Code (Opus 5.5) drafted this note on Dec 20, 2026 from the records. Hemanth's own words are in quotation marks, copied exactly. Where his reasons were asked for and not given, the note says so. It does not supply reasons for him.

## 1. Predictions, before the review

Recorded at **18:05 CST**, before the review started at 18:06. The `FRICTIONAL-NOTES.md` row with them was committed first (795f0378); the reviewer was told not to open that file.

Hemanth: "I dont think outsicde reviewer will criticize, and if he does it should be only about the massachisetts only and people are not aware they can switch their electricity service."

| # | Predicted finding | Location given | Reason given |
|---|---|---|---|
| P1 | Massachusetts only | none | none |
| P2 | People are not aware they can switch their electricity service | none | none |
| (P3) | Lesson 15 asks for three. Hemanth: "only two, start the review" | | |

## 2. The review

- **Reviewer:** a fresh Claude Code subagent (`feature-dev:code-reviewer`, Opus), with read and search tools only.
- **What it was barred from:** `FRICTIONAL-NOTES.md`, `.env` and `runs/`.
- **What it had:** none of the build conversation. Its prompt is in [`../evals/review-20261220/prompt.md`](../evals/review-20261220/prompt.md).
- **Output:** **12 findings**, returned at about 18:15 and saved verbatim in [`../evals/review-20261220/review.md`](../evals/review-20261220/review.md).

### How the predictions compared

- **"won't criticize":** wrong. There were 12 findings, three of them rated high.
- **P1, Massachusetts only:** not raised as a flaw. #5 touches the region, but only how Eversource East and West are told apart, not the one-state scope.
- **P2, people not aware they can switch:** not raised. A reviewer reading code cannot reach this one (see §5).
- **What the predictions missed:** both were about the product's reach. All 12 findings were about whether the build does what its documents say: missing files, an unreadable controlled failure, gate paths, privacy wording, and stale docs.

## 3. Each finding: Hemanth's verdict and what was done

**Hemanth's verdict on all 12** (18:27 CST): "all real, agree with your suggestions". So there are no false positives. Claude had suggested *fix* or *record as a limit* for each finding, and he accepted those suggestions. Reasons per finding were asked for and **not given**.

Claude re-checked #2, #3 and #7 before showing them to him (by viewing CF1.jpg, reading `checks.py:104`, and running `git ls-files replay`).

| # | Finding (short) | Verdict | Revise / defend / acknowledge | What was done |
|---|---|---|---|---|
| 1 | FRICTIONAL.md, recording, sign-off and driver's seat missing | real | **Revise** | Added: [`../FRICTIONAL.md`](../FRICTIONAL.md), plus sign-off and driver's seat in [`transfer-reflection.md`](transfer-reflection.md). The recording link, filename and SHA-256 are in the README. |
| 2 | CF1 image hides the first kWh digit, so "checked against the image" can't be true | real | **Revise + acknowledge** | Stated in §4 below: 404 was confirmed by the printed charge ($75.77 ÷ $0.18754), not by eye. The fix → re-check → new-fingerprint path *did* later run with a person (17:14, below), but on the same unreadable digit. |
| 3 | The model's "already on basic: yes" can end a run without Gate 2 | real | **Revise** | **Fixed** (`checks.py`): a "yes" on a bill that names a supplier is now a conflict flagged at Gate 2, not `already_basic`. Keyed on the supplier *name* only, because on 6 saved basic bills the model put the basic price in the price field. A test was added, and replays are unchanged (148/150, 49/50). |
| 4 | A Gate 2 fix clears the other fields' quote flags; field name not validated | real | **Revise** | **Fixed** (`controller.py`): only fields the person fixed lose their flag. A field name not on the form changes nothing and is recorded as `fix_ignored`. 2 tests were added. |
| 5 | Eversource East/West chosen from the company-name text only | real | **Acknowledge** | Recorded as an open limit (README "What it covers"; transfer reflection) |
| 6 | README masking claim too absolute; privacy evidence can't see what was sent | real | **Revise** | **Wording fixed:**<br>• README line 3 now says Fair Rate masks and *shows you the exact text* at Gate 1.<br>• A README masking limit names two lines it misses ("Apt 3" street line, "BOSTON MA 02115"); Claude re-ran `mask()` on both and confirmed it.<br>• The evidence scan row says it checks the records only.<br>The masking itself is unchanged. |
| 7 | `replay/` and `spend.json` written outside the permission policy; `replay/` tracked by git | real | **Revise** | **Fixed in git, documented in code:**<br>• `replay/` is now gitignored; the 400 saved answers stay tracked.<br>• The writes still bypass the policy. This is now stated in the README, the action surface map, the data boundary and `policy.py` (which also names `state.json` and eval files). |
| 8 | The wording check misses a swapped amount or direction; the evaluation scores only claims | real | **Acknowledge** | Recorded as an open limit (README "What it covers"; `gates.md` for #10) |
| 9 | The step cap counts Gate 2 fixes, so a person's fixes can end a run `over_budget` | real | **Acknowledge** | Recorded as an open limit (README "What it covers"; `gates.md` for #10) |
| 10 | Resume restarts at Gate 1 and resets `deferred_at` | real | **Acknowledge** | Recorded as an open limit (README "What it covers"; `gates.md` for #10) |
| 11 | Clean clone ran an older commit; Linux claim; SDK not pinned | real | **Revise** | **Fixed:**<br>• The README says tested on macOS only, Linux untested.<br>• `artifact.md` names the commit the clone ran.<br>• The clean clone was re-run on the final commit ([`../STRANGER-RUN.md`](../STRANGER-RUN.md)).<br>• The SDK is now pinned in `requirements.txt` (`anthropic==2.23.0`, the version installed in the build environment). |
| 12 | Stale docs; fingerprint claim too strong | real | **Revise** | **Fixed** in `brief.md`, `gates.md`, `plan.md`, `data-boundary.md` and `roadmap.md`, each marked "updated Dec 20 after the review":<br>• The Gate 1 fingerprint now says the binding holds *by construction* (same variable checked and sent), not by comparing the outgoing payload.<br>• The resume claim is struck through and corrected (#10). |

## 4. Failed cases

### The controlled failure CF1: a casebook entry

| | |
|---|---|
| **Prediction, before the run** | D7, Hemanth, Dec 17: "kWh misread, caught by kWh × price check". |
| **Input** | `bills/controlled/CF1.jpg`, a made-up National Grid bill whose first kWh digit is covered by a grey box. Key: 404 kWh, $0.18754, $75.77. |
| **Action** | Dec 19, `python -m fairrate check bills/controlled/CF1.jpg --live --show-image`. Hemanth approved Gate 1 ("approve, send it to Claude") and Gate 2 ("approve 404, it matches the bill"). |
| **Reported outcome** | Done: supplier $75.77, basic service $65.77, $10.00 more, matching the key. |
| **Independently observed outcome** | Haiku did **not** misread. It wrote 404, which the OCR never showed, so the kWh × price check could not fire: 404 × $0.18754 = $75.77 by construction. The **quote check** caught it instead, flagging kWh because "404" is not printed on the bill. That sent it to Gate 2. |
| **The gap** | The reviewer (#2) was right: the image can't show the first digit, so Hemanth's "matches the bill" could only rest on the printed charge, the same arithmetic the model used. The planned catch never fired. The person agreed with the model rather than checking it. |
| **Later, Dec 20 17:14** | In sign-off check 6, Hemanth re-ran CF1 and used **fix** at Gate 2 (field `kwh`, value `404`). The re-check passed, Gate 2 came back with a new fingerprint (`a23cc9cb92a6`), and he approved it. The run was `runs/20261220-170314-06e289`, ending $10.00. This shows the fix path works with a person. It does not repair the gap: the value he typed still came from arithmetic. |
| **What would settle it** | A bill whose kWh a person *can* read but the OCR misreads. For an unreadable kWh, the defensible answer is refuse → "can't verify". |

### Misses in the evaluation

- **Practice P071 and P126, and test T031:** a name, phone number or price split across two lines in the OCR text. The values matched the key, but the strict quote check stopped all three at Gate 2. Hemanth's decision C kept the check strict: "for C I do not recommend it".
- **Practice, 148/150; test, 49/50:** no wrong dollar amount in either set.

## 5. Gap Account

**One issue the review did not settle:** whether Fair Rate works on **real Massachusetts bills**, and whether the people it is for would use it. This is close to Hemanth's own P2: "people are not aware they can switch their electricity service".
- The reviewer read code and made-up bills only. It was barred from `runs/` and had no real bill.
- Hemanth did not run sign-off check 7 (a real bill): "I dont have a real bill right now, but my real bill is similar to the made up bill".
- Still unknown on real bills:
  - whether the masking holds on real layouts and phone photos;
  - whether Eversource West bills print the name the zone rule looks for (#5);
  - whether a supplier customer understands the answer and the switch-back steps.

**This is an observed miss, not a proven limit.** This review did not reach the issue because of what it was given: read-only access, made-up bills, no users. A reviewer given real bills, or a user study, might reach it.

**What would help:**
- a handful of real bills, masked by their owners, from each utility, including western Massachusetts;
- a few supplier customers trying it with no help (the stranger run that did not happen);
- someone who knows the Attorney General's office or consumer-advocate work to judge whether the answer and switch-back steps are right.

**Who remains accountable:** Hemanth. He made the decisions ([`../roadmap.md`](../roadmap.md)), pressed every gate in the evidence runs, and signed: "I sign it ." ([`transfer-reflection.md`](transfer-reflection.md)).
