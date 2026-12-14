# audit-note

Packet document 9 of 10 (Ch15 L126, L193-209). It holds:
- predictions before the critique;
- the reviewer's findings, each judged by Mayank;
- the failed cases and corrections;
- the Gap Account;
- a pointer to the sign-off.

## What the pre-mortem predicted and what happened

| Entry ([pre-mortem.md](pre-mortem.md)) | Happened? | Record |
|---|---|---|
| PM1 stale approval | **Yes, as predicted.** Triggered on purpose; refused; changed fields shown. **Not predicted:** every approved item changed only its timestamp, which led to the design revision (APPROVAL §12 change 2) | [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md) |
| PM2 invalid call | in fixtures only (SIMULATED); no real invalid decision was attempted | `tests/test_gate.py` |
| PM3 injection | in a fixture: the planted lie was held (eval E8). No real posting carried a positive sponsorship claim | eval runs |
| PM4 duplicate action | **Yes, on a real decision**: the second use was refused | [replay-attempt](../runs/2026-12-10T10-04-07Z-replay-attempt/execute.json) |
| PM5 privacy | not observed; 0 emails in 1,818 records; names not scanned | [claims/recompute.txt](../claims/recompute.txt) R9 |
| PM6 misleading success | **Yes, in our own draft**: four v0 report sentences had no record and were removed or narrowed | [CLAIMS.md § Orphans](../CLAIMS.md#orphans) |
| PM7 keyword-only match | partly: rules 3–4 skipped 17 of 89 (18 with the escalation), but "People Research Scientist, Recruiting" and "Recruiting Analytics Data Engineer" are still in the queue | [evaluated.jsonl](../runs/2026-12-10T09-48-26Z-recovery-live-2/evaluated.jsonl) |
| PM8 stale state | the REPLAYED label was shown; Mayank approved knowingly | [review sheet](../proposals/P-20261210T092014Z-replay.review.md) |

## Failed cases and corrections found while building (by Claude Code and the tests, before any reviewer)

1. **Inherited from JS4:** `norm()` turns "H-1B" into "h - 1b", so H-1B patterns never matched. Fixed on Mayank's request, test first.
2. **Inherited from JS4:** "No visa sponsorship is available" read as *mixed*. Found by the tests written for fix 1. Fixed.
3. **Inherited from JS4:** Notion's "New York, New York" failed the location rule. Fixed on Mayank's request.
4. **G1's first wording** ("role word in title") would have skipped about 20 good Research and Software Engineer roles. Caught before locking; Mayank changed rule 3.
5. **E7's example** in the question sheet was wrong (5471361008 has a role word). Corrected before locking.
6. **A design bug caught before the run:** labelling replayed items `live-cached` would have made every replay mismatch on the label alone.
7. **The review sheet broke** on `|` inside locations. Fixed in rendering; the fingerprint was unchanged.
8. **The consumption marker** was gitignored, so single use held on one machine only. Now committed.
9. **Still open:** the cheap predicate checks run after the network fetch (62 wasted requests on the replay attempt).
10. **Still open:** rule 5 ("does not sponsor → skip") never fired on a real posting.

## Reviewer audit (A1: Claude Opus 5.5, read-only, critique only)

### Predictions: written before the critique by Mayank, never edited
Recorded verbatim before 2026-12-14T03:08:52Z and committed (JS5-CP11 `375fac19`) before the reviewer started at 03:09:01Z. Claude Code asked the open question and, when Mayank asked for help with proof, listed five claims in the two files he had named, with what the record shows. The predictions and verdicts are his ([notes/audit-predictions-mayank.md](../notes/audit-predictions-mayank.md)). The option list drafted earlier ([notes/AUDIT-PREDICTION-OPTIONS.md](../notes/AUDIT-PREDICTION-OPTIONS.md)) was not used.

```text
APPROVAL.md §2, condition 3 - pasting a code does not prove that I looked at the proposal
(Does any file other than this one say otherwise? - suggest me files with its contents to answer This is a "two files disagree" candidate: APPROVAL.md vs your own answer and the decision files.)

APPROVAL.md §2 (order of checks) vs src/js5/execute.py - it is kinda slow and wastes requests as A dead approval still costs 62 web requests before it's refused.

CLAIMS.md row 3 - it cannot be counted as independent proof, an another check must be implemented for that

CLAIMS.md row 7 - one sentence is not enough for the proof that rule works, there should be more examples if something's working or not working

CLAIMS.md row 10 - a reviewer cannot complain about the result i have typed in my terminals as they were written by me
```

### Frozen review candidate
Commit `d043da90` (JS5-CP8). The reviewer read a `git archive` copy of it via [review/run-review.sh](../review/run-review.sh), with the option files removed. Prompt: [review/review-prompt.md](../review/review-prompt.md); response, unedited: [review/claude-review.md](../review/claude-review.md) (raw JSON alongside). Started 2026-12-14T03:09:01Z, 71 turns, about 7 minutes.

### Findings, judged by Mayank

| # | Finding (summary; full text in review/claude-review.md) | Located? | Genuine / false positive (Mayank) | Reasoning (Mayank, verbatim, [notes/answers-chat-2026-12-13.txt](../notes/answers-chat-2026-12-13.txt) message 5) | Action |
|---|---|---|---|---|---|
| 1 | Gate checks a name string, not the person; confirm code printed for him; a SIMULATED approval would pass | yes | real alarm | "real alarm, acknowledge" | **Acknowledge** |
| 2 | "Mayank read the review sheet" rests on text Claude Code wrote | yes | i did review the sheets but not all the times | "i did review the sheets but not all the times, revise" | **Revise**. Done: CONTROLLED-FAILURE §9 and SIGNOFF now quote his own account; FRICTIONAL already had no "I" rows |
| 3 | Eval set cannot embarrass the proposal; 4/10 matched for the wrong reason; rules 6–7 untested | yes | more tests should be implemented for correct reponses | "more tests should be implemented for correct reponses, acknowledge" | **Acknowledge** |
| 4 | F1 refusal now rests on queued postings only; F1 not re-run on the final gate | yes | it should have been run again | "it should have been run again, acknowledge" | **Acknowledge** |
| 5 | Fresh check not independent for 3 Notion postings (same endpoint, shared parser) | yes | an idependent check would be implemented on it | "an idependent check would be implemented on it, acknowledge" | **Acknowledge** |
| 6 | Data labels: "personal stays local" vs chat answers and decisions on GitHub | yes | chat answers are in a form to be checked by the TA, with the purpose of being on github and not any personal data not to be shared | "chat answers are in a form to be checked by the TA, with the purpose of being on github and not any personal data not to be shared, Defend" | **Defend** |
| 7 | Deferral called "exercised"; only the SEEDED E8 deferred | yes | checks would be implemented for that to be fired in real postings | "checks would be implemented for that to be fired in real postings, acknowledge" | **Acknowledge** |
| 8 | Pending parts, missing files (review-copy artifact), `revoke` never ran on a real decision, JS1 link overstated | yes | it should be implemented and listed as known gap so i can implement and check it | "it should be implemented and listed as known gap so i can implement and check it, acknowledge" | **Acknowledge** |
| 9 | APPROVAL said 8 gate cases (file has 11) and a 2-process race (test uses 8) | yes | all 11 should be listed and not just 8 and run | "all 11 should be listed and not just 8 and run, revise" | **Revise**. Done: APPROVAL §7–§8 corrected in place, marked |
| 10 | CONTROLLED-FAILURE said the consumption marker is gitignored; it is committed | yes | it might be added to the gitignore later and thats why its commited, it should be removed from commits | "it might be added to the gitignore later and thats why its commited, it should be removed from commits, revise" | **Revise**. Done: CONTROLLED-FAILURE corrected to "committed". His further suggestion, "it should be removed from commits", was **not** done: untracking the marker would make single use hold on one machine only (the bug fixed at CP7b). Left for him to decide |
| 11 | Second same-day approval is consumed, then crashes with no record | yes | its a code bug and requires code fix | "its a code bug and requires code fix, acknowledge" | **Acknowledge** |
| 12 | Expiry trusts an editable `decided_at` | yes | its a code bug and requires code fix | "its a code bug and requires code fix, acknowledge" | **Acknowledge** |
| 13 | "17 of 89" should be 18 | yes | typo error it should be 18 | "typo error it should be 18, revise" | **Revise**. Done: CLAIMS row 5, REPORT and README say 18 (17 skipped, 1 escalated) |
| 14 | Python 3.9+ vs 3.11+; approximate chapter line numbers | yes | revise to the python version used in the project | "revise to the python version used in the project, revise" | **Revise**. Done: `js5.py` docstring now says 3.9+; line numbers stay labelled approximate |

### Scoring the predictions (compiled by Claude Code by matching his predictions to the findings)
| Mayank's prediction | Result |
|---|---|
| APPROVAL §2 condition 3: pasting the code does not prove he looked | **Hit**: finding 1 |
| APPROVAL §2 order vs `execute.py`: 62 wasted requests | **Not raised** by the reviewer (still true; finding 11 is a different bug in the same file) |
| CLAIMS row 3: not independent proof | **Hit**: finding 5 |
| CLAIMS row 7: one sentence is not proof | **Hit**: finding 3 |
| CLAIMS row 10: "a reviewer cannot complain" (his false-alarm call) | **Reviewer disagreed**: finding 1 says row 10's check re-reads the same string |

3 of 4 problem predictions hit; his one false-alarm call was contested. The reviewer found 10 problems he did not predict (2, 4, 6–14).

## Gap Account
**Mayank's judgment, verbatim** ([notes/answers-chat-2026-12-13.txt](../notes/answers-chat-2026-12-13.txt) message 5):

> "gap: 3, 4, 8, 11, 12 could have been caught with more care, I didnt predict these errors could arise"

So he classes findings 3, 4, 8, 11 and 12 as **contingent misses**. He did not classify the others.

**Structural gaps for this review** (compiled by Claude Code from the reviewer's own "could not check" list; not Mayank's judgment): a read-only reviewer can never see who typed a decision or whether he read the sheet (findings 1–2); it had no git history (finding 9), no network (whether a 404 is a closed job; Mayank's browser check covered 1 of 9), and could not open the gzipped raw files.

Ch15's test: For each gap, would a better prompt, a second run, a differently built reviewer, or more evidence close it?
- **Yes:** a *contingent miss*. Fix it and say so.
- **It depends on the reviewer's kind and access:** a *structural gap for this review*. Name who could reach it.

## After submission: status of each finding (2026-12-14, Claude Code; local commits, not part of the graded commit 5256575f)
| # | Mayank's action | Status now |
|---|---|---|
| 1 | Acknowledge | **Partly fixed:** SIMULATED approvals are refused, and the confirm code is no longer pre-filled. Still true: the code checks a name, not the person |
| 2 | Revise | Done 2026-12-13; the review sheet no longer hands over a ready command |
| 3 | Acknowledge | **Second evaluation set** ([eval/EVAL_SET_v2.json](../eval/EVAL_SET_v2.json)): 12 cases, rules 6 and 7 covered, 5 over-skip guards, a skip-everything baseline reported. Results: 9/12 before change 4, 11/12 after. The locked CP1 set is unchanged: 9/10, gate 11/11 ([runs/2026-12-14T04-32-51Z-eval-locked-after-gapfixes/eval-report.md](../runs/2026-12-14T04-32-51Z-eval-locked-after-gapfixes/eval-report.md)) |
| 4 | Acknowledge | **Re-run done:** 0 changes on approved items; refused on the queue and the scope ([CONTROLLED-FAILURE §10](../CONTROLLED-FAILURE.md)) |
| 5 | Acknowledge | **Partly fixed:** `raw_sha256` needs no parser. Still shared for Notion: the same list endpoint. A per-posting check would need a new host on the allow-list, which is Mayank's call |
| 6 | Defend | unchanged |
| 7 | Acknowledge | Rule 7 and an unverified-sponsorship variant now fire in eval v2 (SEEDED). Still no deferral in a real run |
| 8 | Acknowledge | JS1 link corrected in brief.md. `revoke` on a real decision still needs Mayank to run it |
| 9, 10, 13, 14 | Revise | done 2026-12-13 |
| 11, 12 | Acknowledge | **Fixed**, tests first (APPROVAL §12 change 5) |
| Mayank's prediction (62 wasted requests) | — | **Fixed:** `gate.precheck`, 0 requests for a dead approval |

**New from eval v2:**
- **V9:** E3's real "not currently able to sponsor visas for fellows" text reads **mixed**, not does-not-sponsor, so rule 5 defers instead of skipping. That is the safe direction (a person reads it), but rule 5's skip has still never fired on a real text.
- **V12:** Claude Code's seeded case was too short and the filter skipped it first; a test-design error, kept as recorded.

## Halt test
- **Who can stop this workflow:** Mayank Bhadrasen, written in [REGISTER.md §3](../REGISTER.md).
- **What the reviewer can do:** it can comment; it cannot stop anything.

## Sign-off
See [SIGNOFF.md](../SIGNOFF.md).
