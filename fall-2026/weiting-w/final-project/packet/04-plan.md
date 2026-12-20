# 04 — Plan

The agent's plan, as the loop runs it ([`stringwatch/loop.py`](../stringwatch/loop.py),
`Agent.decide`). Each edge names the evidence that the step happened: a line in
`out/trace.jsonl`.

| step | depends on | evidence on the edge | stop or refusal path |
|---|---|---|---|
| 1. `list_files` | the project path | trace: number of scripts and definition files | policy refusal → exit `refused` |
| 2. `build_index` | 1 | trace: count of names per kind | policy refusal → `refused` |
| 3. `read_script` (one at a time) | 2 | trace: file and number of references | script or tool-call budget → `budget`, partial report |
| 4. `check_name` (one per reference) | 3 | trace: `defined`, `not defined` or `unverifiable` | tool-call budget → `budget` |
| 5a. `suggest_rule` | 4 | trace: proposed, accepted, rejected | |
| 5b. `suggest_model` (after all scripts) | 4, and G1 | `g1-request.json`, `gate-g1.json`, trace with the raw answer | G1 pending/refused/deferred/stale → `gate_*`, nothing sent |
| 6. verify every suggestion | 5a or 5b | `rejected_suggestion` in the report | — |
| 7. `write_report` | 6 | `report.json`, `report.md`, `g2-request.json` | always written, marked partial if the run stopped early |
| 8. stop | `decide` returns nothing | last trace line: `{"exit": "done"}` | |
| 9. person reviews | 7, and G2 | `gate-g2.json`; `review` re-checks the fingerprint | G2 stale → report stays "Not reviewed" |

**Who picks the next step.** Steps 1, 2, 4 and 5a are mechanical. At 3, 5b, 7 and 8 the
driver chooses from the legal moves: the fixed rule by default, or Claude with
`--driver claude` ([`stringwatch/driver.py`](../stringwatch/driver.py)). A choice off the
list, or `stop` before the work is complete, is refused and recorded.

**Budget** ([`config/budget.json`](../config/budget.json)): 200 tool calls, 100 scripts,
10 suggester calls, 30 driver calls, 120 seconds. No command-line flag raises them.

## Links out of this document

- `../stringwatch/loop.py` -- contains `A model is never asked whether the work is finished.`
- `../config/budget.json` -- contains `"tool_calls": 200`
