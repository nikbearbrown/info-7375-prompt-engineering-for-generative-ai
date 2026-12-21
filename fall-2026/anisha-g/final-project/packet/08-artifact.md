# 08 · Artifact: the working system and how to run it
*Written by Claude Code (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

- **Language and toolchain:** Python 3 standard library only (run with 3.14.7 on macOS); `git`; `shasum`. Nothing to install. The `claude` CLI is used only for the review.
- **Exact commands:** in the [README](../README.md), which says: "Exact commands".

## Where each agentic part lives
| Part | Where, and what the file says |
|---|---|
| **Loop** (observe → decide → act → record → stop), steps S1–S11 | [js4/run.py](../js4/run.py), which says: "One run of the agent, in PLAN v1.3 order" |
| **Exits** the loop was designed with | [js4/run.py](../js4/run.py), which says: "no board ok: STOP, memory not written" and "edge violated: STOP before S5, memory not written" and "second StaleWrite: pending delta saved, STOP" |
| **Budget** (requests, live checks, Claude calls and dollars per run) | [budgets.json](../budgets.json), which says: "board_list_requests_per_run" |
| **Tools** (board list, one-posting GET, filter, memory, Claude), with the **permission policy in code** | [js4/policy.py](../js4/policy.py), which says: "Permission policy, enforced in code" |
| **Memory / state** (versioned; a stale write is refused) | [js4/memory.py](../js4/memory.py), which says: "StaleWrite" |
| **Stop condition not decided by a model**: the loop ends after its fixed steps or at an exit above; liveness and counts come from code (S11 recount from saved files) | [js4/run.py](../js4/run.py), which says: "the digest is computed by code from the trace" |
| **Human gate** bound to what I saw (fingerprint), with expiry, live-check age, must-skip list, attention budget | [js5/gate.py](../js5/gate.py), which says: "def fingerprint(proposal)" |
| **Independent check** of the report | [js5/claimcheck.py](../js5/claimcheck.py), which says: "it imports nothing from it" |

## What does not run from a fresh clone, and why
- The raw board responses (`data/*/raw/`, about 20 MB) are not committed (`.gitignore`). Everything after collection runs on the committed corpus files, which hold the postings; a new live run needs network access and changes memory.
- `js5.approve` makes live GETs and checks the macOS login: on another person's machine it **refuses** ("APPROVAL REFUSED"), which is the intended behaviour.
