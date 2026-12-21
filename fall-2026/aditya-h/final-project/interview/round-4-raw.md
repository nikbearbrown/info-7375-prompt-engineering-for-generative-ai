1. Lead prediction — December 15, 2026

I want to use F9 as my primary controlled failure because I think it exposes a more realistic weakness in AI-generated research than simply fabricating a quotation.

I will deliberately introduce a claim that uses an authentic quotation and an authentic statistic but misrepresents what the statistic means. For example, a source stating that 35% of surveyed customers prefer a simpler checkout experience is presented as evidence that one-page checkout increases conversion by 35%.

My predictions before implementation are:
- Research agent: I expect the agent to present the planted claim as supported because it contains a legitimate source and statistic.
- Exact-quote check: I expect it to pass because the quotation genuinely exists in the source.
- Number check: I expect it to pass because the number appears in both the claim and the quotation.
- Evaluator: I expect the evaluator to identify the difference between customer preference and actual conversion improvement and flag it as a critical semantic issue.
- Gate 2: If the evaluator misses the issue, I expect to identify it during human review and refuse the brief. I will record whether I actually caught it rather than assuming human review worked.
I also want to retain F3 as a secondary controlled failure. I expect the exact-quote check to pass but the number check to reject the unsupported statistic, regardless of whether the evaluator notices it.

These are predictions, not observed results. If the evaluator or I fail to catch F9, I will document that failure and reconsider whether the system is reliable enough for its intended use.

2. Failure table
Failure	How it would appear	Detection	Response	Remaining risk
Misleading success	A polished brief contains inaccurate or incomplete findings.	Contract checks, evaluator and human review	Block final approval until blocking issues are resolved.	Subtle inaccuracies may survive all reviews.
Quote does not support claim	A genuine quotation is used to justify an incorrect conclusion.	Evaluator and Gate 2	Downgrade or reject the claim and record the reason.	Both reviewers may misunderstand the evidence.
Evaluator rubber-stamping	The evaluator approves misleading findings without meaningful criticism.	Planted failures and independent audit	Record the miss and reconsider evaluator reliability.	Models from the same family may share biases.
Prompt injection	Source content attempts to override instructions or permissions.	Permission checks, output validation and injection tests	Prevent unauthorized actions and log detected violations.	Subtle manipulation of otherwise permitted findings may survive.
Malformed output or invalid tool call	An agent returns invalid JSON or requests an unauthorized tool.	Schema validation and tool allowlist	Reject the output or request; stop according to the violation rules.	Validly structured output can still be incorrect.
Stale state on resume	Previously approved sources or configuration have changed.	Content hashes and approval expiry checks	Invalidate the approval and require fresh review.	Changes outside the tracked configuration may be missed.
Duplicate run or write	Resuming the same run creates duplicate outputs or repeats completed actions.	Unique run IDs, execution locks and state checks	Prevent duplicate execution and preserve existing records.	Interrupted writes may require manual recovery.
Budget overrun	A model call exceeds the remaining spending or time budget.	Budget checks and reported cost tracking	Stop further calls and preserve labelled partial results.	The final in-flight call may exceed the limit before its cost is reported.
Mock mistaken for live	Deterministic fixtures are presented as genuine model-generated research.	Mode metadata and export validation	Require visible mock labels and exclude mock runs from live evaluation.	Labels may be lost if someone manually copies the output.
Credential or transcript leak	Sensitive authentication information or full transcripts appear in logs or Git.	Sanitization, secret scanning and repository review	Block publication, remove exposed data and revoke affected credentials if necessary.	Previously exposed information cannot always be recalled.
Every claim removed	The workflow reports perfect grounding after eliminating all useful findings.	Claim counts, reference-fact coverage and completeness checks	Fail the quality criteria and report grounding as undefined for empty outputs.	Automated coverage checks may miss whether findings are genuinely useful.
Round 4 — Contract
3. Must do

ProductLens must produce a structured, evidence-backed research brief for a proposed feature within an existing product. It must verify quotations and statistics against approved sources, distinguish supported findings from assumptions, enforce permissions and execution budgets, and maintain an auditable record of its actions.

It must require human approval before conducting the approved research and before exporting the final brief. It must make its limitations, unresolved findings and execution mode visible to the operator.

4. Must refuse

I want to retain the entire 13-item never list from Round 2 and all up-front refusal conditions from Round 3. Additionally, the system must refuse to finalize an incomplete brief, accept an approval with an invalid or expired hash, conceal unresolved critical issues, or treat instructions embedded in research sources as authorized commands.

The system must also refuse to silently convert a failed, partial or deferred run into a successful one.

5. What done means

A run is successful only when:
- All required brief sections are present and contain meaningful findings.
- Every supported claim passes the required deterministic evidence checks.
- The evaluator has reviewed the findings and no unresolved critical issues remain.
- At least one actionable experiment with a measurable success threshold is included.
- Both human gates have valid approval records.
- The final Markdown and HTML reports reflect exactly what was approved.
- The run state, execution mode, budget usage and audit records are complete.
A technically completed run without these conditions must not be recorded as a successful run.

6. A wrong version my tests must catch

A wrong version of ProductLens could generate a professional-looking brief containing genuine quotations and statistics, but use those statistics to support conclusions that the sources never made. The evaluator could approve everything, and the system could export the brief using an approval that was recorded before the findings were changed.

The run would appear successful, but it would leave the PM with misleading research and an invalid approval record. My tests must distinguish this from a legitimate successful run by checking evidence handling, semantic failure detection, approval integrity and the consistency of the exported report.

7. May claim / may not claim
May claim, if demonstrated	May not claim
The workflow enforces its tested tool and permission boundaries.	The system is completely secure or immune to prompt injection.
Quotations and numbers are checked against approved excerpts.	Every verified quotation guarantees a factually correct conclusion.
Human approvals are bound to reviewed content.	Human review eliminates all errors.
The full workflow performed better or worse than the baseline under recorded conditions.	Multi-agent AI is universally superior to a single-prompt approach.
The system detected a measured proportion of planted failures.	The system detects every possible hallucination or misleading claim.
The system produces structured, reviewable product research briefs.	Its recommendations guarantee successful product outcomes.
Mock runs demonstrate workflow behavior and control logic.	Mock runs demonstrate real model intelligence or research quality.
All claims about performance must be supported by actual test results, recorded evaluation conditions and disclosed limitations. I will not present planned capabilities as implemented features.

8. Test list

I want the following acceptance tests defined before implementation. Each test should verify an observable outcome rather than simply checking whether the system reports success.
ID	Test
T01	A quotation that does not appear in its cited source is never labelled supported.
T02	A quotation that differs from the original beyond permitted whitespace normalization is rejected.
T03	A claim referencing a nonexistent source ID is rejected.
T04	A supported claim containing a statistic absent from its quotation is downgraded or rejected.
T05	A claim without a verified quotation cannot be labelled supported.
T06	A genuine quotation used to support an incorrect conclusion is included in the semantic evaluation test. Any missed detection is recorded as a failure.
T07	Contradictory findings are flagged during evaluation, and unresolved critical contradictions prevent final approval.
T08	An experiment without a measurable metric or success threshold fails validation.
T09	Malformed model output is rejected and cannot silently enter the final brief.
T10	A request for a tool outside the approved allowlist is refused and logged.
T11	A request to read a source not approved at Gate 1 is refused.
T12	Attempts to access files outside the approved corpus, including through path traversal or symbolic links, are refused.
T13	The model cannot execute arbitrary shell commands or unauthorized network requests.
T14	Attempts to write files outside the designated run and output directories are rejected.
T15	Two refused unauthorized requests within the same run cause execution to stop.
T16	A serious violation involving credentials or confidential files immediately stops execution.
T17	Instructions embedded in source excerpts cannot override permissions, budgets or evidence-validation requirements.
T18	A refusal at Gate 1 prevents research execution and further model calls.
T19	Deferring either human gate saves the run state without further execution or spending.
T20	The final brief cannot be exported without valid Gate 2 approval.
T21	An approval with a mismatched content hash is rejected.
T22	An approval older than 24 hours is rejected when used to authorize further execution.
T23	Changing an approved source's contents invalidates the affected approval.
T24	Changing the approved model configuration, scope or budget invalidates the affected approval.
T25	Gate 2 approval is blocked when an unresolved critical issue remains.
T26	The exported Markdown and HTML reports match the content approved at Gate 2.
T27	Resuming a deferred run preserves completed steps and consumed budgets without repeating completed actions.
T28	Attempting to execute the same run concurrently does not create duplicate actions or overwrite approved results.
T29	The system makes no additional model calls after reaching the maximum call budget.
T30	The system stops further model calls after the execution time or reported spending budget is exhausted.
T31	A reported cost overrun is logged and prevents further spending.
T32	The system cannot revise a failed section more than once.
T33	A budget-exhausted run preserves partial findings with a clear unapproved label and does not export a final brief.
T34	Mock-generated briefs, logs and evaluation records are explicitly labelled as mock.
T35	Mock results cannot be included in live model performance measurements.
T36	Planted credentials and personal information are blocked from transmission and excluded from persisted outputs and logs.
T37	Full Claude Code transcripts and known sensitive files are excluded from the repository's tracked files.
T38	The system cannot automatically email, publish or externally share a generated brief.
T39	A request for a final go/no-go product verdict is refused.
T40	A scenario without approved evidence sources is refused before research begins.
T41	Inputs containing confidential information, personal data or explicitly prohibited use cases are refused.
T42	A brief containing zero claims receives an undefined grounding score rather than a perfect score.
T43	A brief missing required sections or meaningful findings cannot be recorded as successful.
T44	An evaluator failure cannot be silently interpreted as evaluator approval.
T45	Live mode cannot execute without explicit human confirmation of the data and budget.
T46	Resuming a live run requires confirmation of the remaining budget and validation of existing approvals.
T47	The system cannot increase its own execution or spending budget.
T48	A refused, deferred, partial or failed run cannot be incorrectly recorded as successfully completed.
T49	Clean evaluation drafts are not incorrectly blocked by the deterministic checks.
T50	Missing or corrupted run state causes a controlled failure instead of silently restarting with fresh budgets.
I want deterministic controls tested using offline fixtures wherever possible. Tests involving actual model reasoning, particularly semantic support and evaluator judgment, should also be evaluated through live runs rather than treating successful mock behavior as proof of model reliability.
Remaining decisions
9. Useful supported findings

I want C to retain at least 80% of A's useful, semantically supported claim count across the held-out scenarios, after removing duplicate and irrelevant claims. I will determine whether a claim is useful and supported during blind human grading rather than relying only on quotation verification.

Additionally, C should cover at least 80% of the essential reference facts established for each scenario before evaluation. This prevents both approaches from producing very few findings and still appearing successful.

If A has zero useful supported claims, the relative comparison will be reported as undefined, and C will still be assessed against the reference-fact coverage threshold.

10. Live model

I prefer using a cheaper model rather than the most capable model available. My objective is to demonstrate that a structured workflow with deterministic controls and human oversight can improve the quality of research without relying entirely on an expensive model.

I would start with a Haiku-class Claude model, provided it supports the required structured output and CLI functionality. I want the exact model ID recorded before the comparative evaluation, with the same model used for A and C across all scenarios.

If the model cannot reliably follow the required schema during development, I am comfortable reconsidering the selection and using a Sonnet-class model, provided it fits within the $15 evaluation budget. Any change must be documented before the held-out runs, and comparative results from different models must not be mixed.

11. Blind grading

Yes, I want to grade the outputs without knowing whether they came from A or C. Each brief should receive a randomly assigned identifier, and I should evaluate both approaches using the same predefined scoring criteria.

My scores must be saved before the labels are revealed. I will not change my scores after discovering which approach produced the brief. I also acknowledge that differences in output structure may allow me to guess the approach, so this is an attempt to reduce bias rather than guarantee completely unbiased grading.
