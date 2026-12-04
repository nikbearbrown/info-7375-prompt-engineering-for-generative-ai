# JS5 — Audit Note

**Part 1: My predictions before the independent review**  
**Name:** Swathi Baba Eswarappa  
**Date:** December 4, 2026  
**Authorship:** I provided the project context, evidence, and judgments about severity. Claude Chat reviewed the predictions for gaps. I reviewed and approved the predictions before the independent review.

These are the weaknesses I expect an independent reviewer might find. Some are concerns I already identified in my own evidence, not new guesses. I am recording them before the independent review so I can compare my expectations with the reviewer's actual findings later.

## 1. Missing audit events — High severity

I think the reviewer will notice that some refusals and deferrals are returned by the gate but are not automatically saved in the audit log. This matters because my approval plan says those decisions should be saved, and missing events make it harder to reconstruct what happened. **Why I expect this:** I already saw it in the C7b demonstration: the audit log contained only one line, for the simulated approval; the F1 and F2 refusals and the real-clock deferral appeared in the report instead.

## 2. Approver identity cannot be verified — High severity

My gate checks whether the approver string names me as the project owner, but it cannot prove who entered that name. Someone who can run the code could use the same string. **Why I expect this:** This limitation is already documented in ACTION-SURFACE.md and CLAIM-EVIDENCE.md, so I expect a reviewer to question whether the process control is strong enough.

## 3. Authorization wording might be missed — High severity

The gate checks specific sponsorship-related phrases. Other wording could go undetected, allowing a potentially unsuitable posting to reach review. **Why I expect this:** My PREMORTEM.md and controlled-failure work exposed a wording gap in the original filter, and the new gate still relies on configured phrase lists. The SEEDED refusal does not prove it catches every variation.

## 4. Limited real-world validation — Medium severity

Most of my gate checks use saved November 28 data or simulated examples. I have not shown that the gate performs reliably on a new live batch of job postings. **Why I expect this:** The saved run record, C5 controlled failure, and C7b demonstration document historical or SEEDED evaluation, not a new live run.

## 5. Privacy and deletion are not fully resolved — Medium severity

The November 28 raw files contain recruiter names. I have planned to delete those local files by December 28, 2026, but I have not done so yet. A reviewer may also question earlier public Git history, which cannot be undone merely by deleting local files. **Why I expect this:** REGISTER.md and ACTION-SURFACE.md already record the retention plan and unresolved history.

---

**Independent reviewer findings:** Not yet conducted. To be added after these predictions are committed, preserving the reviewer's actual findings and date.

**Gap Account and my judgments:** Not yet written. To be completed after the independent review, comparing its findings against the five predictions above.
