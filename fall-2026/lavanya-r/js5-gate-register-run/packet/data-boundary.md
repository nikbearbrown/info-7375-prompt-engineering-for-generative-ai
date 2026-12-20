# data-boundary — Job-Search Agent 5

_Index page compiled by Claude (2026-12-13); the linked documents are the content and their authors are named there._

- **The register (sources, classification, storage, retention, deletion):** [REGISTER.md §1 Data](../REGISTER.md#1-data) — each data type labelled public, synthetic, mixed or personal; retention is honest about public Git history; the agent saves postings unredacted (stated there).
- **Never-list and allow-list:** [REGISTER.md §3 Never](../REGISTER.md#3-never).
- **Enforced in code:** [JS2 GATE.md §5 Permission policy](../../js2-loop-tools-diff/GATE.md#5-permission-policy) — three https hosts, GET only, reads/writes limited to named folders, enforced in `agent/policy.py`.
- **Provenance on every stored fact:** [JS4 MEMORY.md §1](../../js4-plan-evidence-memory/MEMORY.md#1-the-state-file-has-a-version-and-every-fact-says-where-it-came-from).
- **This boundary constrains the action surface:** see [action-surface-map.md](action-surface-map.md).
