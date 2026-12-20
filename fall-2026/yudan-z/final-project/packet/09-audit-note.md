# 09 · Audit note

## 1. Predictions, before the review

Written and committed before the review ran, so the review cannot shape them. **All five were drafted by Claude** from what was already known. I did not write a prediction of my own before the review; I say so here rather than add one after.

| # | I expect the reviewer to find | Why I expect it |
|---|---|---|
| P1 | the tests were written by Claude, not by me, although the brief asks for "the contract and tests you wrote" | stated in the driver's seat |
| P2 | the controlled failure's check is not fully independent: it shares `rules5.deadline` with the rule it checks | stated in 06-premortem |
| P3 | the dev improvement is circular: the rules were written from JS5 #1 and #9, and those rows are in dev | stated in EVAL-FINAL |
| P4 | the passphrase does not stop someone with write access to the folder (they can replace the hash) | stated in Not checked |
| P5 | it will say items 1–6 were not re-read | Yudan kept her JS5 judgement |

What I expect it **cannot** find: whether the runs happened as logged, and who typed the passphrase.

## 2. The review

- **Reviewer:** a separate Claude session (`claude -p`, no tools, model claude-opus-5-5). Session e16f9fae, started 2026-12-20T01:32:53Z, USD 0.76.
- **Input:** the prompt and every file it read are in `review/final-review-prompt.txt`. The answer is unedited in `review/final-review-claude-2026-12-20.md`.
- **Findings:** 21.

## 3. My judgement of each finding

- **My judgement, as a whole:** "按你的建议" (follow your suggestion). Claude proposed a judgement for each finding with the evidence below, and I accepted all of them.
- **Reproduced:** findings 1, 2, 3, 9, 10, 12 and 18, by `runs/audit-final/verify_findings.py` on temporary copies, before any fix (`verify-before-fixes.txt`).

| # | Severity (reviewer) | Finding, short | My judgement | What was done |
|---|---|---|---|---|
| 1 | high | a hand-written approval with the published passphrase id passes `check` | **genuine, reproduced** | fixed: records carry an HMAC proof keyed by the passphrase hash; forged and altered records are refused (2 tests) |
| 2 | high | `set-passphrase` replaces the secret without the old one | **genuine, reproduced** | fixed: the current passphrase is required (test) |
| 3 | high | no test ever reaches APPROVED | **genuine, reproduced** | fixed: a live-mode test with a faked network reaches APPROVED and writes the shortlist |
| 4 | high | commit order does not *prove* the order of work | **genuine** (the order is true, as the session shows; "proves" was too strong, and the failing run at 19:33 was not saved) | wording corrected in README |
| 5 | high | 3 rejections in memory before the first run, not via the gate | **genuine** | disclosed in 05-gates, 07-evidence and the sign-off |
| 6 | high | "No rule caught that; I did" overstates my review | **genuine** | headline corrected; 05-gates says the gate cannot check that I read |
| 7 | medium | the "independent" check uses the same function | **genuine** | wording corrected in 06-premortem |
| 8 | medium | the controlled-failure test passes if the failure does not happen | **genuine** | fixed: the assertion is unconditional |
| 9 | medium | a live `--rules v4` proposal drops memory and can be approved | **genuine, reproduced** | fixed: P4 requires rules v5 (test) |
| 10 | medium | a board returning 500 does not make the run partial | **genuine, reproduced** | fixed: partial when any listed board is not read (test) |
| 11 | medium | 180 s does not bound the run | **genuine** | partly fixed: the time limit also bounds ACT; a single request and `--recheck` are still unbounded (disclosed in 04-plan) |
| 12 | medium | unchecked candidates counted as skipped; exit misreported | **genuine, reproduced** | fixed: they stay in the queue; exit `budget-exhausted` (test) |
| 13 | medium | a transcript shows an exit code `check` cannot produce | **genuine**: my capture script recorded `head`'s exit code | recaptured; the first capture kept and labelled |
| 14 | medium | the eval date convention changed from the plan | **genuine** | both conventions reported; 0 rows change; disclosed in EVAL-FINAL |
| 15 | medium | "removes what it can prove is wrong" is contradicted by its own numbers | **genuine** | wording corrected (brief, README) |
| 16 | medium | the R-DEGREE / R-DEADLINE regexes are broader than tested | **genuine** | disclosed in EVAL-FINAL; not fixed, so as not to tune after the held-out result |
| 17 | low–medium | not every write goes through the policy | **genuine** | docstring corrected; listed in the code |
| 18 | low–medium | `--reject-items` with defer/escalate is remembered as a rejection; decision and memory not atomic | **genuine, reproduced** (first part) | fixed: only with refuse (test). Not fixed: atomicity |
| 19 | low | escalation has no owner or step | **genuine** | disclosed in 05-gates: the owner is me |
| 20 | low | recruiter names are stored and submitted; terms of use not answered | **genuine** | disclosed in 02-data-boundary |
| 21 | low | exit code 2 means two things | **genuine** | fixed: a gate refusal now exits 5 |

**Result:** 21 genuine, 0 false positive. 7 reproduced, and all 7 are gone after the fixes (`verify-after-fixes.txt`). 192 tests OK.

**My predictions against the review**
- Came true: P2 as finding 7, P5 as finding 6, and P4 partly as finding 1 (worse than predicted: no file access was needed at all).
- Not raised: P1 (that I did not write the tests) and P3 (that the dev improvement is circular).
- The review found what none of us predicted: the forgeable record (1), the passphrase reset (2), and the untested APPROVED path (3). These were the most serious.

## 4. Failed cases

- From the evaluation: F-9, F-10, F-11 (predicted), and JS3 row 52, skipped for the wrong reason.
- From live use: "U.S. Person Required" (item 9) is not caught by any rule, and one escalation used a sentence that rules sponsorship *out* as evidence for it.
- From the review: the 7 reproduced bugs above, all in code that passed its own tests.

## 5. Gap Account: what a reviewer of this kind could never reach

The reviewer read documents and code, with no tools. By its nature it could not:
- see whether the runs happened as logged, at those times, from this code;
- see **who typed the passphrase**, or whether I read the postings I approved or refused;
- see that the order "tests, then code" really happened in the session, rather than reading two commit times;
- open the job boards, so it could not check whether the stored text matches what the companies published, or what their terms allow.

My own gap: items 1–6 I read in JS5 (12-13) but not again on 12-20, and for item 9 I first pointed to the wrong posting. A document review can only find that if I write it down, which is why it is written here.

## Links

- [the review, unedited](../review/final-review-claude-2026-12-20.md) — "An approval can be forged without the passphrase"
- [the findings reproduced before the fixes](../runs/audit-final/verify-before-fixes.txt) — "finding 1: REAL"
- [and gone after](../runs/audit-final/verify-after-fixes.txt) — "finding 1: not reproduced"
- [the prompt the reviewer saw](../review/final-review-prompt.txt) — "You have no tools"
