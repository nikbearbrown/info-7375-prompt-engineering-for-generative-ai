# 03 · Action-surface map

| Action | Allowed? | Who | Enforced by |
|---|---|---|---|
| GET a board listing or a posting URL | yes, allow-listed hosts, https only | agent | `Policy.check_fetch` |
| write files | under `runs/` only | agent | `Policy.check_write` in the gate code; fixed paths in JS4 code (JS4 R7) |
| record a decision on a proposal | yes | **only Yudan** | `config/approvers.json`, `--confirm` fingerprint |
| apply, e-mail, message, log in | **never** | nobody | the tools do not exist |
| send a draft | **never** | nobody | the agent writes no drafts |

- [The never-list in code](../agent/policy.py) — "NEVER_TOOLS = {\"apply\", \"send_email\", \"send_message\", \"login\"}"
- [Its test](../tests/test_gate.py) — "def test_b17_never_tools_refused"
- [Who may approve](../config/approvers.json) — "The agent and Claude are never approvers."
- [The agent cannot approve: test](../tests/test_approval_gate.py) — "def test_agent_cannot_approve"
- [Never-list in the register](../REGISTER.md#3-never) — "apply, email, message, or log in."
- [The open gap: older writes not policy-checked](../PLAN.md) — "JS4's own writes — the store, the worker outputs, the commit step — do not call `Policy.check_write`."
