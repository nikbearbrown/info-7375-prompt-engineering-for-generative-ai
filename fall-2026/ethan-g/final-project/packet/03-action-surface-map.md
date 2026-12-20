# Action-surface map

*Drafted by Claude Code from the code, for Ethan to check. Ethan's check: Checked by Ethan on 2026-12-19; changes: none.*

What each part of DataSentry can read, write and send, and the authority each action needs. "Enforced by" names the
code that makes it so; the rules are in [CONTRACT.md](../CONTRACT.md) sections 3, 10, 11 and 15.

## The two agents

| Actor | Can read | Can write | Can send | Cannot (enforced by) |
|---|---|---|---|---|
| **Planner** (claude-sonnet-5-5, its own headless Claude Code session, in an empty folder) | Through its tools only: the schema (`read_schema`), a summary of one column of the development clean copy (`profile_column`), documentation passages (`search_docs`) | Its plan, once (`submit_plan`, to `runs/<run>/exam/`, where code checks it) | Nothing: its replies go to the harness only | No built-in tools (shell, files, web): `run.claude_command()` (`--tools ""`, `--strict-mcp-config`, allow-list, `dontAsk`). No rows, checks or held-out sets: `tools.TOOLS` and `Tools.call()`. 25 tool calls at most: `tools.LIMITS`. |
| **Writer** (claude-opus-5-5, high effort, its own session and empty folder) | Column summaries (`profile_column`), documentation passages (`search_docs`), its own development report: how many good rows each rule flags (`read_dev_report`) | Its checks file, in its round's folder only (`write_checks`); its round's frozen marker (`submit_for_review`) | Nothing | No plan, spec, answer key, planted copy or held-out set: none of its tools reach them, and no argument may name them (`Tools.call()`). No code that breaks `check_policy()`, and, since the review's fix (`818b6e86`, after every run), no code the file-access guard refuses: file, network or process access (`feedback.io_guard()`, in `write_checks` and the clean-copy feedback). Version 2: no rule without a comment, and no limit that breaks the headroom or date rule (`limits.py`, in `write_checks`). 40 tool calls at most. |

## The code (no model)

| Part | Reads | Writes | Sends | Authority needed |
|---|---|---|---|---|
| The harness, `datasentry/run.py` | The development copy, the docs index, the planner's plan, the writer's checks, `STOP` | The run folder: `state.json`, `trace.jsonl`, `stop-point.json`, the planted copies, scores, citations, the yellow October result | Model calls, through Claude Code | Ethan starts it in his terminal, with his Claude Code login |
| The tool servers, `datasentry/server.py` and `tools.py` | What each tool allows (above) | `trace.jsonl` (every call, allowed or refused), `usage-*.json` | Nothing | Started by the harness, one per agent |
| The scorer, `datasentry/score.py` | The checks, a clean copy, planted copies, the answer key; never the plan or spec | Nothing (it returns a result) | Nothing | None, except that an after-approval set needs `after_approval=True`, which only `final.py` and `extras.py` pass, after checking an approval |
| The gate, `datasentry/gate.py` | The run's records, data hashes, the contract, the scorer's git commit | `approved/gate-log.jsonl`; for an approval, `approved/<run>/checks.py` and `approval.json`; the view shown, in `runs/<run>/gate/` | Nothing | **Ethan, in his own terminal:** it refuses without a terminal or inside a Claude Code session, and an approval needs the checks' sha typed back |
| Scoring after approval, `datasentry/final.py` | An approval and its records, an after-approval set | `approved/<run>/heldout-<set>.json` (once per set, ever) | Nothing | A valid approval made by the gate, for the same version and table |
| `setup_data.py`, `build_v2.py`, `freeze_heldout.py`, `get_data.py`, `get_green.py` | The downloaded months | `data/`; the freezing scripts write their manifest once and refuse after that | Downloads from the TLC's public file host | Whoever runs them |
| The report, `datasentry/report.py` | Every recorded file | `results/run-report.md` | Nothing | Whoever runs it |

## Ethan

| Action | Authority |
|---|---|
| Write and change the contract, the cleaning rules, the pass line and the budget | Ethan only. No agent can change them, and a run stops with an error if a protected file changes during it (`run.protected()`). |
| Start a live run, stop it at the stop point (`STOP`) | Ethan, in his terminal |
| Approve, refuse or defer at the gate | Ethan only, in his own terminal |
| Score an after-approval set | Ethan, with an approval the gate made |
| Commit his documents; push to GitHub | Ethan. Nothing in the system pushes: its only subprocesses are `claude` and read-only `git` (tests/test_must_never.py). |

## What nothing in the system can do

- send a message, post, publish, or push;
- approve its own work, or count an approval for anything changed since;
- change the scorer, the contract, the data, the pass line, the budget or the plan-check thresholds;
- read a held-out set before approval.

Each line is mapped to tests in tests/test_must_never.py.
