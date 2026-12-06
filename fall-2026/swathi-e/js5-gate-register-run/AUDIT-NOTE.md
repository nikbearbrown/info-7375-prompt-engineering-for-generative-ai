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

## Part 3 — Corrections and Gap Account

**Date:** December 5, 2026

### Corrections I made after the independent review

The review helped me find problems my original tests had missed. I separated what I actually corrected from the limitations I chose to keep visible.

**Finding 1 — Stale-data approval bypass (fixed, test-first)**

This was the most serious issue, and I had not predicted it. The reviewer demonstrated that altered timestamps, source hashes, and K2/K3 values could make November 28 data appear valid under the real clock because the gate trusted fields in the proposal instead of comparing them with the saved run record.

I specified the expected outcomes before the regression tests were written. The first RED commit, `4269d560`, reproduced the problem; the first GREEN commit, `9886fccb`, made `decide` and `approve` compare the proposal's sources and K2/K3 with the saved run record. That first correction was still incomplete: `check_use` could omit the run record, and missing board sources were not refused.

I decided to finish those checks rather than leave a bypass. The C9b RED commit, `173c22f0`, recorded four failing new tests. The C9b GREEN commit, `dc30f6a6`, made the run record mandatory for `check_use` and `proposal_status`, and made missing board sources cause REFUSE with `run_record_mismatch`. The full suite then passed **144/144 tests**. Twenty-seven existing test calls were updated only to pass the run record; each is listed in README.md. No existing assertions or expected outcomes were changed.

I see this as a tested correction to the demonstrated bypass, not proof that every possible malformed input or future data source is safe.

**Findings 5 and 7 — REGISTER wording (corrected, not code fixes)**

The reviewer found that REGISTER.md said guidance was awaited, even though I had decided not to request it. I corrected the entries to say that no guidance was requested and the privacy issues remain unresolved. I did not contact the TA or claim that I had.

I also corrected the pause description. `gate.s0_check` is tested, but neither committed run script calls it, and the function **returns** `paused_by_owner` instead of writing an audit event. The dated corrections and their reasons are in REGISTER.md. The commits are `a7c1d1e1` and `fa1046d8`.

### What remains unresolved or unfinished

**Finding 2 — Submission documents:** The reviewer was right that the submission was incomplete at the time. I am finishing README, SOURCES, FRICTIONAL, the packet, final reflection and sign-off before submission; I will not mark an unfinished item complete.

**Finding 3 — Incomplete audit trail:** I chose to document this instead of adding another code change. `decide` and `check_use` return refusal and deferral results without automatically appending all of them to the gate's audit log; review-session plans are also returned in memory, not persisted. The C7b demonstration's one-line audit log makes this limitation visible. This does not fully meet the event-recording behavior described in APPROVAL.md.

**Finding 4 — Approver identity:** The gate checks a string naming me but does not authenticate the person entering it. Demonstration events created by scripts at my instruction can use that string without identifying the script as the actor. I will not treat those entries as independently verified human approvals.

**Finding 6 — Packet index:** PACKET.md still needs a final update to link the completed audit note, gate demonstration, reflection and supporting records. I will verify those links rather than claim the index is finished now.

**Finding 7 — Pause integration:** The REGISTER wording is now accurate, but the pause check has not been integrated into or demonstrated by the committed run scripts.

**Finding 8 — Local raw-file test:** One test requires a locally held November 28 raw file and can be skipped when that file is absent. I will describe this in README and not assume the same test coverage on another machine.

**Finding 9 — AI contribution records:** SOURCES.md needs to accurately identify the contributions to tests, code and writing. The missing and inconsistent credits have not yet been fully reconciled.

**Finding 10 — Controlled-failure independence:** C5 met the predict, trigger, catch and recover sequence, but the outcome was checked in memory beforehand, and the filter and gate share a text-processing helper. I will not describe that demonstration as fully independent.

The remaining privacy and retention issues in REGISTER.md are also unresolved. The planned December 28 deletion of local raw files has not happened, and deleting local files would not erase earlier public Git history.

### Gap Account — What this reviewer could not verify

The fresh-session reviewer examined code and saved evidence offline at commit `f4f27bfd`, **before** my C9, C9b and REGISTER corrections. Its review was useful, but it could not establish everything I would need to trust the workflow in a real search.

1. **Current job availability:** The reviewer could see that Stripe posting 8128744 appeared in the November 28 listing, not whether it is still open now. That posting was not directly looked up in the saved K1 controls.
2. **Recruiter consent and old public history:** Reading the repository could not establish consent for retaining recruiters' names, or make the earlier public Git history disappear.
3. **Work-authorization meaning:** A phrase list cannot determine an employer's actual sponsorship policy, immigration requirements, or an applicant's eligibility. That needs reliable outside clarification.
4. **Human review and identity:** The reviewer could inspect event strings and my written account, but could not authenticate who entered an approval or independently verify each human review action.
5. **Real-person relevance:** The filter was built for the fictional Priya Nair persona. The reviewer could not show that its criteria fit my real résumé or another applicant's situation; my real résumé was not used.
6. **Shared blind spots:** The reviewer was in a fresh Claude Code session, but the same tool family helped implement the gate and tests. A separate session reduces direct development context; it does not guarantee independent assumptions or catch all errors.
7. **Corrected code after the review:** **The Finding 1 fixes (C9 and C9b) were checked by the regression tests, not by a second independent review.** The independent reviewer examined the earlier commit, so its report cannot certify the corrected implementation.

### My conclusion

Finding 1 was the most important surprise: the original suite passed, but a reviewer changed fields I had not thought to test. I corrected that specific bypass with RED/GREEN evidence and kept the remaining limits visible. I would not claim that the whole agent, its audit process, or its real-world suitability is fully verified.

