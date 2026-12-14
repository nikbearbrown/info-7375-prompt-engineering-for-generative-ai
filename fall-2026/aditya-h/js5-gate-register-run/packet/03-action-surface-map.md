# 3. Action-surface map

| action | who can do it | enforced by |
|---|---|---|
| GET the 3 job-board hosts | the agent | `jobwatch2/policy.py` ([JS2 policy](../../js2-loop-tools-diff/GATE.md) <!--says: Permission policy (enforced in code-->) |
| write `runs/`, `memory/` | the agent | the policy (writes only under `runs/`) and JS4's compare-and-swap ([JS4 premortem](../../js4-plan-evidence-memory/PREMORTEM.md) <!--says: lost update-->) |
| propose a shortlist | the agent | `agent5.py propose` |
| **approve** | **only Aditya, through a human channel** | `gate.verify` ([APPROVAL §2](../APPROVAL.md) <!--says: The approval predicate-->) |
| act (add to a *local* review list) | the agent, only after `gate.verify` says approve against a **fresh** listing | `agent5.act` |
| pause | Aditya (a `PAUSE` file) | `gate.check_pause` ([REGISTER §2](../REGISTER.md) <!--says: can pause it-->) |
| apply / email / message / log in | **nobody**: there's no code path | [REGISTER, Never](../REGISTER.md) <!--says: log in--> |

- **Choosing the least autonomy:** JS1 compared paste, file and an autonomous agent, and chose the [least autonomy that suffices](../../js1-contract-and-watch/ACTION-SURFACE.md) <!--says: least autonomy that suffices-->.
