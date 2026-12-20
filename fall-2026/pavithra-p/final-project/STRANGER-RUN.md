# STRANGER-RUN

Pavithra Prasad · INFO 7375 · Final Project (DryRun)

## Who ran it

Ashwin Sunil Thankachan, a classmate who did not help build DryRun. On 2026-12-20 he ran it on his own MacBook Pro (macOS 26.6.2, Python 3.15.3, Docker 29.10.2) from a fresh clone of commit `089598e4`, following the README. He typed the commands himself and used an AI assistant from setup. He did not record how long it took.

His report, saved as he sent it: [evidence/stranger-run/ashwin-report-2026-12-20.md](evidence/stranger-run/ashwin-report-2026-12-20.md)

## What he did

| README step | What he ran | What he saw |
|---|---|---|
| 1 | the tests and the export check | 184 tests OK, with many SQLite warnings; 158 rows re-derived, 0 problems |
| 2 | `run --case X02 --model planted` | BLOCKED (PREDICTION_MISMATCH): 6 deletions predicted, 5 made |
| 3 | `list`, `show 1`, `review 1`, typed approve | "only a READY attempt can be approved" |
| 4 | `eval --split failure` | 13 of 13 statuses matched the labels |
| 5 | the live run | skipped (optional) |
| 6 | `clean --yes` | removed work/ and state/ |

## Where he got stuck, and what I changed

| # | Where he got stuck | What I changed (PLAN.md A37) |
|---|---|---|
| 1 | Warnings in the test output made passing tests look broken | the database is now closed after every use; 0 warnings, down from 306 |
| 2 | DryRun said "Docker is not running" when Docker was running but refused the connection | it now names which Docker problem it is |
| 3 | `show 1` ended in a KeyError traceback | it now prints "no attempt 1. Run python3 -m dryrun list to see the attempts and their numbers." |
| 4 | Two review tests failed where the terminal could not be opened | those tests now skip and say why |
| 5 | "wrong" in the eval lines looked like DryRun had failed | eval now prints the 13 of 13 count and what "wrong" means |
| 6 | The README did not say to check `list` first | README step 3 now says what to do if `list` prints nothing |

The tests were written first and failed ([evidence/37](evidence/37-stranger-run-tests-before.txt)). After the changes all 203 pass ([evidence/38](evidence/38-tests-after-stranger-run-fixes.txt)). The new tests are in `tests/test_stranger_run_fixes.py`. No case, label, prompt, rule or saved result changed.

## Still open

- Findings 2 and 4 did not happen on my Mac. They are fixed against copied error messages, not tested in his setup.
- Nobody but me has approved a READY attempt. He typed approve only on a BLOCKED one.
