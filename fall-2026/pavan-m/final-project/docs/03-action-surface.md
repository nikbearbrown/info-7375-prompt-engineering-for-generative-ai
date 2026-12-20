# 03 · Action-surface map

**Previous:** [02 data-boundary](02-data-boundary.md) · **Next:** [04 plan](04-plan.md)

What the system can **read**, **write** and **send**, and what authority each needs. Every rule marked *tested*
has a test in [tests/](../tests/).

## Read
| Who | What | Enforced by |
|---|---|---|
| Python code | `incidents/<id>/` files | [citeline/data.py](../citeline/data.py) |
| Claude, v1 | nothing: the log is pasted into the prompt; Claude Code's own tools are off (`--tools ""`) | [citeline/policy.py](../citeline/policy.py), *tested*; live probe: `NO_TOOLS` ([evidence/03](../evidence/03-tools-off-probe.txt)) |
| Claude, v2 | only three read-only MCP tools on **one** incident's `log.txt`: `incident_info`, `read_lines` (≤ 40 lines), `grep_log` (≤ 20 matches); 10 calls per diagnosis | [citeline/tools_v2.py](../citeline/tools_v2.py), [citeline/mcp_server.py](../citeline/mcp_server.py), *tested* (no tool takes a path or incident; the answer key is unreachable; the 11th call is refused) |
| Claude, v2 | Claude Code's own tools: **none** (`--tools ""`, `--strict-mcp-config`, `--allowedTools` = exactly the three) | [citeline/model_v2.py](../citeline/model_v2.py), *tested*; live probe: our tool reachable, file reading still `NO_TOOLS` ([evidence/07](../evidence/07-mcp-probe.txt)) |

## Write
| Who | What | Enforced by |
|---|---|---|
| Python code | only inside `results/`, through one function that refuses any other path | `safe_write` in [citeline/policy.py](../citeline/policy.py), *tested* |
| MCP server | only its seen record, inside `results/`; it refuses to start otherwise | [citeline/mcp_server.py](../citeline/mcp_server.py), *tested* |
| Claude | nothing | no write tool exists |

## Send
| What | To | Authority |
|---|---|---|
| The prompt (v1: with the whole log; v2: without the log) and, in v2, the lines the tools return | Anthropic, through the `claude` CLI | My college Claude Code seat |
| Nothing else: no email, messages, tickets, or network calls to the service | — | — |

## Never (DECISIONS 2)
No restarts, rollbacks, config changes, or calls to the service. The only irreversible thing the system does is
append to its own `results/` files, and a gate decision is only recorded when the card still matches ([05 gates](05-gates.md)).

## Where each agentic part lives
| Part | File |
|---|---|
| Loop: observe, decide, act, record, stop | [citeline/loop.py](../citeline/loop.py) |
| Budget (calls and minutes) | [citeline/budget.py](../citeline/budget.py) |
| Tools with a permission policy | v2: [citeline/tools_v2.py](../citeline/tools_v2.py) + [citeline/mcp_server.py](../citeline/mcp_server.py); policy: [citeline/policy.py](../citeline/policy.py) |
| State | `results/<run>/trace.jsonl`, `summary.json`, `decisions.jsonl`; no memory across runs, on purpose (CONTRACT section 7) |
| Stop condition (not "the model said done") | 3 runs per incident, 1 retry, budget checked before every call ([citeline/loop.py](../citeline/loop.py)) |
| Human gate | [citeline/gate.py](../citeline/gate.py), [citeline/review.py](../citeline/review.py) |
| Independent checks (no AI) | [citeline/checker.py](../citeline/checker.py), [citeline/seen.py](../citeline/seen.py) |
