# 10 · Transfer reflection and decision
*Written by Anisha.*

## What I will hand to an agent more readily

I will use an agent for repetitive tasks such as collecting public job postings, removing duplicates, organizing job information, identifying potential matches and preparing reports.

I am more comfortable delegating tasks when the agent has clear rules, limited permissions and evidence that I can independently review.

I will also use an agent to help generate test cases and identify possible failures, but I will remain responsible for deciding what the tests should prove.

## What I will keep practicing

I will continue practicing how to evaluate job descriptions, identify relevant requirements, write predictions before running tests and verify claims against actual evidence.

I also want to improve my understanding of approval mechanisms, permission policies, failure recovery and independent evaluation.

This project taught me that passing tests and having a high agreement rate do not automatically mean that an agent is reliable. I need to understand what the tests actually cover and what they leave unresolved.

I will keep final job selection, eligibility decisions, work authorization questions and approvals under human control.

## My decision: ship, narrow, defer, or stop

**Decision: NARROW**

I will use the agent only to collect, filter and organize job postings from the five approved public job boards.

The agent may prepare a shortlist of up to five postings for human review, but it must not apply for jobs, contact recruiters, access private accounts, make work authorization decisions or approve its own recommendations.

I will review the original postings and require fresh liveness evidence before approving a shortlist. If the evidence is missing, uncertain or contradictory, I will defer or refuse the decision.

## My reasons, from the evidence

1. The held-out evaluation contained 12 postings. The agent agreed with 10 of my 12 labels, but its only held-out keep was a posting I marked as must-skip. This showed me that agreement and skip rates alone can be misleading.

2. Across the development and held-out sets, only one of the four postings kept by the agent matched my keep labels. The resulting keep precision of 25% is not strong enough to support independent job selection.

3. My original four-job approval was refused because three postings were on my must-skip list. I accepted the refusal and narrowed the shortlist to the Stripe Data Analyst Intern position. This demonstrated the importance of a gate that can enforce rules even when I initially approve an unsuitable shortlist.

4. The independent review identified ten genuine concerns, including weaknesses in approval confirmation, approval revocation, identity verification, evaluation design and permission enforcement.

5. I prioritized fixing approval confirmation and approval revocation. In the new run, I reviewed the displayed proposal before entering the fingerprint confirmation. The gate returned APPROVE at 06:43:08 IST.

6. The controlled failure added a closed Lyft posting. The checker detected one contradiction, the gate refused the changed shortlist, and my approval was revoked.

7. After recovery, the checker returned one supported claim and zero contradictions. Although the recovered fingerprint matched the original fingerprint and the approval had not expired, the gate refused the revoked approval.

8. I provided a fresh approval after another HTTP 200 live check. At 06:44:47 IST, the gate returned APPROVE. This demonstrated that the fresh approval requirement was enforced in the tested recovery sequence.

9. The remaining limitations are important. Identity verification is weak, some writes bypass the permission policy, the evaluation sample is small, and the controlled failure does not prove that the actual report writer is fully reliable.

I chose NARROW rather than SHIP because the agent has demonstrated useful capabilities, but the evidence does not justify independent decision-making. I also chose not to STOP because the agent can still reduce repetitive work within a limited and supervised scope.

My biggest learning from this project is that human oversight is not simply clicking approve. It means understanding the evidence, questioning the agent's output, accepting valid criticism and being willing to refuse or narrow an action when the system is not reliable enough.

Final decision: NARROW
Decision owner: Anisha Gaikar
Date: December 21, 2026


---
## Evidence links
*Added by Claude Code (facts only; my words above are unchanged). Each link names a phrase its target must contain; `python3 tools/check_links.py` confirms it.*
- Held-out result: [../out/eval/heldout/result.md](../out/eval/heldout/result.md), which says: "**Agreement:** 10/12" and "Finance & Strategy Analyst Rotational Program"
- Development result: [../out/eval/dev/result.md](../out/eval/dev/result.md), which says: "**Agreement:** 17/20"
- My 4-job approval refused: [../out/dec21/gate_decision.json](../out/dec21/gate_decision.json), which says: "is on my must-skip list"
- The revoked approval refused after recovery: [../out/failure/recovered_gate.json](../out/failure/recovered_gate.json), which says: "was revoked at"
- My fresh approval: [../out/dec21/gate_decision_narrowed.json](../out/dec21/gate_decision_narrowed.json), which says: "2026-12-21T06:44:47+05:30"
