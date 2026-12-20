# Evidence (packet document 7/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** exact commands and observed results, separating code inspection, fixture output, model output, and human observation. (Filled from the run records after each run; who ran each command is stated.)

**[ARUNDHATI]**

*Structure, claims, section 4, section 5 and the evidence boundary are from my draft (sent 2026-12-19, shortly before
19:45 EST). Claude Code filled the "who ran / checked by" cells, exact commands, dates and records from the logs and commit
history, replacing my "Me / Claude Code (confirm)" placeholders, and added rows for runs my draft did not list (marked +).*

## 1. Code inspection (reading code, nothing run)

| Claim | Where in the code | Checked by | Date |
|---|---|---|---|
| Only two job-board hosts are allowed | `jsagent4/collect.py`: `ALLOWED_HOSTS` (line 16), checked before fetching (line 46) | Claude Code (code inspection for the action map) | 2026-12-19 |
| Collection stops after three board requests | `collect.Budget` (`jsagent4/collect.py` line 26); `test_fourth_board_request_is_refused` | Claude Code — `evidence/logs/01-plan-claims-vs-code-2026-12-19.md` (with an offline run: requests 1–3 OK, 4th refused) | 2026-12-19 |
| Sponsor checking is read-only and restricted to approved files | `finalagent/policy.py` `require`, called in `finalagent/sponsor_tool.py` before any file is opened; `test_check_sponsor_may_not_read_other_files`, `test_check_sponsor_may_not_write_or_send` | Claude Code (wrote the code and tests) | 2026-12-19 |
| Only I can record an approval from a real terminal | `jsagent5/gate.py` `record_decision` (owner check line 141, fingerprint prefix line 146); `run.py` terminal check (line 128) | Claude Code (code inspection for the action map) | 2026-12-19 |
| The agent cannot use unknown tools or send messages | `test_unknown_tool_is_denied`, `test_no_tool_may_send` (`finalagent/policy.py`: no tool has `send` true) | Claude Code (wrote the code and tests) | 2026-12-19 |

## 2. Fixture and test output (offline, synthetic data)

| Command | Who ran it | Observed result | Evidence record |
|---|---|---|---|
| + `python3 -m unittest discover -s tests -t .` before any final-project code | Claude Code | 27 ran: 25 errors, 2 pass (code did not exist yet) | `evidence/logs/02-final-tests-before-code.txt` (`5fb3aa8b`) |
| `python3 -m unittest discover -s tests -t .` after the build | Claude Code | 91 tests OK (Python 3.15.2 and 3.9.6) | `evidence/logs/03-final-tests-after-code.txt` (`5fb3aa8b`) |
| + same, recovery tests before / after my rule | Claude Code | 3 new tests fail → 95 OK | `evidence/logs/04-…`, `05-recovery-tests-after-code.txt` (`08dee783`) |
| Python 3.9.6 test run (`/usr/bin/python3 -m unittest discover -s tests -t .`) | Claude Code | 95 tests OK | `evidence/logs/05-recovery-tests-after-code.txt` (`08dee783`) |
| + `python3 eval/run_sponsor_eval.py --tag scored` — D1–D5 on the SYNTHETIC fixture | me (Claude Code re-ran it once with the same tag after a display fix; results identical) | D1, D2 **FAIL**; D3–D5 pass — controlled failure caught | `evidence/eval/sponsor-eval-2026-12-19-scored.md` (`31db7cab`) |
| Sponsor matcher evaluation on D1–D5 (`python3 eval/run_sponsor_eval.py --tag recovery`) | me | D1–D5 passed after the Version B recovery change | `evidence/eval/sponsor-eval-2026-12-19-recovery.md` (`99085d7d`) |
| + fresh clone at `0082aae3`: tests on both Pythons, eval, seeded propose | Claude Code | 95 OK ×2; eval identical to recovery | `evidence/logs/06-fresh-clone-test.txt` (`73123c34`) — not the stranger run |
| + signed-approval tests before / after (improvement for reviewer finding #1) | Claude Code | 11 errors → 104 OK on Python 3.15.2 and 3.9.6; the reviewer's hand-written approval line is blocked before any live call | `evidence/logs/07-approval-gate-tests-before-code.txt`, `08-approval-gate-tests-after-code.txt` (`41f008c1`) |
| + stranger run: classmate, fresh clone of the pushed commit `f4a63960`, own Mac | classmate (reported; added by Claude Code) | 104 OK; eval identical to the recovery run; no stuck points | `STRANGER-RUN.md`, `evidence/stranger/eval-output-pasted-via-teams-2026-12-19.md` (`322bf852`) |

## 3. Real-data output (public data, labelled)

| Command or check | Who | Data used | Observed result | Evidence record |
|---|---|---|---|---|
| Sponsor holdout evaluation (`python3 eval/run_sponsor_eval.py --tag scored`) | me | Five manually selected companies checked against the public 80 Days dataset | 1 right automatic match, 1 sent to a person, 3 unknown, 0 wrong automatic matches | `evidence/eval/sponsor-eval-2026-12-19-scored.md`, commit `31db7cab` (first, unscored-D run: `41f37193`) |
| Recovery run (`--tag recovery`) | me | Same five-company holdout | Holdout results remained unchanged | `evidence/eval/sponsor-eval-2026-12-19-recovery.md`, commit `99085d7d` |
| + `python3 run.py propose --date 2026-12-11 --seeded` | Claude Code | SEEDED job-board snapshot from 2026-12-11 (collected in JS5) + 80 Days CSV | proposal 54ff582f: 0 shortlist, 2 deferred (no pay), 2 held (Notion: needs a person) | `out/proposals/54ff582f.md`, `evidence/logs/03-final-tests-after-code.txt` (`5fb3aa8b`) |

## 4. Model output

None. The agent does not call a language model to make its matching or approval decisions. The collection, filtering, sponsor matching, and approval gates use deterministic code.

*+ Added by Claude Code:* the one piece of model output in this project is **about** the system, not produced by it: the fresh reviewer critique (a Claude Code subagent, clean clone at `f36683f6`), saved as `evidence/review/critique-2026-12-19.md` and labelled MODEL OUTPUT. Arundhati reproduced its finding #2 (`evidence/review/reproduction-finding-2.md`, `2f26521c`).

## 5. Human observation

| What I observed | How I checked it | Date | Evidence |
|---|---|---|---|
| The SEC EDGAR records identify the legal entities used in my holdout | Opened the public SEC EDGAR company/filing pages and recorded the CIKs and URLs | 2026-12-19 (date recorded with each URL) | `eval/HOLDOUT.md` |
| Akamai has a separate second CIK in the records I checked | Compared the relevant SEC EDGAR records | 2026-12-19 | `eval/HOLDOUT.md` row H5 (states that two records use the Akamai name; the second CIK, 0001398575, is from my EDGAR check and is not written in the file) |
| The Northeastern data-classification matrix describes itself as educational guidance | Opened and read the university PDF | 2026-12-19 | `data-boundary.md` |

**Evidence boundary:** Test output shows what happened with the tested fixtures. It does not prove that every real employer will be matched correctly. The five-company holdout is small, and `unknown` means no matching record was found in the sponsor dataset, not that the employer does not sponsor visas.


## Revisions
