# Packet link check

12 links, 0 failing.

| Document | Link | Phrase the target must contain | Result |
|---|---|---|---|
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.lever.co"} | OK: says it |
| 03-action-surface-map.md | [budgets.json](../budgets.json) | liveness_gets_per_run | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | only GET (read-only) is allowed; the agent never applies, messages, emails or logs in | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | WRITE_DIRS = ("data", "out", "state", "logs") | OK: says it |
| 03-action-surface-map.md | [js5/io.py](../js5/io.py) | Every JS5 write goes through the same policy | OK: says it |
| 03-action-surface-map.md | [js4/memory.py](../js4/memory.py) | StaleWrite | OK: says it |
| 03-action-surface-map.md | [budgets.json](../budgets.json) | claude_max_cost_usd_per_run | OK: says it |
| 03-action-surface-map.md | [js5/approve.py](../js5/approve.py) | the typed name must match the | OK: says it |
| 03-action-surface-map.md | [js5/gate.py](../js5/gate.py) | APPROVERS = {"Anisha"} | OK: says it |
| 03-action-surface-map.md | [js5/gate.py](../js5/gate.py) | EXPIRY = timedelta(hours=24); LIVE_MAX_AGE = timedelta(hours=2); BUDGET = 5 | OK: says it |
| 03-action-surface-map.md | [tools/final_recover.py](../tools/final_recover.py) | my earlier approval is NOT reused | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | path {u.path} refused: the agent never applies | OK: says it |
