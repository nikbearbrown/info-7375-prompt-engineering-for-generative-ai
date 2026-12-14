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

## 2026-12-13: After the Run, the Review and the Recovery

*Drafted by Claude Code on 2026-12-13 from the committed records and from what I decided during these sessions. I reviewed, corrected and confirmed it on 2026-12-13. Everything above this heading is unchanged from 2026-12-10 (`66c5656b`).*

### My predictions against what happened

| What I predicted on 2026-12-10 | What happened |
|---|---|
| **§1:** about 15 new and 10 disappeared postings at Anthropic; about 20 and 15 at OpenAI | **98 new and 52 no longer listed at Anthropic; 73 and 56 at OpenAI.** I underestimated how fast these boards change in under a week, by roughly four to seven times. The 8 Anthropic postings looked up were all gone (404); OpenAI's removals cannot be confirmed |
| **§1:** about 12 proposed | **44 proposed,** all `review`; 1,577 skipped and 1 escalated of 1,622 |
| **§2:** review 10, defer about 2, nothing dropped or auto-approved | **10 reviewed and 34 deferred.** None was dropped or auto-approved. The budget held, but at the 24-hour expiry 34 postings go unreviewed |
| **§3:** skip about 70% of the evaluation set | **62.3% (33 of 53)**, but 16 of those skips are dead postings that never reach the agent's code. Without them it is 45.9%. In the live run itself the agent skipped 97.2% |
| **§3:** keyword-only matches would be the hard part | The three keyword-only cases were all skipped. The hard cases appeared at **my** review instead: I approved only **2 of the 10** postings the agent ranked highest. I did not foresee that the agent's best proposals would be the weak point |
| **§3 and §5:** authorization would be uncertain; 2–4 escalations | **3 escalations** in the evaluation set and 1 in the live run. The review and its check then showed that the authorization patterns **miss four common phrasings**. I predicted the uncertainty; I did not test for phrasings I had not written down |
| **§4:** a changed proposal voids the old approval | **Confirmed.** In the controlled failure, one changed location made the gate refuse my old approval under P2, while the unchanged control was accepted |
| **§6:** the reviewer finds at least two weaknesses; perhaps that liveness is not verified adequately, and that the independent checker shares assumptions with the code | **14 findings, and both of my examples came up.** On liveness: F8 (the gate keeps no raw P7 evidence) and F4 (a shortlisted posting is never re-checked). On shared assumptions: F7 (the checker re-implements the same canonical line). The largest defect was one I did not predict: F4, a shortlist that keeps an item after a later refusal |
| **§7:** initial preference to narrow | **NARROW** ([transfer-reflection](packet/transfer-reflection.md)) |

Under "What I Think Could Go Wrong" I worried about two things:
- **An approval surviving a changed shortlist.** The gate stopped exactly that in the controlled failure. But a nearby problem was real: the shortlist itself is not corrected after a later refusal or removal.
- **A posting no longer live despite a valid approval.** That is still open: nothing re-checks a shortlisted posting.

### What I checked, changed and learned

- **I made the decisions the system could not make:**
  - my batch-1 approvals (2 approve, 8 refuse);
  - all 53 evaluation labels;
  - the LIVE selection rule (option B, plus the dead stratum);
  - the controlled-failure scenario and its recovery decision;
  - which files the reviewer would not see;
  - my verdict on each of the 14 findings;
  - the decision to disclose F4 and the authorization gaps rather than fix them on the last night.
- **My batch-1 reasons are not recorded.** Before deciding, I read a Claude Code review of each posting against Priya's résumé, and I approved the same two postings it recommended. The record cannot show whether that was my independent judgment (finding F6).
  - I did not preserve individual reasons for all eight refusals at the time. The approval record shows my two approvals and eight refusals, but not the reasons for each. I cannot reliably reconstruct those reasons now. In future reviews, I would record a short explanation for every decision before comparing it with Claude's recommendation.
- **Agreement is not evidence when I can see the answer.** My labels agreed with the agent 53 of 53 times, but I wrote most of them knowing what the agent had done. The one place my own reading disagreed with the agent's ranking, batch 1, was not a case in the set.
- **What the independent review added:** a defect in the code (F4) and contradictions between my documents and the code (F5, F8, F10). Neither my tests nor my own reading had found them. It also overstated a few things, which the factual check corrected ([review/REVIEW-CHECK.md](review/REVIEW-CHECK.md)).

### What I accepted, modified or rejected from Claude

- **Accepted:**
  - the drafts of APPROVAL.md (from my decisions 1–11), REGISTER.md (with my nine governance decisions) and the packet;
  - the JS3-first classification order (IMPLEMENTATION-NOTES note 1);
  - the batch-1 recommendation (see F6 above);
  - the recommendation to withhold my predictions from the reviewer;
  - the method of the review.
- **Modified:**
  - Claude's controlled-failure draft: I required a genuinely independent checker, a paired control, a recovery that needs my fresh decision, and an honest date;
  - the LIVE selection rule: I chose option B and added the 8 dead postings;
  - several finding verdicts: I judged F6 and F12 only partly genuine, and F9 and F11 intentional.
- **Declined:** fixing F4 and the authorization patterns tonight. I chose to disclose them instead of changing code under deadline pressure.
- **Claude's own errors, found during the work:**
  - a wrong version (WV9) started live workers in a test copy until a folder guard was added;
  - invented OpenAI IDs in an early evaluation draft were replaced with verified ones;
  - a test run that overlapped another one had to be stopped and regenerated;
  - "shares no code" overstated the checker's independence;
  - a citation was off by one line;
  - a claim described the proposal as already expired.

  Each was caught, by Claude's own checks or by the review, and corrected or disclosed.

### Still unresolved

- **The shortlist is not maintained** after an item is added (F4; [APPROVAL.md §8](APPROVAL.md)).
- **Authorization phrasings:** the rules miss common ones (F2).
- **Evidence and enforcement:** P7 keeps no raw evidence (F8), and a resume without a record is not prevented (F10).
- **People:** the contest route is incomplete (F13), and the escalated posting L06 has no recorded advice.

**My sign-off is given:** SIGNED — NARROW, by me, on 2026-12-13 ([SIGNOFF.md](SIGNOFF.md)).

### Traceability

| Step | Commit |
|---|---|
| My predictions; APPROVAL.md; register and pre-run packet | `66c5656b`, `7591cb64`, `37f79c7a` |
| Gate code; network-isolated tests and evaluation set | `8a946392`, `af2c3230` |
| My 34 labels; my controlled-failure prediction | `035431a8`, `ca35be66` |
| Live run and proposal; my approval 1; the gate applied | `4c71974c`, `63f58ebe`, `39bd1682` |
| 19 LIVE cases; my LIVE labels | `35e67247`, `1b8a5ecd` |
| PM1 tools; trigger; recovery; Results | `48ac7b53`, `9b2cfac3`, `f53c8e43`, `f0fd61fc` |
| Evaluation scored | `186e3a32` |
| Claim graph and packet | `30052f0f`, `3db012e5` |
| My audit predictions; review prompt and runner; review response; factual check | `61627881`, `3c7725f8`, `63c1677b`, `fcdba467` |

Tests and checks: [checks/](checks/), one dated folder per run. Prompts: the independent review's prompt is [review/independent-review-prompt.md](review/independent-review-prompt.md).
