# 08 · Artifact

Packet document 8 of 10 ([index](README.md)).

The working system is this folder. The exact way to run it, the toolchain list and the expected
output of each command are in [README.md](../README.md). The contract it must meet is
[GATE.md](../GATE.md).

| Part | Where |
|---|---|
| The loop (observe, decide, act, record, stop) | `agent/run.py` |
| Tools and the permission policy | `agent/common/policy.py`, `agent/common/net.py`, `agent/boards/`, `agent/claude/` |
| State / memory | `agent/state.py` (`state/seen.json`, `state/queue.json`) |
| Budget | `agent/budget.py` |
| Decide rules and quote check | `agent/decide.py`, `agent/quote_check.py` |
| Human gate | `agent/gate.py`, `python -m agent gate <run folder>` |
| Tests | `tests/` (144 passing, `evidence/f11-pause-pytest.txt`) |
| Evaluation | `eval/`, [EVAL_REPORT.md](../EVAL_REPORT.md) |

What does not run without extra setup: the Claude steps need Claude Code installed and logged in
(`claude -p`), or `ANTHROPIC_API_KEY` for the API line. The tests and the rule-only baseline need
neither.
