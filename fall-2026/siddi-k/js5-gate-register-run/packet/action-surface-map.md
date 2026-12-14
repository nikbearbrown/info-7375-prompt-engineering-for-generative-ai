# action-surface map

*Index page compiled by Claude on 2026-12-13 from the code and documents it links.*

| Action | Done by | Boundary | Where it is enforced |
|---|---|---|---|
| Read a job board | code (`js4/collect.py`, `js4/liveness.py`) | GET only, three public API hosts | [policy.py `ALLOWED_HOSTS`](../js4/policy.py "expects: ALLOWED_HOSTS = frozenset") |
| Judge a posting | Claude, through the CLI | text in, JSON verdict out; tools disabled, no session kept | [claude_cli.py](../js4/claude_cli.py "expects: --no-session-persistence") |
| Write a file | code | only under the write roots | [policy.py](../js4/policy.py "expects: WRITE_ROOTS = (") |
| Put a shortlist in front of a person | `python -m js5 release` | only when an approval for this exact evidence counts | [js5/__main__.py](../js5/__main__.py "expects: release refused: the shortlist is not released without a counting approval") |
| Approve | Siddi only, by Siddi's own account in Siddi's own terminal | never the agent, Claude or Jordan; but this is a name check on `--by`, and the records do not show who ran a command (reviewer finding 3) | [gate.py](../js5/gate.py "expects: AGENT_IDENTITIES") and [config/gate.json](../config/gate.json "expects: Siddi Kommuri") |
| Apply, email, message, log in | nobody | no code path exists; on the never-list | [REGISTER.md §3](../REGISTER.md "expects: I will never allow my agent to submit applications") |

Why Claude gets the smallest surface: [JS1 ACTION-SURFACE.md](../../js1-contract-and-watch/ACTION-SURFACE.md "expects: ## The choice: least autonomy that suffices").
The loop's own permission policy: [JS2 GATE.md §5](../../js2-loop-tools-diff/GATE.md "expects: ## 5. PERMISSION POLICY").

Next: the plan that uses these actions, [plan.md](plan.md "expects: # plan").
