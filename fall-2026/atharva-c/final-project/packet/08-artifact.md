# 08 · Artifact

The working system is this folder: `sf/` (code), `tests/`, `data/`, `faults/`, `evalset/`, `dbt_project/`. The exact commands, the toolchain and what has and has not run are in the [README](../README.md#run-it-from-a-fresh-clone).

| Module | Role in the loop |
| :--- | :--- |
| `sf/loop.py` | the loop, its budget and exits |
| `sf/proposers.py` | the decide step: heuristic / claude / replay |
| `sf/spec.py` | validation and the only SQL compiler |
| `sf/db.py` | sandboxed DuckDB tool |
| `sf/faults.py` | catalogue access and fault injection |
| `sf/policy.py` | permission policy |
| `sf/gate.py`, `sf/propose.py`, `sf/approve.py`, `sf/export.py` | the human gate |
| `sf/evaluate.py` | held-out and reserve evaluation |
| `sf/revise.py` | a person's recorded revision |
| `sf/failcases.py` | the deliberate failure cases |
| `sf/mcp_tools.py`, `sf/mcp_server.py` | the same tools for outside agents over MCP: dev data only, no approve or export |

**Known limits of the artifact as delivered:**

- No claude-mode run.
- The MCP server is checked by tests and a scripted client, not yet from Claude Desktop or Claude Code.
- Tested on one Mac only ([README, What did not run](../README.md#what-did-not-run-or-is-not-done)).
