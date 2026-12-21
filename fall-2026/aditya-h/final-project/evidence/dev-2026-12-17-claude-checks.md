# Development checks run by Claude Code, 2026-12-17

**Who ran these:** Claude Code, during the build. They are development checks, not the evaluation. S01 is a development
scenario (eval/split.json), so prompt checks on it are allowed before the held-out runs.

## 1. Live adapter smoke test (one call)
Command: a one-off Python call to `ClaudeCLIModel("haiku").complete(...)` asking for `{"ok": true}` and its tool list.
Observed (model output): `{"ok": true, "tools": [], "note": "No tool definitions are available in this conversation, so none are listed."}`
Reported model `claude-haiku-5-5`, cost $0.0003805, latency 5.53 s. Shows: `--tools ""` left the model with no tools.

## 2. Prompt format check on S01 (6 live calls, Haiku)
Script: scratchpad `prompt_smoke.py` (agent turn 1, three agent turn-2 drafts, evaluator, baseline; no gates, not a product run).
Observed:
```
turn1: {"tool_requests": [{"tool": "read_source", "source_id": "S01-B1"}, {"tool": "read_source", "source_id": "S01-B2"}, {"tool": "read_source", "source_id": "S01-B4"}]}
market schema errors: [] | claims: 4 | downgrades: []
customer schema errors: [] | claims: 5 | downgrades: []
risk schema errors: [] | claims: 5 | downgrades: [{'claim_id': 'K1', 'flags': ['quote_not_in_source']}]
evaluator: issues [('major', 'vague_experiment', 'E1'), ('major', 'vague_experiment', 'E2'), ('major', 'vague_experiment', 'E3'), ('major', 'vague_experiment', 'E4')]
baseline errors: []
model: claude-haiku-5-5 total cost: $0.0141
```
Reading: Haiku followed all three schemas. In one real draft the risk agent quoted text that was not in its source,
and the code check downgraded it (model output + code check). The evaluator flagged all four experiments as vague;
whether that is fair has not been judged by a person. No prompt was changed after this check.
