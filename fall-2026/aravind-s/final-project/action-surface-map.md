# Action surface map: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026. Document 3 of 10.

Draft, 2026-12-08, for Aravind's review. Drafted with Claude Code from the dated records cited below. Aravind reviewed it on 2026-12-13 and asked for no changes.

## 1. How to read the map

Each row is one thing Klaxon can do. **Capability** is what the code can do. **Authority** is who may let it happen, and through which gate. The two differ: code can roll back a deploy, but only Aravind's typed id lets it run. Every row is code inspection at `06f95af` unless it says otherwise. What each read touches, and where its result goes, is in [data-boundary.md](data-boundary.md).

## 2. The map

| Surface | Verb | Capability | Authority | Effect |
|---|---|---|---|---|
| `list_metrics`, `query_metrics` | read | Prometheus, GET on 127.0.0.1:9090 ([tools.py](klaxon/src/klaxon/agent/tools.py#L10)) | The model calls tools within the loop's budget of steps, tool calls and time ([loop.py](klaxon/src/klaxon/agent/loop.py)). The run itself needs his OK first: a rule. | Local. Changes nothing. |
| `search_logs` | read | Loki, GET on 127.0.0.1:3100 | The same | Local. Changes nothing. |
| `search_traces`, `get_trace` | read | Tempo, GET on 127.0.0.1:3200 | The same | Local. Changes nothing. |
| `service_health`, `recent_deploys` | read | Compose: `docker context inspect`, `compose ps`, `inspect`. kind: as `klaxon-reader`, get, list and watch on pods, events, deployments, replicasets and statefulsets ([01-klaxon-access.yaml](klaxon/deploy/kind/01-klaxon-access.yaml#L20)) | The same | Local. Changes nothing. |
| `money_check` | read | The database as `klaxon_readonly`, the provider's API by GET, Kafka on 127.0.0.1:9094 ([live.py](klaxon/src/klaxon/checks/live.py)) | The same | Local. Changes nothing. |
| The alert rules | read | Five rules on Prometheus and the money check ([alerts.py](klaxon/src/klaxon/alerts.py)) | None needed. | Local. Changes nothing. |
| The evidence panel | read | "FastAPI on 127.0.0.1, GET and HEAD only". "It only reads evidence/." ([server.py](klaxon/src/klaxon/panel/server.py)) | Whoever starts it on his Mac. | Local. Changes nothing. |
| The diagnosis and its `fix_action` | propose | A diagnosis in a fixed format may name one action: `rollback_deploy`, on one of four services ([contract.py](klaxon/src/klaxon/agent/contract.py), [catalog.py](klaxon/src/klaxon/agent/catalog.py)) | The model proposes. Code plans it from the live state, or refuses ([actions.py](klaxon/src/klaxon/agent/actions.py)). | Nothing changes. |
| A repair plan | propose | Planned and proven on an in-memory SQLite copy of the ledger. Writes nothing ([repair.py](klaxon/src/klaxon/checks/repair.py)). | Code, when the money is still wrong. | Nothing changes. |
| The model call | send | `claude -p` on his seat, with no tools ([claude_code.py](klaxon/src/klaxon/agent/claude_code.py#L97)). CI and the offline tests block it (`KLAXON_NO_LIVE_MODEL`). | His OK before each live run, recorded in DECISIONS.md. The make targets say "his OK first". A rule, not a code gate. | **External.** The prompt goes to the model provider. It cannot be recalled. |
| The run's own records | write | `run.json`, the trace, `tool-results.jsonl`, `gate.jsonl`, the model recording, in the run's folder ([fault_runs.py](klaxon/src/klaxon/fault_runs.py), [model.py](klaxon/src/klaxon/agent/model.py)) | None. Every run writes them. | Local files until a push makes them public. Before a push, a person can delete one by hand. |
| The damage clock and verification | read | Code reads the money while a request waits ([damage_clock.py](klaxon/src/klaxon/checks/damage_clock.py): "The model sees none of it"), and health and money after an action ([verify.py](klaxon/src/klaxon/agent/verify.py)). | Runs while a request waits, and after an approved action. | Local. Changes nothing. |
| The rollback, on Compose | write | Recreates one service's container with its earlier behavior settings, waits until it is healthy, and logs the deploy ([deploys.py](klaxon/src/klaxon/patient/deploys.py), [actions.py](klaxon/src/klaxon/agent/actions.py)). | Aravind types the request's id in his own terminal within 10 minutes (`make approve`, [gate.py](klaxon/src/klaxon/agent/gate.py)). See [gates.md](gates.md). | Local. Reversible by a person: the log keeps the settings it replaced. Klaxon runs no undo: "every undo is a person's call". |
| The rollback, on kind | write | As `klaxon-rollback`: get, list, watch and patch on four named deployments; get and list on replicasets ([02-klaxon-rollback.yaml](klaxon/deploy/kind/02-klaxon-rollback.yaml#L27)). Its token lasts an hour, in `.kind/`, not committed. | The same gate. | Local, on kind on his Mac. Reversible by a person, the same way. The role guards objects, not fields. |
| The repair | write | One transaction as `ledger_writer`, which can add ledger rows and never change or delete one ([20-schema.sql](klaxon/docker/postgres/initdb/20-schema.sql#L98)). Each wrong posting gets a reversal. Refused on any difference from the plan ([money_repair.py](klaxon/src/klaxon/money_repair.py)). | Aravind types the plan's id in his own terminal (`make repair-apply`). "that Klaxon never repairs money is a rule". See [gates.md](gates.md). | Local. No row is ever edited or deleted. `make repair-undo` posts each reversed posting again, as new rows ([money_repair.py](klaxon/src/klaxon/money_repair.py#L26)). The repair's `processed_events` rows stay. |
| The postmortem draft | send, write | "the facts by code, the narrative by Claude in one recorded call, its numbers checked" ([postmortem.py](klaxon/src/klaxon/agent/postmortem.py), [Makefile](klaxon/Makefile#L271)) | `make postmortem`, his OK first. | The send is external and cannot be recalled. The draft is a local file until pushed. |
| His labels | write | `make label`: "typed in your terminal (refused without one), saved beside it once" ([Makefile](klaxon/Makefile#L248), [labels.py](klaxon/src/klaxon/labels.py)) | Aravind only. | Local until pushed. |
| Faults | write | A gated run injects a fault, and "then the fault is cleared" ([faults.py](klaxon/src/klaxon/faults.py), [Makefile](klaxon/Makefile#L180)). | His OK first: a rule. | Local. Clearing undoes it. |
| Publishing: `git push`, a PR, the Canvas upload | publish | **None in Klaxon.** Its only git calls are `git status` and `git rev-parse`. | Aravind's word, each time ([CLAUDE.md](klaxon/CLAUDE.md#L41)). | **External.** A pushed history cannot really be deleted. |

## 3. What makes each read read-only

- **Permission: the system refuses a write.** Postgres: `klaxon_readonly` has SELECT only, with read-only transactions by default and a statement timeout. "The grants are the real guard" ([10-roles.sh](klaxon/docker/postgres/initdb/10-roles.sh#L25)). kind: `klaxon-reader` may only get, list and watch. No Secrets, no logs or exec, no other namespace ([01-klaxon-access.yaml](klaxon/deploy/kind/01-klaxon-access.yaml#L1)).
- **Code only: a changed process could write.** Prometheus, Loki, Tempo and the provider's API get only GET requests, with no redirects or proxies ([tools.py](klaxon/src/klaxon/agent/tools.py#L314)). Docker gets only three read commands, but it would take any command from a process running as Aravind. Kafka's listener on 127.0.0.1:9094 takes no login and acts as a super user ([compose.yaml](klaxon/compose.yaml#L99); known gap 22, [STATUS.md](klaxon/docs/STATUS.md#L518)).
- **A check at start.** The loop refuses to start if its tool server offers any tool not marked read-only and non-destructive ([loop.py](klaxon/src/klaxon/agent/loop.py), [mcp_client.py](klaxon/src/klaxon/agent/mcp_client.py)). It checks the marks, not the code behind them.

## 4. What the agent cannot do at all

Checked on 2026-12-08 against `tools.py` and the model call. `PYTHONPATH=src make claude-command`, which calls nothing, printed:

```
claude --print --output-format stream-json --verbose --model claude-opus-5-5 --system-prompt '<the system prompt>' --tools '' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --disable-slash-commands --safe-mode --restricted --permission-mode dontAsk --permission-prompts none --no-session-persistence
```

It also printed: "Working folder: a new empty temporary folder, removed after the call", and "Timeout: 300 s, then the whole process group is killed".

- **The model runs nothing itself.** No built-in tools, no MCP servers, no skills, no settings, no transcript. Its first event is checked as it arrives, and "a reply that ran a tool or took more than one turn" is refused ([claude_code.py](klaxon/src/klaxon/agent/claude_code.py)).
- **Its only tools are eight reads.** `PYTHONPATH=src make tools` listed them: list_metrics, query_metrics, search_logs, search_traces, get_trace, service_health, recent_deploys, money_check. "Nothing here can restart, redeploy, write or delete." ([tools.py](klaxon/src/klaxon/agent/tools.py#L10))
- **It cannot reach past this Mac.** Every source must be this Mac, or the tools refuse to start.
- **It cannot act on its own diagnosis.** It only proposes. An action needs Aravind's typed id at a terminal.
- **It cannot change or delete a ledger row.** No role Klaxon uses can.
- **It cannot read a Kubernetes Secret or a container's secrets.** The reader role has no Secret access, and the tools never show a setting named like a URL, password or secret.
- **It cannot publish.** Klaxon has no push, PR or upload code.

Its limits:
- "Its limit, said plainly: any process running as Aravind can approve." And: "That Claude never approves is a rule; the log is a record for after the fact, not a lock." ([gate.py](klaxon/src/klaxon/agent/gate.py#L34))
- The first-event check does not look at Claude Code's built-in plugins or agent types. The demo run's first event listed 5 plugins and 4 agent types (Claude Code's own first event, saved in the run's recording, 2026-12-07). What they do is not recorded.
- The OK before a live run is a rule, not a code gate.
- Any admin policy of his university applies to each call ([claude_code.py](klaxon/src/klaxon/agent/claude_code.py#L10)).

## 5. External or irreversible effects

1. **The model call: external, cannot be recalled.** Every run, judge, calibration, postmortem and check call. What it carries: [data-boundary.md](data-boundary.md), section 3.
2. **Publishing: external, cannot really be undone.** A push, a PR or the Canvas upload is Aravind's, at his word each time.
3. **The repair: local, permanent rows.** Ledger rows are never edited or deleted. A repair and its undo both stay in the books as rows. The undo restores the balances, not a clean history.
4. **The rollback: local, reversible by a person.** It replaces a running service's container.
5. **Faults: local, reversible.** Clearing a fault undoes it.

No other row sends anything off this Mac. The stack talks to no real payment company ([compose.yaml](klaxon/compose.yaml#L2)).

---

**Draft notes (removed before the freeze):**
- Aravind reviewed it on 2026-12-13 and asked for no changes.
- The two links to [gates.md](gates.md) were checked on 2026-12-08: its section 2 holds the rollback and repair gates.
- Three authorities are rules, not code: the OK before a live run, that Claude never approves (gate.py), and that Klaxon never repairs money (money_repair.py).
- Reads guarded by code only: Docker, the HTTP sources, and Kafka on 127.0.0.1:9094 (known gap 22).
- Not verified: what Claude Code's 5 built-in plugins do.
