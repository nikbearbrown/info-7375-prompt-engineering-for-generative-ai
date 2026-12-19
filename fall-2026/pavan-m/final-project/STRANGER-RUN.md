# Stranger run

- **Who:** Atharva Chonkar, a classmate in INFO7375, who did **not** help build this project. He ran every
  command himself on his own Mac and shared written notes (written up with Claude's help)
- **Date:** 2026-12-19, at commit `db9d8c96`
- **Machine:** macOS (Darwin 27.2, Apple Silicon), Python 3.12.7, git 2.54, Claude Code CLI 2.1.283 (not logged
  in at first)
- **Starting point:** a fresh clone, following only the README: "Run it from a fresh clone", then "Without Claude
  Code", then the one-incident v2 command

## What they ran, and what they saw
| Step | Result |
|---|---|
| `git clone` (full course repo) | worked, but took 2 min 40 s and 6.2 GB; the README did not warn about this |
| `python3 -m venv .venv` + `pip install -r requirements.txt` | OK |
| `pytest -q` | 114 passed |
| `citeline.run --split dev --model baseline` | OK: cause 2/7, grounding 7/7 |
| `controlled_failure_tamper.py` | PASS |
| `controlled_failure_contract.py` | PASS, all 3 cases |
| `controlled_failure_premortem.py`, then `citeline.review …/trigger` | PASS; the card was shown and their `refuse` recorded |
| `citeline.run --ids dev-02 --runs 1 --version v2`, first try | **failed**: the CLI was not logged in (below) |
| same, after `claude auth login` | passed in 7.4 s: `db_slow`, lines 13, 14, 17, 21, 27; all checks 1/1; 3 turns |

## Where they got stuck
The first v2 run finished in about 3 s with exit code 0 and showed `CONTRACT BROKEN` and "failed calls: 2", with
nothing on screen saying why. The real error, `Failed to authenticate: OAuth session expired`, was only in
`envelopes.jsonl`. The cause was their setup, but the project made it look like the model had answered badly, and
a stranger could not tell the two apart.

## What I changed because of it
| Change | Commit |
|---|---|
| README: check Python 3.10+; warn about the 6 GB clone and give a sparse checkout of this project only; check that Claude Code is logged in before live runs; say the baseline's "model calls" are keyword answers; "under a minute" | `c7588e39` |
| Code: a failed `claude` call now prints its error in the terminal, the run ends with a warning that the failures are not bad answers, and it exits non-zero when every call failed ([citeline/run.py](citeline/run.py)) | `92c8f051` |
| Gap Account: on short logs read in full, the seen check passes whatever is cited (their observation) | `c7588e39` |

Not changed: the report still labels such runs `CONTRACT BROKEN` (the new warning explains it).

## What they did not run, and why
- `--split dev --version v2` (21 calls) and `citeline.review` on a v2 run: time; their one v2 run sent nothing to the gate.
- Rebuilding incidents with Docker: the README says it is not needed.

## How I checked the README after the changes
On 2026-12-19, after the fixes, I followed the new README instructions in a fresh folder (`/tmp/sparse-check`):
the sparse checkout fetched only this project (80 MB on disk instead of 6.2 GB), `pip install -r requirements.txt`
worked, and `pytest -q` gave **114 passed**. I did not re-run the live v2 command there.
