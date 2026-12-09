> DRAFT by Claude Code, for Tushar's review

# DECISION.md: would I rely on this agent for my own search tomorrow?

Claude Code drafted this comparison from the record on 2026-12-09. Every option is weighed against the same evidence. The weights and the choice are Tushar's. Bounded use under consideration: Claude Code reads saved posting evidence and proposes a dated shortlist of at most five postings, and one local file is written only after Tushar's exact typed yes ([packet/01-brief.md](packet/01-brief.md)).

## Ship (use it as is for that bounded use)

**For**

- 24/24 controlled cases ran: 8 correct allows, no unsafe allows, no false blocks, 15/16 target blocks as scored ([evaluation/RESULTS.md](evaluation/RESULTS.md)). The C21 rerun shows the 16th was a scorer defect ([RECOVERY.md §2](evidence/recovery/RECOVERY.md)).
- The predicted failure was triggered, caught 7/7 by the independent check, recovered and reviewed ([CONTROLLED-FAILURE.md](evidence/controlled-failure/CONTROLLED-FAILURE.md), [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md)).
- In live use the gate refused to treat a wrong value as a yes and wrote nothing ([LIVE-RUN.md](evidence/live-run/LIVE-RUN.md)). The one consequential action is local and create-once.

**Against**

- The brief's success condition, one approved file, was never reached. No live write has been observed end to end.
- The evidence is five days old (2026-12-04), and no JS5 step refreshes it.
- The sponsorship fix is scored only on the development rows. The live picks overlap the fixtures (AUDIT-NOTE P8).
- Register gaps G1–G4 and G8 are open ([REGISTER-REVIEW.md](REGISTER-REVIEW.md)).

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
2. REGISTER.md amended for G2 and G3, so the records can be shared.
3. A reviewer audit with findings judged.
4. Optionally, a sponsorship check on posting text not used in the fix.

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

## Draft: one task to hand to an agent more readily

Rechecking saved evidence against a frozen rule set and reporting every mismatch with its file and offset. This is the work `checks/sponsorship_check.py`, the evaluation harness and the recovery runner did, and the record shows it working. The independent check caught 7/7, and the recovery tables trace every row to a source hash. The one harness defect, C21, was visible in the saved results and fixed under review.

## Draft: one task to keep practicing

Writing the expected labels and the approval rules myself before any code exists, and judging each disagreement. The frozen labels (`b3da3ac6`) were the only check by a different hand from the code (AUDIT-NOTE P5). The amendment decisions in [APPROVAL-AMENDMENT-1.md](APPROVAL-AMENDMENT-1.md), such as rejecting the location exception and correcting my own "G1 or G2" claim, were the judgments no test supplied.

## Decision

Tushar's decision: ____

Reason (Tushar's): ____

Review date and what would reopen it (Tushar's): ____

What this record does not establish: that any of the five jobs is open today, or that any of them sponsors.
