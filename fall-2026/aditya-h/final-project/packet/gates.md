# Gates: ProductLens AI

Aditya Hasija · written: 2026-12-15 · gate document 5 of 6 · links: [plan](plan.md), [action-surface-map](action-surface-map.md), [data-boundary](data-boundary.md)

> **Provenance:** sections 12–15 are Aditya's own text, typed in chat on 2026-12-15 (interview round 3) and copied word for
> word by Claude Code (tab-separated tables converted to Markdown, wording unchanged). Claude Code wrote the document
> headings. Raw copy: [round 3](../interview/round-3-raw.md).

## 12. Gate 1 — Research Plan Approval

In addition to the research questions, source IDs, URLs, exclusions and budget, Gate 1 should display the feature being evaluated, the business objective, source access dates, source-content hashes, model mode and what data will leave the local machine.
- Approve: Authorizes research using only the displayed sources, scope, configuration and budget.
- Refuse: Terminates the run and records the reason without executing the research.
- Defer: Saves the current state without further research or model calls until the operator resumes and approves it.
The approval must be tied to the exact plan and underlying source contents, not just the displayed source names.

## 13. Gate 2 — Final Brief Approval

Gate 2 should display the complete brief, evidence supporting each claim, downgraded claims, unresolved evaluator findings, incomplete sections and actual budget usage. The operator should also be able to inspect the relevant source excerpts.

Approval only authorizes writing the reviewed brief to the designated out/ directory. It does not authorize publishing, sharing or acting on the recommendations.

An unresolved critical issue must block approval. Non-critical issues may be accepted if they are clearly disclosed and the operator records their reasoning. Both Markdown and HTML exports must accurately reflect the approved content.

## 14. Expiry and authority

An approval should expire after 24 hours or immediately if any content, source, configuration or budget covered by that approval changes. Only the designated human operator can approve a gate. The operator's entered name, timestamp, decision, reason where applicable, run ID and hash of the approved content must be recorded. An expired or mismatched approval requires a fresh review.

The typed operator name is a local accountability mechanism, not verified identity authentication.

## 15. Other gates

I want explicit human confirmation in the following situations:
- Enabling live mode: Requires confirmation of the data being transmitted and the execution and spending budgets.
- Resuming a deferred run: Requires confirmation of the saved state, remaining budget and validity of previous approvals. Expired or invalid approvals must be obtained again.
- Changing the budget: The system must never increase its own budget. Any increase requires a documented human decision and a newly approved plan. A run that exhausts its original budget should remain recorded as such, particularly during evaluation.
I do not want an excessive number of approval prompts during normal execution. Human intervention should be required when authority, spending, scope or the integrity of the final output changes.

> **Addendum by Claude Code, 2026-12-20, after the evaluation:** the web interface records Gate 1 and Gate 2 decisions through the CLI's own `gate --seen <sha256>` command.
> - It shows the exact gate text that the hash covers, so the binding, expiry and reason rules above apply unchanged.
> - On a mock-only server, the gates of live runs are shown read-only, and decisions on them are refused (test W29).
> - The hash covers the gate text, not the page layout.
> - Details: [evidence/web-interface-2026-12-20.md](../evidence/web-interface-2026-12-20.md).

