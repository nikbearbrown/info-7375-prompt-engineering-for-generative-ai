# Artifact (packet document 8/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** the working system, or a precise way to run it. (Filled after the build.)

**[ARUNDHATI]**

*Drafted by Claude Code 2026-12-19 from README.md and the run logs, at my request, for me to check. Section 3 is mine to write.*

## 1. The working system

- Code: `finalagent/` (permission policy, `check_sponsor` tool, wiring, G8 sponsor recheck, G9 signed approvals) plus the
  JS5 agent and the November sponsor matcher copied unchanged (PROVENANCE.md); entry point `run.py`.
- Python 3 standard library only, no installs. Tested on Python 3.15.2 and macOS `/usr/bin/python3` 3.9.6.
- Run every command from `fall-2026/arundhati-k/final-project/`.

## 2. Run it

| Step | Command | Needs | Expected result | Recorded in |
|---|---|---|---|---|
| Tests | `python3 -m unittest discover -s tests -t .` | nothing (offline) | `Ran 104 tests … OK` | `evidence/logs/08-approval-gate-tests-after-code.txt` |
| Sponsor evaluation | `python3 eval/run_sponsor_eval.py --tag mine` | nothing (offline) | holdout precision 1/1, coverage 1/5, 0 wrong; D1–D5 all pass | `evidence/eval/sponsor-eval-2026-12-19-recovery.md` |
| Proposal (SEEDED) | `python3 run.py propose --date 2026-12-11 --seeded` | nothing (offline) | 0 on the shortlist, 2 deferred, 2 held (sponsor: needs a person); review sheet in `out/proposals/<fp8>.md` | `out/proposals/54ff582f.md` |
| Review sheet | `python3 run.py show out/proposals/<fp8>.json` | nothing | the sheet, and "fingerprint recomputed from contents: matches" | — (not recorded) |
| Decide | `python3 run.py decide out/proposals/<fp8>.json --decision approve --as arundhati-k` | **me**, at a real terminal, typing the fingerprint prefix | a signed line in `approvals/approvals.jsonl` | not run yet in this folder |
| Act | `python3 run.py act out/proposals/<fp8>.json` | my signed approval + network | G9, G8, G1–G4, then live checks; URLs printed for me to open; nothing sent | not run yet in this folder |
| Live collection | `python3 run.py collect --date YYYY-MM-DD` | network (3 requests max, 2 allowed hosts) | `data/raw/<date>/` | not run in this folder (snapshots are from JS5) |

Note: the seeded proposal has nothing approvable (0 on the shortlist), so `decide`/`act` on it would approve an empty
shortlist. That is reviewer finding #3 (`evidence/review/critique-2026-12-19.md`).

## 3. What a stranger can and cannot do

*My words, sent in chat 2026-12-19, pasted verbatim by Claude Code.*

A stranger can run the tests, evaluation, and proposal steps without network access or approval. They cannot approve a proposal because approval requires my action at a real terminal. A live fetch or action also requires network access and a valid approval.


## Revisions
