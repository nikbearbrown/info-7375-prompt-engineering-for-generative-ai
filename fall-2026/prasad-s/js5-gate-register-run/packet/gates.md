# gates

Chapter 15: consequential proposals bound to exact content and responsible decisions, with evidence, effects, rollback limits, expiry, and what happens while review is pending.

- **What a yes lets happen.** [APPROVAL.md §0](../APPROVAL.md#0-what-a-yes-lets-happen).
- **Exact content.** A yes names the SHA-256 of the proposal's exact bytes ([APPROVAL.md §2](../APPROVAL.md#2-the-fingerprint)), and its approved copy is kept.
- **Responsible decisions.** Only I give a yes, through the approval command ([APPROVAL.md §3](../APPROVAL.md#3-the-approval-predicate)); the agent's own writes need my flag for one path at a time ([GATE.md §5](../GATE.md#5-permission-policy)).
- **Expiry and scope.** 48 hours from the observation, and the boards and response files the proposal names ([APPROVAL.md §1](../APPROVAL.md#1-the-proposal)).
- **While review is pending.** A deferred or escalated proposal waits, and nothing acts on it ([APPROVAL.md §4](../APPROVAL.md#4-no-not-yet-and-someone-else)); the deferral case that asks a person is [REGISTER.md §5](../REGISTER.md#5-deferral-stop-and-ask-a-person). A proposal over ten postings is deferred whole and split ([APPROVAL.md §6](../APPROVAL.md#6-attention-budget)).
- **Rollback limits.** A withdrawal bars the same bytes for good; a refusal does not bar a later approval; no tool remakes a run's proposal; approvals.tsv is append-only ([APPROVAL.md §4](../APPROVAL.md#4-no-not-yet-and-someone-else), [§7](../APPROVAL.md#7-what-this-gate-does-not-do)).
- **Evidence.** The answer key, [gate_cases.md](../tests/expected/gate_cases.md), one test per case; and [the supervised run](../tests/expected/supervised_run_2026-12-07.md#9-results-logged-2026-12-07-after-the-runs), every step predicted first.

## Changelog
- **v1 — 2026-12-08.** Drafted by Claude (Claude.ai) in the review chat at my request, from the record it links; every link is checked by tools/check_claims.py; the decisions are mine.
