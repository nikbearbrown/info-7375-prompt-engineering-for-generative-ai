# 02 · Data boundary

**Previous:** [01 brief](01-brief.md) · **Next:** [03 action-surface](03-action-surface.md)

Labels follow the assignment's policy: public, synthetic, internal, personal, unknown.

| Source / file | Label | What it is | Leaves the machine? |
|---|---|---|---|
| [incidents/](../incidents/) `log.txt`, `raw_compose.log` | **synthetic** | Logs captured from the project's own breakable service ([service/](../service/)) under injected faults; no real users, requests or customers | v1: the whole log, in the prompt. v2: only the lines the tools return. Both go to Anthropic through Claude Code |
| [incidents/](../incidents/) `answer.json`, `meta.json` | **synthetic** | Answer keys computed from patterns in [scripts/scenarios.py](../scripts/scenarios.py) | Never; no tool can read them ([CONTRACT_V2.md](../CONTRACT_V2.md), tested) |
| [results/](../results/) | **synthetic** + one **internal** detail | Traces, model answers, scores, gate decisions. The v2 MCP config files (`results/*/mcp/*.json`), evidence logs and the MCP probe record **absolute paths that include my macOS user name** | Only by being in this repository |
| `decisions.jsonl` (reviewer name) | **personal** (mine, by choice) | My name as the gate reviewer, which the gate requires | Only by being in this repository |
| [evidence/](../evidence/) | **synthetic** | Saved command outputs | Only by being in this repository |
| Claude Code session and account | **internal** | My college Claude Code seat, used to call the model; credentials stay in Claude Code, never in this repo | Prompts and tool results go to Anthropic |
| Everything else on my machine (résumé, documents, downloads) | **personal** | Not read, not copied, not in this folder | No |

## Retention and deletion
- Incidents and results are kept in this repository as the evidence trail; they contain no personal data
  beyond my name and local paths.
- The containers and the Postgres data used to make incidents are disposable: `docker compose down -v` in
  [service/](../service/) deletes them.
- What Anthropic retains from model calls follows my college account's terms; I did not verify those terms
  (listed under *Not checked* in [SIGNOFF.md](../SIGNOFF.md)).
- `.venv/` and caches are not committed ([.gitignore](../.gitignore)).

## Other people's data
None. No one else's data, contacts or messages were used. If this were pointed at real logs, the data owner
would have to approve which logs may be sent to the model provider, and the people affected would need a way to
contest a result; that is out of scope here and is one reason the decision is **narrow** ([10 transfer-reflection](10-transfer-reflection.md)).
