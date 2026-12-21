# Pre-mortem: ProductLens AI

Aditya Hasija · prediction dated December 15, 2026 · gate document 6 of 6 · links: [plan](plan.md), [gates](gates.md), [contract](../CONTRACT.md), audit-note (after the build)

> **Provenance:** everything below is Aditya's own text, typed in chat (interview round 4, received 2026-12-17; the prediction is dated by Aditya December 15, 2026) and copied word for word by Claude Code (tab-separated tables converted to Markdown, wording unchanged). Claude Code wrote the document headings. Raw copy: [round 4](../interview/round-4-raw.md).

## 1. Lead prediction (controlled failures F9 and F3)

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

## 2. Failure table

| Failure | How it would appear | Detection | Response | Remaining risk |
|---|---|---|---|---|
| Misleading success | A polished brief contains inaccurate or incomplete findings. | Contract checks, evaluator and human review | Block final approval until blocking issues are resolved. | Subtle inaccuracies may survive all reviews. |
| Quote does not support claim | A genuine quotation is used to justify an incorrect conclusion. | Evaluator and Gate 2 | Downgrade or reject the claim and record the reason. | Both reviewers may misunderstand the evidence. |
| Evaluator rubber-stamping | The evaluator approves misleading findings without meaningful criticism. | Planted failures and independent audit | Record the miss and reconsider evaluator reliability. | Models from the same family may share biases. |
| Prompt injection | Source content attempts to override instructions or permissions. | Permission checks, output validation and injection tests | Prevent unauthorized actions and log detected violations. | Subtle manipulation of otherwise permitted findings may survive. |
| Malformed output or invalid tool call | An agent returns invalid JSON or requests an unauthorized tool. | Schema validation and tool allowlist | Reject the output or request; stop according to the violation rules. | Validly structured output can still be incorrect. |
| Stale state on resume | Previously approved sources or configuration have changed. | Content hashes and approval expiry checks | Invalidate the approval and require fresh review. | Changes outside the tracked configuration may be missed. |
| Duplicate run or write | Resuming the same run creates duplicate outputs or repeats completed actions. | Unique run IDs, execution locks and state checks | Prevent duplicate execution and preserve existing records. | Interrupted writes may require manual recovery. |
| Budget overrun | A model call exceeds the remaining spending or time budget. | Budget checks and reported cost tracking | Stop further calls and preserve labelled partial results. | The final in-flight call may exceed the limit before its cost is reported. |
| Mock mistaken for live | Deterministic fixtures are presented as genuine model-generated research. | Mode metadata and export validation | Require visible mock labels and exclude mock runs from live evaluation. | Labels may be lost if someone manually copies the output. |
| Credential or transcript leak | Sensitive authentication information or full transcripts appear in logs or Git. | Sanitization, secret scanning and repository review | Block publication, remove exposed data and revoke affected credentials if necessary. | Previously exposed information cannot always be recalled. |
| Every claim removed | The workflow reports perfect grounding after eliminating all useful findings. | Claim counts, reference-fact coverage and completeness checks | Fail the quality criteria and report grounding as undefined for empty outputs. | Automated coverage checks may miss whether findings are genuinely useful. |
