# gates — Job-Search Agent 5

_Index page compiled by Claude (2026-12-13); the linked documents are the content and their authors are named there._

- **The approval gate (JS5):** [APPROVAL.md](../APPROVAL.md) — the proposal and expiry ([§1](../APPROVAL.md#1-the-proposal)), who may approve ([§2](../APPROVAL.md#2-the-approval-predicate)), the fingerprint and what invalidates a yes ([§3](../APPROVAL.md#3-the-fingerprint)), refuse / not yet / ask someone else ([§4](../APPROVAL.md#4-refuse-defer-escalate)), the evaluation set ([§5](../APPROVAL.md#5-the-evaluation-set)) and the attention budget ([§6](../APPROVAL.md#6-attention-budget)). Code: `agent/approval.py`, tests `tests/test_approval.py`.
- **The run gate (JS2, still in force):** [JS2 GATE.md §1 Exits](../../js2-loop-tools-diff/GATE.md#1-exits), [§2 Budgets](../../js2-loop-tools-diff/GATE.md#2-budgets), [§5 Permission policy](../../js2-loop-tools-diff/GATE.md#5-permission-policy).
- **The JS4 pre-run gate** (clean tree, budgets match the plan): [JS4 PLAN.md §2 Steps, row S0 "Gate"](../../js4-plan-evidence-memory/PLAN.md#2-steps) (refusal paths in [§5](../../js4-plan-evidence-memory/PLAN.md#5-stop-conditions-and-refusal-paths); corrected after review nit 1).
- **What happens while review is pending:** the gate returns "not yet"; postings beyond 8 wait in a queue ([APPROVAL.md §6](../APPROVAL.md#6-attention-budget)).
