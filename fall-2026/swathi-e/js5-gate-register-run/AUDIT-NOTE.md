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

## Part 2 — My Response to the Independent Review

**Date:** December 4, 2026

I read the independent review, which reported ten findings. Some were issues I had already identified, while others were new. The biggest surprise was Finding 1: I hadn't realized that changing the timestamps and source information inside a proposal could bypass my stale-data checks.

### My judgments on the ten findings

**1. Stale-data approval bypass — Genuine, high severity**

I didn't predict this, and I agree it's the most serious issue. The gate trusted information inside the proposal instead of checking it against the saved run record. I want to fix it now using a failing test first, then verify the correction.

**2. Missing submission requirements — Genuine at the time of review, high severity**

The reviewer was right that my README, SOURCES, FRICTIONAL, sign-off, final decision and reflection weren't complete at the time. This was unfinished assignment work, not a defect in the gate itself. I'll complete these before submission.

**3. Missing refusal and deferral audit events — Genuine, medium severity**

I predicted this after seeing the C7b demonstration. Refusals and deferrals are returned as results but aren't all automatically saved to the audit log as my plan says. I want to address this with tests if possible, or clearly document what remains unsupported.

**4. Approver identity cannot be verified — Genuine, medium severity**

I predicted that the gate couldn't authenticate me. The reviewer also showed that events created by a script at my instruction record me as the approver, with no field showing that a script entered them. I'll make that distinction clear and won't describe the approver string as verified identity.

**5. REGISTER guidance inconsistency — Genuine, medium severity**

I agree that saying guidance is pending can be misleading when I haven't actually requested it. I'll correct the wording without suggesting that I contacted the TA or another reviewer.

**6. PACKET.md is outdated — Genuine, medium severity**

The packet still marks some documents as pending or uncommitted and doesn't link the C7b demonstration. I'll update it after the remaining documents are ready and verify the links again.

**7. Pause check isn't connected to a run — Genuine, low severity**

The pause check passes its tests, but it isn't called by the current run scripts. I'll either integrate and test it or clearly state that it has been tested separately but not demonstrated in a full run.

**8. Local raw-file dependency — Genuine, low severity**

One test depends on a November 28 raw file that isn't committed, so it can be skipped on another machine. I'll explain that limitation in the README and report test results accurately.

**9. AI credits are inconsistent — Partly genuine, partly false-positive, low severity**

I agree that the AI contributions need to be documented consistently in SOURCES.md. I don't agree that disclosing assistance with drafting automatically violates the assignment. I'll describe each tool's actual contribution and make sure the disclosure follows the applicable course instructions.

**10. Controlled failure wasn't fully independent — Genuine limitation, not a missing requirement, low severity**

My controlled failure followed the required sequence of predicting, triggering, catching and recovering from the failure. However, the outcome had already been checked in memory, and the filter and gate share a text-processing helper. I'll keep those limitations visible instead of claiming this was a completely independent test.

### My predictions compared with the review

| My prediction before review | What the reviewer found |
|---|---|
| 1. Missing audit events | Confirmed in Finding 3 |
| 2. Approver identity not verified | Confirmed in Finding 4, with an additional concern about scripts using my name |
| 3. Authorization wording could be missed | Partly reflected in Finding 10's discussion of fixed phrase lists |
| 4. Limited real-world validation | Partly reflected in Findings 8 and 10 |
| 5. Privacy and deletion concerns | Not raised as a separate finding |

The review also identified issues I had not predicted: **Findings 1, 5, 6, 7 and 9**. Finding 2 concerned submission work that was still unfinished, and Finding 8 identified a more specific testing limitation.

### What I learned

The biggest gap between my predictions and the review was Finding 1. My existing tests passed, but they didn't check whether a proposal could supply altered source timestamps and hashes. That allowed an outdated proposal to appear valid under the real clock.

This showed me that passing tests doesn't automatically mean the gate is safe. I need tests that challenge the assumptions behind the approval process, not just tests for the outcomes I expect.

I'll preserve the original review, correct the stale-data bypass test-first, complete the required documents and record any limitations that remain.

**Gap Account:** To be completed after the corrections, including what this independent review could not observe or verify.
