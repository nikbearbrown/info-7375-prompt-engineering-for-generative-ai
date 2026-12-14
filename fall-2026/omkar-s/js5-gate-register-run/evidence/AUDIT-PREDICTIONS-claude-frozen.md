## 1. The author's predictions (Claude Code, written before any review of this packet)

Frozen: `evidence/AUDIT-PREDICTIONS-claude-frozen.md`, sha256 in [TIMELINE](../evidence/TIMELINE.md "says: Audit-note predictions (Claude Code) frozen").

| # | predicted finding | where | I expect it to be | because |
|---:|---|---|---|---|
| C-1 | "The evaluation set was chosen, labelled and run by the same author who built the gate, so 67.9% is not an independent measure" | `js5/evalset.py` (`REAL`, the CONSTRUCTED list), APPROVAL §9 | **genuine** | it is true. The 7 CONSTRUCTED items are mine, and the closed-text rule was written after seeing one of them fail |
| C-2 | "REGISTER labels postings public but never checked them for people's names" | REGISTER §1, "Checked by a person?" | **genuine, already acknowledged** | the register says so itself. The right response is to defend with the passage, not to revise |
| C-3 | "The controlled failure is not a real failure because it was planted" | CONTROLLED-FAILURE Part A | **false positive** | the assignment asks for a failure triggered on purpose. The plant is labelled, and the 404s it met were real |

