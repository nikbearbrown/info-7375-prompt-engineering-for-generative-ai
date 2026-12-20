# JS4: The Plan, the Evidence, and the Memory

Rithika Sankar Rajeswari · INFO 7375 · Fall 2026 · built on my JS3 agent (`5dbeea1`).

## Start here
| File | What it holds |
|---|---|
| PLAN.md | Reviewed plan (v2), the review verdicts, the counterexample, the change log |
| reviews/ | The full first review (Claude, separate session, 2026-12-06) |
| PREMORTEM.md | The shared-memory prediction, written before the code |
| EVIDENCE.md | Tool evidence matrix, memory (versions, stale write, two-day diff, fresh-is-not-true), two workers |
| SIGNOFF.md | What I checked and didn't, and the driver's seat |
| evidence/ | Saved outputs of everything I ran, including `git-timeline.txt` |
| out/ | Raw responses, run traces and reports, state versions, the diff |
| SOURCES.md, FRICTIONAL.md | Sources and AI contributions; my log |

## Toolchain
Language: Python. Python 3.13 or newer (tested on 3.14.10), standard library only. On 3.12 one inherited test fails because `pathlib` imports `urllib.parse` at startup. `claude` (Claude Code CLI, logged in) only for the live run. `jq` and `curl` only for the independent checks.

## Setup and tests (offline)
```bash
uv venv ~/Projects/.venvs/js4 --python 3.14
source ~/Projects/.venvs/js4/bin/activate
python3 -m unittest discover -s tests
```

## What ran, in order (2026-12-06)
```bash
python3 -m js4.run --mode seeded --raw out/raw/20261110T183029Z_scaleai_a1.json --no-claude   # SEEDED: state v1
python3 -m js4.run --mode live                                                                # LIVE: network + 11 Claude calls, state v2
python3 -m js4.diff 1 2                                                                        # two-day diff
python3 -m js4.demo_premortem                                                                  # SIMULATED / PLANTED demo (writes out/evidence/)
```
Outputs are committed in `out/` and `evidence/`. Running again adds new state versions. A seeded replay of Nov 10 is now refused (the chronology rule), which is intended.

Known issue: `python3 -m js4.demo_premortem --help` runs the demo instead of printing help. That is how the demo actually ran on 2026-12-06 (outputs in `evidence/premortem-trigger.txt` and `evidence/planted-error.txt`).

License: MIT.
