# 07 · Evidence

Every result below came from a command I can rerun. Each one is labelled by **kind**:
- **code inspection**: reading the code;
- **fixture output**: synthetic or seeded input;
- **live output**: real public boards;
- **model output**: Claude;
- **human observation**: me.

## Results

| # | Command | Observed | Kind | Saved |
|---|---|---|---|---|
| E1 | `python -m unittest discover -s tests` | 192 tests OK (29 written before the code, 8 after the review, 155 from JS2–JS5) | fixture output | `runs/terminal/tests-final.txt` |
| E2 | `python -m agent.final run --run demo-fixture --fixture fixtures/demo` | exit finished; the `smtp` board refused; 9 proposed; `check`: REFUSED (P4, synthetic and partial) | fixture output (SYNTHETIC) | `runs/demo-fixture/` |
| E3 | `python -m agent.final run --run final-live-20261219` (2026-12-20 00:37 UTC) | 4 boards, 1,372 postings, 1,253 skipped, 1 escalated, 10 proposed, 108 queued, 8 lookups, 4 requests, 22.6 s, exit attention-full | live output | `runs/terminal/final-live-run.txt`, `runs/final-live-20261219/` |
| E4 | R-DEGREE on the live run | fired on 10 postings; I read all 10 sentences: 9 ask for current bachelor's students; 1 (Palantir Meritocracy Fellowship) is right for the wrong reason | live output + human observation | `runs/final-live-20261219/proposal.json` → `skipped` |
| E5 | R-DEADLINE on the live run | fired on 0 postings | live output | same |
| E6 | my review and decision | refuse, item 9 rejected ("U.S. Person Required"); items 1–6 read and judged in JS5 (12-13), not read again on 12-20; 7, 8, 10 read in `FULL-TEXT.md` | human observation | `runs/approvals/final-live-20261219-…json` |
| E7 | `python -m agent.final check --run final-live-20261219` | REFUSED (my refusal), exit 1. The first capture of this file showed `exit=0`: my capture script piped through `head` and recorded head's exit code (review finding 13). Kept as `…-FIRST-CAPTURE-wrong-exit.txt`; recaptured | live output | `runs/terminal/gate-checks-after-decisions.txt` |
| E8 | second live run `final-live-20261219b` | item 9 skipped: "rejected by yudan on 2026-12-20" | live output | `runs/terminal/final-live-run-2.txt` |
| E9 | the controlled failure: trigger, check, recovery | as predicted; see `06-premortem.md`. Run with the code before the review fixes; the same steps are now a unit test that fails if the failure does not happen | fixture output (seeded, one real text) | `runs/terminal/controlled-failure-final.txt` |
| E10 | `python -m agent.evalfinal` | held-out: no change from v4 to v5, as predicted; fixtures: 8 of 11 pass, 3 failures predicted | fixture output on my labels | `runs/eval-final/RESULT.md` |
| E11 | passphrase gate | refusals for no passphrase, wrong passphrase, non-interactive, `claude`: tests only | fixture output | `tests/test_final.py` class `Gate` |
| E12 | the review of this packet | 21 findings; 7 reproduced by `runs/audit-final/verify_findings.py`, all 7 gone after the fixes | model output + fixture output | `review/`, `runs/audit-final/` |
| E13 | memory before the first final live run | 3 rejections already in memory: my JS5 verdicts on #1, #4, #9, copied by `runs/import_js5_rejections.py` from my JS5 decision record, **not** through `decide` (review finding 5) | code inspection | `runs/import_js5_rejections.py` |

**What I did not observe**
- The loop's 180-second limit has never been hit live: the run took 22.6 s. It is tested only by code inspection.
- Claude being refused by `decide` from its own shell was **not run**. The desktop app's safety check blocked Claude from attempting the command at all, so that path rests on tests E11.

## Links

- [the live run output](../runs/terminal/final-live-run.txt) — "exit attention-full"
- [the evaluation result](../runs/eval-final/RESULT.md) — "Rows whose outcome changed from v4 to v5: **0**"
- [the test output](../runs/terminal/tests-final.txt) — "OK"
- [the evaluation write-up](../EVAL-FINAL.md#what-this-sample-can-and-cannot-show) — "16 rows"
