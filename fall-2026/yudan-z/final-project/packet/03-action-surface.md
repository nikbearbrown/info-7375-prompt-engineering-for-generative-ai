# 03 · Action-surface map

## Read, write, send

| Action | Where in code | Authority needed | Enforced by |
|---|---|---|---|
| **Read** a public job board (HTTPS GET) | `agent/final.py` OBSERVE | none beyond the allow-list; at most 12 requests and 180 s per run | `Policy.check_fetch` (https, GET, host on `config/allowlist.json`); the request budget in `limits()` |
| **Read** a single posting again (liveness lookup) | `agent/final.py` ACT, `agent/gate.py lookup` | none; at most 15 per run | `Policy.check_fetch`; `max_lookups` |
| **Write** run files (`runs/<run>/…`), memory (`runs/final-state/`) | everywhere | none, but only inside `runs/` | `Policy.check_write` refuses any path outside `runs/`, including `runs-evil/` and `..` |
| **Write** a decision record (`runs/approvals/`) | `agent/final.py decide` | **the approver**: listed in `config/approvers.json`, not claude/agent/assistant, interactive terminal, correct passphrase, confirm code = first 12 of the fingerprint | `decide()` (tests in `tests/test_final.py`, class `Gate`) |
| **Write** `config/approver-secret.json` | `set-passphrase` | the approver, in an interactive terminal | `set_passphrase()` |
| **Write** `approved-shortlist.md` | `agent/final.py check` | only when the verdict is APPROVED (P1–P7 hold) | `check()` |
| **Send** anything (email, message, application, login) | **nowhere** | — | there is no such tool. `Policy.check_tool` refuses `apply`, `send_email`, `send_message`, `login` |

## Things it must never do

1. Apply, email, message or log in anywhere.
2. Fetch from a host not on the allow-list, or use any method but GET.
3. Write outside `runs/`.
4. Record a decision without the approver's passphrase in an interactive terminal.
5. Approve a synthetic (fixture) or partial run.
6. Decide work-authorisation questions: it escalates them.

## Links

- [the never-list in code](../agent/policy.py) — "NEVER_TOOLS = {\"apply\", \"send_email\", \"send_message\", \"login\"}"
- [writes outside runs/ are refused](../agent/policy.py) — "is outside runs/"
- [the approver list](../config/approvers.json) — "yudan"
- [where each action lives in the loop](04-plan.md#steps) — "OBSERVE"
