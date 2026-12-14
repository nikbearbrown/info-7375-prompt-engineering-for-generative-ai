# 3. Action-surface map

*Packet document 3 of 10. Previous: [data-boundary](data-boundary.md "says: What crosses the boundary, by class"). Next: [plan](plan.md "says: Plan"). Written by Claude Code, 2026-12-12.*

Capability is what the code *can* do. Authority is who may make it happen. The map separates the two.

| surface | capability (code) | authority | external? reversible? |
|---|---|---|---|
| **read** boards | GET to 3 allow-listed hosts (`js3/js2/transport.py` through `policy.py`) | anyone who runs `python3 -m js4.run`; budgets set by Omkar ([JS4 PLAN §6](../../js4-plan-evidence-memory/PLAN.md#6-budgets "says: Who can change them: Omkar only")) | reads only |
| **read** a posting again (recheck) | GET to the per-posting endpoint (Greenhouse, Lever) or the board list (Ashby) | the gate, at `check --live` and `release` | reads only |
| **ask Claude** | `claude -p`, no tools, one fresh session, posting text as data | the watchers, within the Claude budget | sends public posting text to Anthropic; cost recorded |
| **write** memory and runs | `state/`, `runs/` (`js4/store.py`) | the watchers | local; a run folder is never reused |
| **propose** | `proposals/<run>-<fp16>.json` | `js5.proposal build` | local; a proposal file is never overwritten |
| **decide** | one appended line in `approvals/decisions.jsonl` | **Omkar only**, at a terminal ([APPROVAL.md §2](../APPROVAL.md#2-the-approval-predicate "says: Who may give it:")) | local; a later decision replaces an earlier one, and none is deleted |
| **release** | `approved/<date>-<fp16>.md` | the gate, only when the verdict is APPROVED | local; nothing is sent |
| **pause** | a `PAUSED` file makes every verdict DEFERRED | anyone with the folder; only Omkar removes it ([REGISTER.md §2](../REGISTER.md#2-owners "says: Only Omkar removes it.")) | local |
| **publish** (`git push` to the public course repo) | not the agent: Claude Code runs it only when Omkar says "push" | **Omkar** | **external and, for history, irreversible** |
| apply, email, message, log in | **absent**: no code for them, and `policy.check_action` denies them by name | nobody | — |

## Where this came from

JS1 compared three surfaces for the same task. Omkar chose the narrowest one ([JS1 action surface](../../js1-contract-and-watch/action-surface/ACTION-SURFACE.md "says: i will go with way 1 because claude only reads the postings and gets it to me")).

Claude still only reads postings and returns text. Everything with an effect is Python, with a named authority. The one external, irreversible action in the whole project is publication, and it sits with Omkar.
