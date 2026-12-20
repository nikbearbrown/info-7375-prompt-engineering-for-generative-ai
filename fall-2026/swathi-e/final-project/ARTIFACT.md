# Artifact

**Date:** December 18, 2026  
**Author:** Swathi Baba Eswarappa

## 1. What the artifact is

My artifact is a supervised agentic system that investigates historical employer sponsorship-related filing evidence. It is intended to help job seekers research employers using historical Department of Labor (DOL) LCA data.

The system retrieves relevant filing records, classifies the evidence, performs independent checks and records its findings. Cases requiring human judgment are referred to a review gate.

Instead of providing a simple yes or no answer about sponsorship, the system preserves the evidence behind its classification and allows a human reviewer to examine it.

## 2. Inputs and outputs

### Inputs

- Employer name.
- Job posting title.
- Historical DOL LCA filing data.
- Run configuration, including execution budgets (retrieval limits are fixed in the code: 10 candidates and 30 newest Certified filings per candidate).

### Outputs

| Output | Purpose |
|---|---|
| Sealed evidence record | Preserves retrieved evidence, the classification and independent-check results. |
| Pre-gate classification | Records the system's classification as match, no match or ambiguous. |
| Review proposal | Presents evidence requiring a human decision. |
| Decision receipt | Records an actual human APPROVE, REFUSE or DEFER decision, its reason and the proposal fingerprint. |
| Run state and logs | Record execution progress, conflicts, budget usage and the reason the run stopped. |

The evidence records and human decisions are kept separate so that a later review does not overwrite the original system classification or change the recorded evaluation score.

## 3. Example output

The synthetic demonstration includes two employers with similar Northstar names.

In DEMO-1-002, a deliberately incorrect fixture response cites filing evidence associated with the wrong employer. The independent checker detects the problem using the expected synthetic entity, and the proposal is referred for human review.

The end-of-run conflict check also identifies a filing cited by two different employers. Both affected inputs are blocked from release.

This example demonstrates the independent checks, conflict detection and human review mechanism.

It is a SEEDED demonstration using synthetic data and predefined fixture responses. It is not evidence that the live model independently generated or corrected this failure.

During the stranger run, the participant recorded a REFUSE decision for DEMO-1-002. This human review is documented in STRANGER-RUN.md.

The demonstration can be reproduced using the commands in README.md sections 4–6.

## 4. How to use the artifact correctly

The reviewer should examine the retrieved filing evidence and the independent-check results before making a decision.

The human gate supports three decisions:

- APPROVE: accept the evidence presented in the reviewed proposal, subject to the system's release restrictions.
- REFUSE: reject the proposal when its evidence is incorrect or insufficient to support acceptance.
- DEFER: leave the proposal pending when additional evidence or investigation is needed.

The reviewer must provide a reason and confirm the proposal fingerprint. The fingerprint binds the decision to the specific proposal version reviewed.

APPROVE is refused for a proposal whose independent check failed, so no receipt is saved. For a proposal blocked by an end-of-run conflict whose independent check passed, an APPROVE receipt may be recorded, but the result is never authorized for use.

Approval means accepting the reviewed historical evidence within the defined scope. It does not establish that the employer currently offers sponsorship.

## 5. What the artifact must not be used for

The system must not be used to:

- Guarantee that an employer currently sponsors international applicants.
- Determine an individual's immigration or visa eligibility.
- Treat a historical Certified LCA filing as evidence of a current job vacancy.
- Guarantee occupational relevance between a filing and a current job posting.
- Make autonomous application or employment decisions.
- Replace human judgment when employer identity or available evidence is uncertain.

My final decision is NARROW. I consider the system suitable for supervised historical filing research as an academic prototype, not for autonomous or high-stakes decision-making.

The supporting limitations and reasons for this decision are documented in EVIDENCE.md, AUDIT-NOTE.md and TRANSFER-REFLECTION.md.

## 6. Where the artifact is located

The working implementation is available in the final-project directory of my GitHub branch:

https://github.com/BESWATHI/info-7375-prompt-engineering-for-generative-ai/tree/final-project-swathi-e/fall-2026/swathi-e/final-project

| Location | Contents |
|---|---|
| agent/ | Agent implementation, permissions, retrieval, state and human gate. |
| tests/ | Automated tests and regression tests. |
| fixtures/ | Synthetic demonstration and recovery data. |
| evaluation/ | Evaluation tools, recorded results and failure-case evidence. |
| packet/ | Project requirements, plans, data boundary and gate contract. |
| README.md | Requirements, execution commands and evidence references. |
| tools/ | Data extract, DOL search and pre-flight isolation scripts. |
| config/ | manifest.json with the frozen data and split hashes. |

The implementation used for the historical evaluation was frozen at commit 0ff90d73. The post-freeze conflict-blocking correction was committed in 64d45abb.

The corrected implementation has 219 passing automated tests. The historical held-out results remain unchanged.

To reproduce the public synthetic demonstration, follow README.md sections 4–6. The private evaluation inputs, reference labels and historical run folders are not included in the public repository.
