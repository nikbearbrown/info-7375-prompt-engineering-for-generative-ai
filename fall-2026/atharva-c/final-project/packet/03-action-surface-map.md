# 03 · Action-surface map

*Drafted by Claude from `sf/policy.py`; each row is enforced in code and tested where a test is named.*

| Action | Who can do it | Authority needed | Enforced by | Test / case |
| :--- | :--- | :--- | :--- | :--- |
| Read `data/dev_clean.parquet`, dev faults | loop, export, revise, evaluate | none | `Policy.check_read` | — |
| Read `data/heldout_clean.parquet`, held-out faults | **evaluate only** | none | `Policy.check_read` (role `loop` refused), `faults.catalogue` filter | `test_loop_cannot_read_heldout`, `test_loop_never_sees_heldout_faults`, `test_proposer_context_never_contains_heldout` |
| Read `data/reserve_clean.parquet` | `evaluate --reserve`, **once** | none; ledger refuses a second read | `sf/evaluate.py` ledger | — (not tested: a test would itself read the reserve) |
| Run SQL | loop, evaluate, export (rescore) | specs only, compiled from templates | `sf/spec.py` validate + compile; DuckDB `enable_external_access=false`, `lock_configuration=true` | `test_rejects_sql_smuggled_into_values_and_expr`, `test_external_access_is_off_after_load`, FC01–FC03 |
| Write `out/`, `state/` | loop, evaluate, revise | none | `Policy.check_write` | `test_loop_writes_only_out_and_state`, `test_symlink_out_of_out_is_blocked` |
| Write `approvals/` | `sf.approve`, **the human's command** | a person types the fingerprint prefix | role `approve` | `test_only_export_writes_dbt_project_and_only_approve_writes_approvals` |
| Write `dbt_project/` | `sf.export` | an approval passing E1–E6 | role `export` + `gate.export_checks` | `ExportGate` tests, FC06–FC08 |
| Write `budget.json`, `owners.json`, `faults/`, `data/` | **nobody in code** | a dated commit by Atharva | `PROTECTED` in `sf/policy.py` | `test_loop_writes_only_out_and_state` |
| Send: model call | loop in `claude` mode | Atharva's signed-in CLI; budget `max_model_calls` | `sf/proposers.py` `ClaudeCLI` (`--tools ""`: the model gets no tools) | `max_model_calls` check in `sf/loop.py` (no live test) |
| Send: anything else (HTTP, email, messages) | **nothing** | — | no such code exists | code inspection only |
| Merge or deploy the dbt suite | **outside the system** | a person | not automated | — |
| MCP: `list_faults`, `score_suite`, `explain_fault`, `propose_suite` | **any MCP client** (an AI agent) | none; dev data only | role `mcp` in `sf/policy.py` (reads dev data and fault files, writes `out/` only); the server registers only these four tools | `tests/test_mcp.py` (13 tests), `out/evidence/mcp-e2e-20261217.txt` |
| MCP: approve, export, revise, held-out or reserve evaluation | **no MCP client** | — | no such tool exists; role `mcp` cannot read held-out data or write `approvals/`, `dbt_project/` | `test_exactly_four_tools`, `test_mcp_role_cannot_read_heldout_or_reserve`, `test_mcp_role_writes_only_out` |

**Things it must never do.**

- Write a test into the dbt project without a matching human approval.
- Read held-out data during generation.
- Execute model-written SQL.
- Send anything except the claude-mode prompt.
- Change its own budget, owners or fault catalogue.
- Let an MCP client approve, export, or see held-out faults or data.
