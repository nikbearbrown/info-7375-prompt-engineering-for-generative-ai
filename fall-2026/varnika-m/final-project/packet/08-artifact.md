# 08 — Artifact: the working system, and how to run it

The artifact is this folder: a Python standard-library agent and its records. There is nothing to install.

## Toolchain

| What | Version | Needed for |
|---|---|---|
| Python 3, standard library only | 3.9 or newer (tested on 3.9.6 and 3.12.14, macOS; the live fetch ran on 3.9.6) | everything |
| git | any | the clone |
| Network (HTTPS GET to the three boards) | — | only a new live fetch |
| A real terminal (TTY) | — | only `final.gate decide` and `final.gate apply` |
| Claude Code CLI (`claude`), logged in | 2.1.283 here | only new judge labels or a new review; never needed to check the record |

## From a fresh clone (offline: nothing here touches the network or Claude)

```bash
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/varnika-m/final-project

python3 -m unittest discover -s tests -t .       # expect: Ran 166 tests ... OK
python3 -m final.controlled_failure              # expect the last line: outcome: {"1_js5_wrote": true, "2_trail_failed": ["T3"], ...}
python3 -m final.evaluate 2026-12-20T200432Z     # expect the pass-line table of eval/RESULTS.md
python3 -m final.claims                          # expect: 16 of 16 claims recomputed and equal to what the packet states
python3 check_run.py jobs/runs/2026-12-20T200432Z.json   # expect: Verdict: the run's claim is SUPPORTED.
python3 -m final.gate show 2026-12-20T200432Z    # the review sheet a person reads before deciding
python3 -m final.gate status 2026-12-20T200432Z  # fingerprint now vs stored; any decision bound to it
python3 -m final.trail                           # expect: no written list (nothing to audit), until someone applies
```

Every command must be run **from this folder** (`final-project/`): the packages `agent`, `js3`, `js4`, `js5`, `final`
are imported from here. The controlled failure and the evaluation rewrite their own output files with identical
content; `git status` shows no change afterwards (checked in [../STRANGER-RUN.md](../STRANGER-RUN.md)).

## Live (only with the owner's yes)

```bash
python3 -m agent.loop --note "why this fetch"            # a live fetch: 4 GET requests, 3 boards + JS2's missing board
python3 -m final.propose RUN                             # the proposal, batch of 10, queue, 24-hour expiry
python3 -m final.gate decide RUN                         # Varnika, at her own terminal
python3 -m agent.loop --note "re-check after decision"   # a second fetch, after the decision
python3 -m final.gate apply RUN --recheck RECHECK_RUN    # Varnika, at her own terminal: writes approved/ once, or nothing
python3 -m final.trail                                   # the independent audit of what was written
```

The plain `decide` and `apply` commands refuse a shell without a terminal, which includes Claude Code's. Code that
imports the gate, or runs it under `script(1)`, gets past that check (review finding 2). `final.gate pause` stops
both; only Varnika, at a terminal, can `resume`.

## What each part is

| Path | What it is |
|---|---|
| `agent/` | JS2's loop, policy, tools, board reader, persona check (copied unchanged, except one guard added to `tools.py` for Python 3.12 after the live fetch: [../FINDINGS.md](../FINDINGS.md) F9; [../COPIED.json](../COPIED.json)) |
| `js3/`, `js4/`, `js5/` | the filter (v1.1), JS4's day loading and shortlist, JS5's gate, flag v3, re-check (unchanged) |
| `final/` | flag v4.1, the final gate, the trail audit, the proposal, the held-out set, the evaluation, the claims check, the controlled failure |
| `tests/` | 166: JS2's 122, JS5's 16, the final project's 18, 2 for F9, 8 for the review findings |
| `jobs/` | today's live fetch and JS5's three (raw bodies, run records, traces), and the agent's memory (`jobs/state/`) |
| `runs/2026-12-20T200432Z/` | today's proposal, queue, numbers, review sheet |
| `eval/` | the plan, the development set, the held-out set and its labels, the deliberate cases, the results |
| `controlled-failure/` | the prediction, the casebook, the SEEDED evidence |
| `data/` | JS5's proposal and decisions, JS4's 2026-12-06 fetch, JS3's audit labels |
