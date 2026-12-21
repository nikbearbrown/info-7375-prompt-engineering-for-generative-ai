# STRANGER-RUN

Pavithra Prasad · INFO 7375 · Final Project (DryRun)

## Who ran it

Ashwin Sunil Thankachan, a classmate who did not help build DryRun. On 2026-12-20 he ran it on his own MacBook Pro (macOS 26.6.2, Python 3.15.3, Docker 29.10.2) from a fresh clone of commit `089598e4`, following the README. He typed the commands himself and used an AI assistant from setup; his notes say the assistant made the clone and checked the zip. He did not time the run; his notes estimate about 4 minutes from setup to cleanup, from timestamps. (Corrected 2026-12-20: this said "He did not record how long it took", written before his notes came.)

His report, saved as he sent it: [evidence/stranger-run/ashwin-report-2026-12-20.md](evidence/stranger-run/ashwin-report-2026-12-20.md)

His own notes, written after the run and saved as he sent them: [evidence/stranger-run/ashwin-notes-2026-12-20.md](evidence/stranger-run/ashwin-notes-2026-12-20.md). In them he agreed to be named and quoted. (Added 2026-12-20.)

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
| 7 | His tip in his notes: run `docker info` in the same terminal before the Docker step | README step 2 now says to run `docker info` first and what "permission denied" means (added 2026-12-20 after his notes; README only, not part of A37) |

The tests were written first and failed ([evidence/37](evidence/37-stranger-run-tests-before.txt)). After the changes all 203 pass ([evidence/38](evidence/38-tests-after-stranger-run-fixes.txt)). The new tests are in `tests/test_stranger_run_fixes.py`. No case, label, prompt, rule or saved result changed.

## After A37, from a clean unzip

Ashwin ran commit `089598e4`, before A37. On 2026-12-20 Claude Code unzipped the project at commit `70b07fb1` into an empty folder and ran README steps 1, 2, 3 without `review`, 4 and 6 there: 203 tests OK, 158 rows and 0 problems, X02 BLOCKED with 6 deletions predicted and 5 made, 13 of 13 failure cases as labelled, and clean-up done ([evidence/39](evidence/39-clean-extract-final-commit.txt)). This was not a stranger. It shows the README steps still work after A37, not that a new person can follow them. The commits after `70b07fb1` changed only documents and added that evidence file; the code and tests are the same.

## Still open

- Findings 2 and 4 did not happen on my Mac. They are fixed against copied error messages, not tested in his setup.
- Nobody but me has approved a READY attempt. He typed approve only on a BLOCKED one.
- He kept no screenshots of the run. What he saw comes from his report and his notes.
