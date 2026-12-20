# Transfer Reflection

**Date:** December 18, 2026  
**Author:** Swathi Baba Eswarappa

## 1. What I would delegate to an agent

After completing this project, I would be more comfortable delegating implementation, repetitive testing, file comparisons, integrity checks and evidence organization to an agent.

Claude Code helped implement the system using my plans and requirements. Claude Code helped identify the symbolic-link permission weakness. The separate independent audit session identified the missing enforcement of end-of-run conflict blocks, which the builder subsequently reproduced and corrected.

I found the test-first approach particularly useful. For the conflict-blocking correction, 10 of the 15 new regression tests failed before implementation. After the correction, all 219 tests passed without changing the existing tests.

In future projects, I would also use a separate AI session to audit the implementation. However, I would verify its findings rather than automatically accept them. The auditor's incorrect statement about the keep-list test demonstrated that reviewers can also make mistakes.

## 2. What I would continue doing myself

I would continue taking responsibility for defining the problem, selecting the data, establishing the data boundary, deciding what the system is allowed to do and making the final reference-label decisions.

I would also retain responsibility for defining the expected behavior of the human gate and deciding which failures are acceptable.

During the evaluation, I personally recorded APPROVE, DEFER and REFUSE decisions. These decisions required judgment about whether the available evidence was sufficient. I would not delegate these decisions to the model because doing so would defeat the purpose of the human gate.

I would continue practicing code inspection, interpreting evaluation results and checking whether the evidence actually supports a claim. Passing automated tests does not necessarily mean that the system is reliable in every real-world situation.

## 3. What I learned from the evaluation

My original expectation was that at least 36 of the 40 held-out cases would be classified correctly. The actual result was 31 of 40, or 77.5%, under the frozen scoring rules.

The system referred 10 cases for human review, which was more than I predicted. The independent checks also failed to identify an occupation error and a case counted as an incorrect legal-entity match under the frozen scoring rule.

Further examination showed that the legal-entity result may involve an employer naming difference rather than two genuinely different legal entities. I retained the original score because changing the scoring rule after examining the held-out results would make the evaluation less defensible.

Six of the nine held-out errors involved truncated filing evidence. This suggests that retrieval limits deserve further investigation, although it does not establish that truncation caused the errors.

I also learned that a successful synthetic recovery demonstrates how the system behaves with corrected evidence. It does not establish that the live model can independently recover from the same failure.

## 4. What I checked and what I did not check

### Checked

- I reviewed the development and held-out evaluation results.
- I personally made and recorded human-gate decisions.
- I reviewed the stranger-run observations and decided which documentation changes were needed.
- I reviewed the independent audit findings and approved the corrective actions.
- Claude Code verified the regression tests, recorded results, file hashes and receipt integrity. I reviewed its reported findings.

### Not checked

- I did not independently reproduce every technical verification performed by Claude Code.
- I did not obtain a second independent labeller for the reference labels.
- I did not complete the human review of every referred proposal.
- I did not establish operating-system-level isolation for the model CLI.
- I did not repeat the historical held-out evaluation after the post-freeze implementation changes.
- The updated README was not tested again by the original stranger-run participant.

### What I am not claiming

I am not claiming that the system guarantees correct employer identification, verifies occupational relevance, predicts current sponsorship availability or determines an applicant's immigration eligibility.

A historical Certified LCA filing is evidence of a past filing, not a guarantee that an employer currently has a vacancy or will sponsor a particular applicant.

## 5. Final decision: NARROW

My decision is to narrow the scope of the system rather than release it as a fully reliable sponsorship decision-making agent.

The system demonstrates an agentic loop, enforced tool permissions, persistent state, explicit stopping conditions, independent checks and a human approval gate.

However, the held-out accuracy, occupation-verification gap, employer naming uncertainty, retrieval limits and incomplete human review prevent me from treating its results as definitive.

I would use the system only as a supervised tool for investigating historical employer filing evidence. Its results should support further investigation, not replace human judgment or determine whether someone should apply for a job.

I would improve occupation verification, employer identity resolution and targeted retrieval before expanding its scope. I would also use independently labelled evaluation data and stronger isolation controls to evaluate those improvements.

I sign off on the system as a bounded academic prototype with the limitations documented in EVIDENCE.md and AUDIT-NOTE.md. I withhold sign-off for autonomous or high-stakes use.

## 6. Staying in the driver's seat

The most important lesson from this project is that delegating implementation does not mean delegating responsibility.

AI assistance helped me build, test, audit and document the system, but I remain responsible for its permitted scope, evaluation decisions, accepted changes and final claims.

I would rather submit a system with clearly documented limitations than present a stronger result that the available evidence does not support.
