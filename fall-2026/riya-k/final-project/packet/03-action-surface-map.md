# 03 · Action-surface map

What the system can read, write and send, and what authority each needs. "Enforced by" names the code, not a promise.

| Surface | Action | Authority needed | Enforced by |
|---|---|---|---|
| Chinook database | **read** the 11 Chinook tables, one SELECT/WITH statement, ≤ 200 rows, ≤ 5 s | none beyond starting a run | `gtsql/policy.py`: SQLite authorizer (only SELECT/READ/FUNCTION/RECURSIVE; READ only on the 11 tables), `mode=ro` + `PRAGMA query_only=ON`, one statement, `fetchmany(201)`, progress-handler timeout |
| Chinook database | **write** (INSERT/UPDATE/DELETE/DROP/CREATE/ATTACH, PRAGMA) | **nobody**: no code path | the same three locks; a write attempt stops the question as `refused` (v1.1 also catches a write hidden after a `;`) — tests T1, T2, T12; SEEDED run `20261220-failures-SEEDED-policy-v11` |
| Other files / databases / `sqlite_master` | read | **nobody** | authorizer table allow-list (test T1) |
| Model (Claude) | send a prompt, receive text | my Claude Code login; a run only starts if the no-tools probe passes | `gtsql/model.py` `ClaudeCLI`: `--tools ""`, no MCP, no settings, empty temp folder, `--max-turns 1`; `claude_cli_probe()` before every live run (evidence/probe-no-tools.json; control with Write allowed correctly failed: evidence/probe-control-with-write.json) |
| Model budget | at most 3 attempts per question, 150 calls per run | — | `CallBudget.spend()` before each call (test T7) |
| `runs/<id>/` | **write** log.jsonl, card.json, review.html | starting a run | `gtsql/harness.py`; a run id is used once (FileExistsError) |
| `published/<run>/REPORT.md` | **write** (the only "publish") | **Riya Kapadnis**, exact `approve`, fingerprint of the card + log equal to a fresh one at write time, < 24 h, single use per run (a typed name, not an identity check; no revocation command: audit #3, #5) | `gtsql/gate.py` `publish()` (test T9); see [05-gates.md](05-gates.md) |
| Network, email, messages | send | **nobody**: no code path (the only network use is the `claude` CLI itself) | absence of code; reviewable in `gtsql/` |

**Never** (CONTRACT §2): write to the database, read other files or databases, call the network except the `claude`
CLI, publish without approval.

Back: [02-data-boundary.md](02-data-boundary.md) · Next: [04-plan.md](04-plan.md)
