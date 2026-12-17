# Audit note

The student's predictions come first, copied word for word from their message received by 17:13:42 EST on 2026-12-17, before any review ran. Claude Code added only this note, the Markdown heading marks and the list below the predictions.

## Pre-review predictions

Recorded on 17 December 2026 against commit `88484565`, before the planned read-only Claude Opus 5.5 review.

### 1. Raw posting text is still in the public release

* Finding. I expect the reviewer to flag that the public branch still contains raw job-board responses after I decided to keep them out of the public release.
* Where. `packet/data-boundary.md`, inventory row 1 and Retention and deletion. Check `runs/2026-12-13-capture-1/raw/` in the published revision.
* Why. The published revision `2d2f2006` contains the captures, and the packet records that the release decision is still pending. I’d count this prediction as wrong if the public release excludes the captured text and the previously published copies have been addressed.
* Expected ruling. Genuine.

### 2. The gate receipt cannot authenticate the approver

* Finding. I expect the reviewer to flag that the gate verifies the page fingerprint and the entered name, while the receipt alone cannot establish who submitted the decision.
* Where. `packet/gates.md` under Who decides, `packet/evidence.md` row 1.10 and `eval/LIMITS.md` point 11.
* Why. The 15 December batch produced accepted receipts in a writable copy using my name as the approver argument. A verified identity check tied to the receipt would disprove this prediction.
* Expected ruling. Genuine.

### 3. L01 may be mistaken for an active shortlist entry

* Finding. I expect the reviewer to say my L01 withdrawal was missed because L01 still appears in `shortlist/shortlist.json`.
* Where. `shortlist/shortlist.json`, `shortlist/README.md` under Audit correction, and the dated L01 correction in `approvals/APPROVALS.md`.
* Why. The JSON preserves the nine original gate approvals. The dated correction marks L01 as withdrawn and gives a working shortlist of eight. I’d change my ruling if the working list still counted L01 or a downstream step used the JSON as the current shortlist.
* Expected ruling. False positive.

## Still to come

In this order, each in a later commit:
- the review: one read-only Claude Code subagent, model Claude Opus 5.5 (`claude-opus-5-5`), run after this commit and told not to open this page, with its reply saved word for word;
- the student's ruling on each finding, and each prediction scored matched, partly matched or missed;
- the failed cases and corrections, from the record;
- the student's Gap Account;
- the student's sign-off, signed or withheld.
