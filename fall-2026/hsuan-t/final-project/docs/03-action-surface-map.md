# 03 · Action-surface map

Packet document 3 of 10 ([index](README.md)). Drafted by Claude on 2026-12-20 from the code.
Every row names the code that enforces it and the test that checks it.

## What the system can read, write and send

| Surface | What exactly | Authority it needs | Enforced in | Tested in |
|---|---|---|---|---|
| **Read** files | `data/`, `personas/`, `state/`, `runs/`, `evidence/raw/`; `prompts/` only when Claude is on | none beyond the run itself | `Policy.check_read` (`agent/common/policy.py`) | **no test** for the read list (Not checked in SIGN-OFF) |
| **Write** files | `runs/<stamp>/`, `state/`, `evidence/raw/<stamp>/` | the run; overwriting an existing record needs a person's `y` | `Policy.check_write`, `_new_run_dir` in `agent/run.py` | `test_writing_outside_the_run_folders_is_refused`, `test_an_existing_run_record_is_not_overwritten_without_a_yes` (`tests/test_reused_modules.py`) |
| **Send**: board requests | HTTPS `GET` to `boards-api.greenhouse.io`, `api.ashbyhq.com`; every redirect re-checked | the host allow-list; ≤ 10 requests, 3 boards a run | `Policy`, `agent/common/net.py`, `agent/budget.py` | `tests/test_reused_modules.py`, `tests/test_contract_policy_loop.py` |
| **Send**: Claude, default line | `claude -p` with `--tools ""`, `--setting-sources ""`, `--strict-mcp-config`, `--no-session-persistence`; sends the system prompt and one posting's text | ≤ 40 calls and 600 s a run; the Claude Code login | `agent/claude/cli.py`, `agent/budget.py` | budget: `tests/test_contract_policy_loop.py`; **the flag list itself has no test** (read in code only) |
| **Send**: Claude, API line (kept, not used in any submitted run, D20) | HTTPS to `api.anthropic.com` | same budget; `ANTHROPIC_API_KEY` from the environment; the host is allowed only with `--claude-via api` | `Policy.for_run`, `agent/claude/api.py` | `tests/test_reused_modules.py` |
| **Write** the morning list | `runs/<stamp>/list.md`, `cards.json`, the pending fingerprint | the run | `agent/morning_list.py`, `agent/run.py` | `tests/test_contract_gate.py` |
| **Write** a gate decision | `runs/<stamp>/approval.json` (a decision per card); approved cards to `approved.md`; `state/seen.json` and `state/waiting.json` | a person typing card numbers at the terminal; with nobody there every card is deferred | `agent/gate.py`, `agent/__main__.py` | `tests/test_contract_gate.py`, `tests/test_loop_and_gate_cli.py`, `tests/test_gate_per_card.py` |

## Actions

`Policy.check_action(name)` allows only five: `fetch_board`, `call_claude`, `write_list`,
`write_state`, `record_gate`. Any other name is refused. Five are refused by name, with or without
an approval: `apply`, `email`, `message`, `login`, `submit_form`
(`tests/test_contract_policy_loop.py::test_forbidden_or_unknown_actions_are_refused`).

## What the gate's approval allows

Approved cards (each approved on its own, by number) are written to `approved.md` and marked as
seen; refused cards are marked refused; deferred cards wait for the next list. Nothing is sent. Isaac applies by
hand on the company's site. No approval widens any row above.

## Known holes (also in [SIGN-OFF.md](SIGN-OFF.md))

- **`claude -p` connects by itself.** The allow-list covers this program's own requests. The
  `claude` program opens its own connection to Anthropic, which the policy cannot see. It runs
  with every tool off, so it can only answer text.
- **Who is at the terminal.** The gate records `cleared_by: Isaac` for any person who answers at
  the terminal; there is no login. On a shared machine someone else could answer.

## Ownership and must-never (R50)

Isaac owns every authority in this map. Only he changes a budget, the allow-list or the action
list, and only with a written decision ([GATE.md](../GATE.md) §3, §7). The must-never list is
[GATE.md](../GATE.md) §8 and [01-brief.md](01-brief.md).

## Pause

Create `state/PAUSE` (any content). The next run returns the `paused` exit (exit code 4) before it
reads a file, fetches a board or calls Claude, and writes no run record. It has its own exit, not
`error`, so a deliberate stop and an outage never look the same in the record (D29).
Delete the file to resume. Code: top of `run_once` in `agent/run.py`. Test: `tests/test_pause.py`.
