# CONTRACT v2 — MCP tools (written before any v2 code)

Decisions 12–19 in DECISIONS.md. v1 (CONTRACT.md) stays frozen and runnable; v2 adds to it, it does not replace it.

## 1. What changes from v1
- The log is **not** in the prompt. Claude gets an instruction and three read-only MCP tools, and must look things up.
- The answer contract is **unchanged** (CONTRACT.md section 2): `{"cause", "cited_lines", "reason"}`, same parser, same single retry.
- One new independent check: **seen**. Every cited line must be a line the MCP server actually returned to Claude.

## 2. The tools (`citeline/tools_v2.py`, served by `citeline/mcp_server.py`, server name `citeline`)
| Tool | Returns | Limits |
|---|---|---|
| `incident_info()` | line count and the services that appear in the log; no line text | — |
| `read_lines(start, end)` | `[{"line": n, "text": ...}]`, 1-based, inclusive, clipped to the log | at most 40 lines per call; `start >= 1`, `start <= end` |
| `grep_log(pattern)` | matching lines with numbers, and whether the list was cut | at most 20 matches; regex at most 200 characters; an invalid regex is refused |

## 3. Permission policy, enforced in code (each rule has a test)
- **One incident per server.** The incident is fixed when the server starts (environment), never chosen by Claude: no tool takes an incident, a path, or a file name.
- **Read-only, log only.** The server reads `incidents/<id>/log.txt` and nothing else. The answer key (`answer.json`) and `meta.json` are never readable through a tool.
- **Incident ids are validated** (`^[a-z]+-[0-9]{2}$`, and the folder must exist); anything else stops the server before it serves.
- **Tool-call cap: 10 per diagnosis.** The 11th call, and every call after, is refused. Refused and invalid calls count toward the cap.
- **The seen record** is written only inside `results/`, through `policy.safe_write`; a seen-file path outside `results/` stops the server before it serves.
- **Claude Code's own tools stay off** (`--tools ""`, `--strict-mcp-config`), and `--allowedTools` lists **exactly** the three `mcp__citeline__…` tools. `--max-turns` bounds the conversation.

## 4. The seen check (`citeline/seen.py`)
`check_seen(answer, seen) -> bool`: true when every cited line is in `seen`. An abstention citing nothing passes.
In the loop, a run whose seen check fails **fails the checker** and goes to the human gate, with or without an answer key.

## 5. Loop hooks (`citeline/loop.py`, v1 behavior unchanged by default)
- `prompt_fn(inc)`: builds the prompt per incident (v2 passes the log-free prompt).
- `bind_model(inc)`: returns the model callable for that incident (v2 starts a server for that incident only).
- A model may return `raw` (v1) or `(raw, seen)` (v2). With `seen`, the run records it and adds the seen check.
- `prompt_meta`: records the prompt version and hash actually used.

## 6. Prompt v2 (`citeline/prompt_v2.py`)
Same task and answer format as v1, version `v2`, with its hash recorded per run. It contains no log text and names the three tools.

## 7. Evaluation (decisions 16–17)
Frozen v1, v2 and the keyword baseline on held-out set 2 (ho-06..ho-10, abl-06..abl-10), run once, after predictions are committed.
v2 may be tuned on dev only. Budget: 40 calls, 30 minutes.
