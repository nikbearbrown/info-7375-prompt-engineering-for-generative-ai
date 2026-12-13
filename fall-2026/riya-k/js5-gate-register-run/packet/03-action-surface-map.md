# 03 Action-surface map

Packet document 3 of 10. Capability is what the code can do; authority is who allowed it.

| Action | Can the code do it? | Authority | External? Reversible? |
|---|---|---|---|
| Read board lists (GET, https) | yes, only `boards-api.greenhouse.io`, `api.ashbyhq.com` (`../../js4-plan-evidence-memory/js4/policy.py`) | me, [REGISTER §3](../REGISTER.md) | external read; no effect on the site beyond 4 requests per fetch |
| Read local files | yes, this folder, `../js3-filter-tool-score/`, `../js4-plan-evidence-memory/` | me | local |
| **Propose** a shortlist | yes (`js5.cli propose`) | none needed: a proposal changes nothing | local file, frozen once |
| **Write** the apply-later list | yes, only through `gate.apply_decision` after the predicate passes | **my approve record only** ([05-gates](05-gates.md)) | local; rollback = delete the file |
| Revoke a decision | yes (`js5.cli revoke`) | me | local |
| Apply, email, message, log in, POST | **no code path** | nobody can grant it | would be external and irreversible, which is why it does not exist |
| Contact OGS | **no code path**; "escalate" only lists the item | me, outside the agent | not done in this assignment |

Trace of what actually ran: [07-evidence.md](07-evidence.md). The only write that happened is listed there.
