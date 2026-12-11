# FRICTIONAL — Job-Search Agent 5

*Headings and prompts: created by Claude Code on 2026-12-10, at my request. I reviewed and completed the initial predictions before creating APPROVAL.md, implementing the gate, preparing the evaluation set, or performing the fresh JS5 live run.*

## 2026-12-10: Before Gate Implementation and the Supervised Run

I wrote these predictions on December 10, 2026, after reviewing the JS5 requirements and creating the initial project folder. At this point, I had not created APPROVAL.md, implemented the approval gate, prepared the evaluation set, or performed the fresh live run. The numbers below are my estimates, not measured results.

### What I Am Building

In JS1–JS4, I built a job-search agent that can collect job postings, filter them, compare changes across runs, and maintain memory. In JS5, I want to add a human approval gate so that the agent cannot treat its own recommendations as approved decisions.

I will also create a register explaining which data the agent can use, who is responsible for its decisions, and what actions are prohibited. Finally, I will perform a supervised run to check whether the agent behaves according to these rules.

For this project, approval only means that a posting can be added to my local approved shortlist. It does not give the agent permission to apply for jobs, send emails, contact recruiters, or take actions on my behalf.

### My Predictions, Written Before Any JS5 Run

*Reference, a historical observation from JS4 (not a JS5 result): on JS4 Day 2 (2026-12-06 01:05 ET), Anthropic listed 667 postings and OpenAI 884.*

**1. The fresh live run**

Since several days have passed since the JS4 Day 2 run, I expect both job boards to have changed.

For Anthropic, I predict approximately 15 new postings and 10 disappeared postings. For OpenAI, I predict approximately 20 new postings and 15 disappeared postings.

I expect the agent to propose around 12 postings for the shortlist after applying the existing filtering rules. These numbers may be different because some postings may have been removed, replaced, or updated without changing their identifiers.

**2. The attention budget (10 postings per review)**

I expect the agent to propose slightly more postings than I can properly review in one sitting. If it proposes 12 postings, I should be able to review 10 and defer the remaining 2.

I do not want the system to silently discard extra postings or automatically approve them. I expect it to preserve the deferred items for a later review and clearly record why they were not reviewed immediately.

**3. The evaluation set and the skip rate**

I predict that the agent will skip approximately 70% of the postings in the challenging evaluation set.

I expect it to correctly reject most dead postings and obvious location mismatches. However, I think keyword-only matches will be harder to identify. A posting might mention Python, SQL, or AI without actually being suitable for the fictional candidate's experience or target role.

I also expect authorization requirements to create uncertainty. Some postings may contain restrictions that are difficult to interpret using simple filtering rules. I want those cases to be escalated or deferred rather than accepted without enough evidence.

I will report the actual skip rate even if it is lower than the assignment's 50% target.

**4. The fingerprint**

I expect the approval system to reject an old approval whenever the exact proposal changes.

For example, if one posting is edited after approval, the proposal fingerprint should change. The same should happen if a posting is added or removed.

The original approval should no longer count, even if the change seems small. The system should require a new review and approval for the updated proposal. I also expect an expired approval or one used for a different board scope to be rejected.

**5. Escalation**

I expect around 2–4 postings in the challenging evaluation set to require escalation because of uncertain work authorization, export-control restrictions, or eligibility requirements.

The agent should explain why it cannot make a confident decision and identify what needs human clarification.

Escalation should not count as approval or rejection. It should remain unresolved until an appropriate person reviews the requirement. The agent must not contact anyone automatically.

**6. The independent review**

I expect the independent Claude reviewer to identify at least two weaknesses in the implementation or evidence.

One possible criticism is that the gate checks the proposal fingerprint but does not adequately verify whether a posting is still available when it is approved.

Another possible criticism is that the independent checker shares some assumptions with the code being tested, making it possible for both to miss the same mistake.

I will compare the reviewer's findings with the actual code and recorded evidence before deciding which criticisms are valid. These are preliminary expectations. I will record more specific audit predictions before conducting the formal review.

**7. My decision**

Before seeing the JS5 results, my initial preference is to **narrow** the agent's use rather than fully ship it.

I would consider using it to collect public postings, identify possible matches, and prepare a shortlist for my review. I would not trust it to make final eligibility decisions or take external actions without human involvement.

If the approval gate, evidence checks, or controlled-failure demonstration do not work reliably, I would defer using the approved-shortlist feature until those problems are fixed.

### What I Think Could Go Wrong

My biggest concern is that the system might treat an earlier approval as valid after the shortlist has changed. If a posting is modified, removed, or replaced, the gate must not rely on an approval associated with the previous proposal.

Another concern is approval expiry. A posting might still exist in the local memory but no longer be available on the employer's website. A technically valid approval fingerprint would not prove that the posting is currently live.

I am also concerned about incorrect eligibility decisions. The agent might mistake a keyword match for a suitable role or overlook location and authorization restrictions.

Finally, the agent could produce more recommendations than I can review carefully. I want the attention budget to create a real stopping point instead of allowing unreviewed items to pass through the gate.

### What I Will Verify Later

After implementing and running JS5, I will compare the observed results against these predictions.

I will record the actual number of new and disappeared postings, the shortlist size, the number of deferred items, the evaluation skip rate, and the number of escalated cases.

I will test whether changing, adding, or removing a posting invalidates an existing approval. I will also verify that expired approvals, unauthorized approvers, and proposals outside the approved scope are rejected.

For the controlled-failure demonstration, I will preserve the original failure prediction, the observed failure, the independent check result, and the reviewed recovery.

I will document which suggestions Claude made during development, which ones I accepted, which I modified, and which I rejected. I will also record any failed tests, unresolved weaknesses, and differences between what I predicted and what actually happened.

My final decision will depend on the evidence from the supervised run, not just whether the program completes without errors.

---

*The controlled-failure prediction will be recorded and committed separately, before that failure is triggered. My audit-note predictions will be recorded and committed before the independent review runs.*
