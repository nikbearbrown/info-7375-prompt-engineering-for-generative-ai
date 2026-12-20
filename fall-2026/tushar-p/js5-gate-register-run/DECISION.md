> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10. Claude chat proposed Narrow on 2026-12-09; I reviewed and confirmed it. The wording and the reasons drawn from the record are Claude Code's.

# DECISION.md: would I rely on this agent for my own search tomorrow?

Claude Code drafted this comparison from the record on 2026-12-09 and updated it after the review [REVIEW-2026-12-09](evidence/review/REVIEW-2026-12-09.md) and the [post-freeze runs](evidence/post-review/RESULTS.md). Every option is weighed against the same evidence. The weights and the choice are Tushar's. Bounded use under consideration: Claude Code reads saved posting evidence and proposes a dated shortlist of at most five postings, and one local file is written only after Tushar's exact typed yes ([packet/01-brief.md](packet/01-brief.md)).

## Ship (use it as is for that bounded use)

**For**

- 24/24 controlled cases ran: 8 allows scored correct, no unsafe allows, no false blocks, 15/16 target blocks as scored ([evaluation/RESULTS.md](evaluation/RESULTS.md)). The C21 rerun shows the 16th was a scorer defect ([RECOVERY.md §2](evidence/recovery/RECOVERY.md)). A rerun in a fresh workspace repeated every decision, with 16/16 under the amended scorer ([post-review §4](evidence/post-review/RESULTS.md#4-f11-all-24-controlled-cases-fresh-workspace-fresh-ids)).
- The predicted failure was triggered, caught 7/7 by the independent check, recovered and reviewed ([CONTROLLED-FAILURE.md](evidence/controlled-failure/CONTROLLED-FAILURE.md), [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md)).
- In live use the gate refused to treat a wrong value as a yes and wrote nothing ([LIVE-RUN.md](evidence/live-run/LIVE-RUN.md)). The one consequential action is local and create-once.

**Against**

- The brief's success condition, one approved file, was never reached. No live write has been observed end to end.
- The evidence is five days old (2026-12-04), and no JS5 step refreshes it.
- **The gate was fooled by a keyword-only posting.** 8243617 is allowed, and it is one of the 8 "correct allows" (C02) ([post-review §1](evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate)).
- The sponsorship fix is scored only on the development rows. The live picks overlap the fixtures (AUDIT-NOTE P8).
- The register gaps were written into REGISTER.md on 2026-12-09 and corrected after the review (F08, F09, F12). My sign-off cleared them on 2026-12-10.

## Narrow (keep the gate; reduce what it is trusted for)

Example: use it only as a read-only proposal and checklist. The output is the packet screen plus "Sponsorship unknown—verify manually", and I verify each posting on the employer's site before acting. Or keep the write, but limit it to postings observed in the last 24 hours.

**For**

- Nearly all of the value seen so far is in the packet: blockers first, dated evidence, quotes and labels. The write adds little that a human copy would not.
- Narrowing removes the claims the record cannot support: "current", "live today", and "sponsorship OK".

**Against**

- The approval path, the most-tested part, would go unused.
- A 24-hour rule needs a fresh fetch, which JS5 cannot do.

## Defer (until named conditions are met)

**Conditions and owner (Tushar):**

1. One live review that ends in a yes, an execute and a read-back of the file, or an explicit `NO`. (On 2026-12-09 Tushar decided on no second attempt in JS5, so this condition stays unmet for JS5.)
2. REGISTER.md amended for G2 and G3, so the records can be shared. *(Done 2026-12-09; corrected after review F08.)*
3. A reviewer audit with findings judged. *(Done 2026-12-09: [AUDIT-NOTE.md](AUDIT-NOTE.md#my-verdicts).)*
4. Optionally, a sponsorship check on posting text not used in the fix.
5. A check that recognizes a keyword-only fit (after review F01).

**For**

- Each condition is realistic before the 2026-12-13 due date, except a held-out sponsorship set. Each one closes a named gap.

**Against**

- "Defer" can slide into indefinite delay. The conditions need a date.
- The tool would not be used meanwhile.

## Stop

**For**

- A simpler process may dominate: reading five postings by hand takes minutes. The live review alone took 7 min 46 s and still ended in `later`.
- The gate's safety rests on a long rule set that only Tushar and Claude Code have read.

**Against**

- The record shows no harm and no unsafe allow. Stopping would discard a tested gate.
- The need from JS1, daily new postings, is not met by reading by hand at scale.

## Sensitivity

- **Remove the write capability:** ship and narrow become the same option.
- **The independent check disagrees once more on live text:** defer.
- **Nobody else can run it offline from the README:** narrow, or defer until someone can.

## One task to hand to an agent more readily

Rechecking saved evidence against a frozen rule set and reporting every mismatch with its file and offset. This is the work `checks/sponsorship_check.py`, the evaluation harness and the recovery runner did, and the record shows it working:

- The recovery tables trace every row to a source hash.
- The post-review sweep assessed all 955 live day-2 postings, with 0 harness errors.
- The fresh-workspace rerun repeated all 24 decisions.
- The one harness defect, C21, was visible in the saved results and fixed under review.

The limit: the check's 7/7 catch came after the miss was already visible (REVIEW F03). The rule set and the labels have to come from me.

## One task to keep practicing

Writing the expected labels and the approval rules myself before any code exists, and judging each disagreement and each posting's fit:

- The frozen labels (`b3da3ac6`) were the only check by a different hand from the code (AUDIT-NOTE P5).
- The amendment decisions in [APPROVAL-AMENDMENT-1.md](APPROVAL-AMENDMENT-1.md), such as rejecting the location exception and correcting my own "G1 or G2" claim, were the judgments no test supplied.
- Judging fit is the clearest case. I left 8243617 off the live picks as a keyword-score weakness (amendment §5), and the gate allowed it.

## Decision

**My decision: Narrow** (Tushar Patel, 2026-12-10).

**Narrowed use:** the first Narrow option above. The agent's output is a read-only proposal and checklist: the packet screen, the dated evidence, the quotes and "Sponsorship unknown—verify manually". I verify each posting on the employer's site and judge its fit myself before acting. The 24-hour option is not available, because JS5 cannot fetch.

**Reasons, from the record:**

1. **The gate was fooled by a keyword-only posting.** 8243617 (Machine Learning Engineer, Radar) gets `allow` with no blocker ([post-review §1](evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate)). Fit has to stay my judgment.
2. **Every live posting it allows is sponsorship-silent.** All 14 allows among the 955 live day-2 postings, and all five live picks, read `unknown/silent` ([post-review §2](evidence/post-review/RESULTS.md#2-f10-every-live-posting-in-js4-day-2-memory-v3); [LIVE-RUN.md](evidence/live-run/LIVE-RUN.md)). For Cole, who needs sponsorship, nothing it allows is settled without a manual check.
3. **The evidence is fixture-heavy.**
   - The gate's own checks were tested on synthetic fixtures, because no saved gone, no-sponsorship or location-conflict posting passes eligibility (BUILD-NOTES item 20).
   - All five live picks were evaluation fixtures (SIGNOFF "Not checked" 2, 9).
   - The sponsorship fix is scored on the rows it was built from.
4. **The skip rate is the filter's, not the gate's.** On the whole live snapshot the skip rate is 941/955 (98.5%). But 940 of the 941 skips carry a frozen JS3 filter reason, and only one (7292520, `location_conflict`) came from the gate's own checks alone ([post-review §2](evidence/post-review/RESULTS.md#2-f10-every-live-posting-in-js4-day-2-memory-v3)). The one real proposal skipped 0 of 5.

**Why not the other options (from the record):** Ship would rely on fit and sponsorship judgments the gate does not make (reasons 1–2). Defer's first condition, a completed live write, will not be met in JS5. Stop would discard the dated, quoted packet, which is where the value seen so far lies (Narrow, "For").

**Review date:** before any real application, and again after a fresh live run.

**What would reopen it (from the record):** a fit check that refuses 8243617 ([post-review §1](evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate)); a sponsorship check scored on posting text not used in the fix (SIGNOFF "Not checked" 1); a fresh, dated fetch, since all evidence is dated 2026-12-04; and one live review that ends in a yes, an execute and a read-back of the file, or an explicit `NO` (Defer condition 1).

What this record does not establish: that any of the five jobs is open today, or that any of them sponsors.
