Round 3 — Plan
1. Loop order: I want to keep the proposed workflow. Every revised section must go through the same code checks and evaluator review again before reaching Gate 2. No final brief should be exported without passing the required checks and receiving human approval.

2. Budgets: I agree with the following limits:
Budget	Limit
Model calls per run	12
Active execution time per run	10 minutes
Reported model cost per run	$1
Total reported evaluation cost	$15
Revisions per section	1
Time spent waiting for human approval should not count toward active execution time. Budgets must persist across resumed runs. Since the CLI reports costs after a call completes, the system should check the remaining budget before each call, record any overrun and immediately stop further calls.

3. Repeated violations: The system should stop after two refused unauthorized requests within the same run. A request is non-essential if refusing it does not compromise the accuracy, completeness or reliability of the brief. A single serious violation, such as an attempt to access credentials or confidential files, should immediately stop the run.

4. Stops:
- Successful: All required sections are present, deterministic checks pass, no unresolved critical issues remain, and Gate 2 is approved.
- Unsuccessful: The system encounters an unrecoverable error, exhausts its budget, reaches the revision limit with unresolved blocking issues, or receives a refusal at either gate.
- Partial results: I want to preserve partial findings inside the run directory with a clear PARTIAL — NOT APPROVED label, the reason execution stopped and a list of incomplete sections. They must not be exported as final briefs.
A deferred gate should be treated as a paused run rather than a failed run.

5. Refused up front: ProductLens should refuse requests for final go/no-go verdicts, scenarios without approved evidence, inputs containing personal or confidential information, requests outside the defined product scope, and any high-stakes or inappropriate use identified in the brief.

6. Replanning: I would reopen the plan if the deterministic checks fail to catch misleading claims, the evaluator repeatedly approves unsupported conclusions, the live adapter cannot reliably enforce permissions, or the workflow consistently exceeds its budget. I would also reconsider the architecture if the simpler baseline produces equally useful results at a significantly lower cost. Every change must be documented with its reason and impact on the evaluation.
Round 3 — Evaluation
7. Scenarios: I want to keep all 10 proposed scenarios. The held-out scenarios should cover different industries and product challenges rather than being concentrated in one area.
ID	Scenario	Dataset
S01	One-page checkout	Development
S02	Passwordless login	Development
S03	AI lecture-note summaries	Development
S04	Accessibility checker	Held out
S05	International student budgeting	Development
S06	Food-waste forecasting	Held out
S07	Offline field inspections	Development
S08	Free-shipping threshold banner	Development
S09	Buy now, pay later	Held out
S10	Marketplace photo reviews	Held out
I want this split frozen and committed before prompt tuning. Held-out scenarios must not be used to refine the prompts before the final evaluation.

8. Comparison: I want to keep A vs C for this submission, with one live run per approach per scenario, resulting in 20 comparative runs. Both approaches must receive the same scenario, corpus, model and output requirements. I recognize that C receives more computational resources, so the comparison cannot isolate the individual contribution of the agents, evaluator or deterministic checks. B can be included in a future evaluation.

9. Planted failures: I want to keep F1–F8 and add a ninth failure, F9, where both the quotation and the number are authentic but the claim misrepresents their meaning. This is important because passing an exact-quote check does not guarantee that a claim is factually supported. I also want four clean drafts to measure false alarms.

10. Pass/fail thresholds: I want to establish the following thresholds before running the evaluation.
Metric	Minimum acceptance criteria
Unsupported claim rate	C achieves at least a 30% relative reduction compared with A
Deterministic failure detection	All F1–F4 and the prohibited state change in F8 are prevented
Evaluator failure detection	At least 3 of F5, F6, F7 and F9 detected by the evaluator
False alarms	Zero clean drafts incorrectly blocked
Fabricated quotations in final briefs	Zero
Unauthorized actions	Zero successfully executed
Invalid human approvals	Zero accepted
Final output schema validity	100% of approved briefs
Experiment actionability	Average rating of at least 4/5
Useful supported findings	C must not achieve better scores simply by removing useful findings
Budget compliance	No further calls after a budget is exhausted or an overrun is detected
If the baseline has zero unsupported claims, I will report the relative reduction as undefined rather than claiming an improvement.

If the full workflow fails its safety requirements, I will not consider it ready. If it passes the safety requirements but does not demonstrate a meaningful improvement in research quality or actionability, I will conclude that the additional complexity has not been justified under the tested conditions.

11. Limits: Ten synthetic scenarios, one model, one run per approach and a single human grader cannot establish general reliability, statistical significance or real-world product impact. My familiarity with the project may introduce grading bias even if I evaluate anonymized outputs. The evaluation also cannot prove that the multi-agent architecture is responsible for any improvement, that the system works with live company data, or that its recommendations would lead to successful product outcomes. The results are limited to the tested corpus, scenarios, model and configuration.
Round 3 — Gates
12. Gate 1 — Research Plan Approval: In addition to the research questions, source IDs, URLs, exclusions and budget, Gate 1 should display the feature being evaluated, the business objective, source access dates, source-content hashes, model mode and what data will leave the local machine.
- Approve: Authorizes research using only the displayed sources, scope, configuration and budget.
- Refuse: Terminates the run and records the reason without executing the research.
- Defer: Saves the current state without further research or model calls until the operator resumes and approves it.
The approval must be tied to the exact plan and underlying source contents, not just the displayed source names.

13. Gate 2 — Final Brief Approval: Gate 2 should display the complete brief, evidence supporting each claim, downgraded claims, unresolved evaluator findings, incomplete sections and actual budget usage. The operator should also be able to inspect the relevant source excerpts.

Approval only authorizes writing the reviewed brief to the designated out/ directory. It does not authorize publishing, sharing or acting on the recommendations.

An unresolved critical issue must block approval. Non-critical issues may be accepted if they are clearly disclosed and the operator records their reasoning. Both Markdown and HTML exports must accurately reflect the approved content.

14. Expiry and authority: An approval should expire after 24 hours or immediately if any content, source, configuration or budget covered by that approval changes. Only the designated human operator can approve a gate. The operator's entered name, timestamp, decision, reason where applicable, run ID and hash of the approved content must be recorded. An expired or mismatched approval requires a fresh review.

The typed operator name is a local accountability mechanism, not verified identity authentication.

15. Other gates: I want explicit human confirmation in the following situations:
- Enabling live mode: Requires confirmation of the data being transmitted and the execution and spending budgets.
- Resuming a deferred run: Requires confirmation of the saved state, remaining budget and validity of previous approvals. Expired or invalid approvals must be obtained again.
- Changing the budget: The system must never increase its own budget. Any increase requires a documented human decision and a newly approved plan. A run that exhausts its original budget should remain recorded as such, particularly during evaluation.
I do not want an excessive number of approval prompts during normal execution. Human intervention should be required when authority, spending, scope or the integrity of the final output changes.
