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
| PM7 keyword-only match | partly: rules 3–4 removed 17 of 89, but "People Research Scientist, Recruiting" and "Recruiting Analytics Data Engineer" are still in the queue | [evaluated.jsonl](../runs/2026-12-10T09-48-26Z-recovery-live-2/evaluated.jsonl) |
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
_Pending: Mayank picks 3 from [notes/AUDIT-PREDICTION-OPTIONS.md](../notes/AUDIT-PREDICTION-OPTIONS.md)._

### Frozen review candidate
_Pending: the commit hash of the packet the reviewer reads._

### Findings, judged by Mayank

| # | Finding (reviewer's words) | Located? | Genuine / false positive | Reasoning | Action (Revise / Defend / Acknowledge) |
|---|---|---|---|---|---|
| _pending_ | | | | | |

### Scoring the predictions
_Pending._

## Gap Account
_Pending: written after the review._ For each gap, would a better prompt, a second run, a differently built reviewer, or more evidence close it?
- **Yes:** a *contingent miss*. Fix it and say so.
- **It depends on the reviewer's kind and access:** a *structural gap for this review*. Name who could reach it.

## Halt test
- **Who can stop this workflow:** Mayank Bhadrasen, written in [REGISTER.md §3](../REGISTER.md).
- **What the reviewer can do:** it can comment; it cannot stop anything.

## Sign-off
See [SIGNOFF.md](../SIGNOFF.md).
