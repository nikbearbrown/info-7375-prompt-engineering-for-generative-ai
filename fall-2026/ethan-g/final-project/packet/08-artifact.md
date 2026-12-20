# Artifact

*Drafted by Claude Code, for Ethan to check. Ethan's check: Checked by Ethan on 2026-12-19; changes: none.*

The artifact is the working system in this folder, `fall-2026/ethan-g/final-project/`. This page says exactly how to
get it, run it, and confirm it is the version the evidence describes.

## Which version

- **Version 2** is the current version: [CONTRACT.md](../CONTRACT.md) version 2, and the code at the final commit named in the Canvas submission.
- **Version 1** is kept at the git tag `final-project-v1` (commit `6cc094e0`). Its runs and decisions stay in `runs/` and `approved/`.
- **Language:** Python 3.11.

## Get it and run it

```bash
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/ethan-g/final-project
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python setup_data.py      # the public data, rebuilt and checked: "15 of 15 match"
./run_tests.sh                      # every test, no model calls
./run_demo.sh                       # the approved version 2 run replayed from its records, no model calls
```

**A live run** needs Claude Code, logged in, with access to claude-sonnet-5-5 and claude-opus-5-5. Run in your own
terminal:

```bash
.venv/bin/python -m datasentry.run --label <label>             # add --table green for the green table
.venv/bin/python -m datasentry.gate runs/<the run folder>      # approve, refuse or defer
```

## What it is made of

| Part | File |
|---|---|
| The run (loop, budget, stop point, records) | `datasentry/run.py` |
| The agents' tools and their permission policy | `datasentry/tools.py`, `datasentry/server.py` |
| The code policy for checks | `loop.py` (`check_policy`), then the file-access guard added after the review (`datasentry/feedback.py`, `io_guard`) |
| Version 2's headroom, date and comment rules | `datasentry/limits.py` |
| The plan check and the planters | `datasentry/exam.py`, `plant_five.py` |
| The scorer | `datasentry/score.py`, `score_checks.py` |
| The development feedback (clean-copy counts only) | `datasentry/feedback.py` |
| The citation check | `datasentry/cite.py` |
| The gate | `datasentry/gate.py` |
| Scoring after approval | `datasentry/final.py` |
| Replays of recorded runs | `datasentry/replay.py` |
| The run report | `datasentry/report.py`, giving `results/run-report.md` |
| The data | `setup_data.py`, `build_v2.py`, `datasentry/cleaning.py`, `freeze_heldout.py`, `get_data.py`, `get_green.py`, `datasentry/controlled.py` |
| The documentation corpus | `build_docs.py`, giving `docs_index/` |

## What a run produces

`runs/<date>_<time>_<label>/` contains:
- `state.json`: the version, models, data hashes, every round, and the stop reason;
- `trace.jsonl`: every tool call, allowed or refused;
- `prompts/` and each session's output (`*-stream.jsonl`);
- `exam/`: the plan, the plan check and the answer keys;
- `stop-point.json`;
- one folder per writer round: the checks, scores, clean-copy feedback and citations;
- for a yellow run that met the pass line, the yellow October result.

The gate adds `gate/view-*.md` and a line in `approved/gate-log.jsonl`. An approval adds `approved/<run>/`.

## How to confirm it is the same artifact

- **The data:** `setup_data.py` checks every data file against the committed hashes.
- **An approval:** `.venv/bin/python -m datasentry.gate --verify approved/2026-12-18_043719_yellow-v2-2/approval.json` says whether anything it is bound to has changed: the checks, plan, data, scorer commit, contract and models.
- **A run:** `./run_demo.sh` replays the approved run and compares its checks' sha256 with the record.
