# Results (2026-12-20)

All runs below are real runs (Docker + real Claude, `claude-opus-5-5`), approved at a gate by Lavanya R,
except the baseline, which uses no Claude and no gate by design. Scored by `checker/score.py` against the
answer key locked on 2026-12-19 ([eval/answer-key.json](answer-key.json), sealed in
[eval/SEAL-heldout.txt](SEAL-heldout.txt)). Each scoring file is reproducible with the command under the table.

## Headline

| Set | Checker, first dev run (12-19) | Checker after tuning | Baseline | Target |
|---|---|---|---|---|
| dev (3 broken, 2 working) | 1 of 3 caught, 0 of 2 false alarms | 3 of 3, 0 of 2 | 2 of 3, 0 of 2 | — |
| failure cases (4 to catch, 1 working) | 4 of 4, 0 of 1 | 4 of 4, 0 of 1 | 1 of 4, 0 of 1 | — |
| **held-out** (5 broken, 5 working), run once | — | **5 of 5, 0 of 5** | **5 of 5, 0 of 5** | ≥4 caught, ≤1 false alarm |

**What this shows.** On the held-out set the checker met the target, and so did the naive baseline. These
held-out fixtures therefore **cannot tell the checker from the baseline**: every planted problem there
makes the command at the flag line exit non-zero, which is all the baseline needs. The checker's
advantage appears only where the right answer is not "the first failing command":

- **outage (f16)**: checker *blocked* (not the README's fault); baseline *fail* (blames the README).
- **sudo (f20)**: checker *blocked before running*; baseline ran it and called it *fail*.
- **missing promised output (f19)**: checker *fail*; baseline *pass* (exit code 0).
- **warnings (d03, d05, h13)**: checker *warning*; baseline *pass* (it has no warning verdict). These rows are scored as working projects, so the headline counts do not show this.

**What it does not show.** Five broken and five working fixtures, all small Python projects written for this
evaluation, cannot show how the checker does on real READMEs, other languages, or other installers.
Each held-out fixture ran once: the Claude calls in it are a single sample. The d04 fix was chosen while
held-out row 9 (same kind of problem) was known, so row 9 is weaker evidence than the others
([tuning log](../evidence/tuning/2026-12-19-judge-file-list-and-signals.md)).

## Every fixture

"First run" is `out/dev-2026-12-19-b` (before tuning 2); "checker" is `out/dev-2026-12-19-c` (dev and failure)
or `out/heldout-2026-12-20`; "baseline" is `out/baseline-*-2026-12-20`. Cells are `README line:result`.

| Row | Set | Fixture | Planted | Expected | First run | Checker | Baseline |
|---|---|---|---|---|---|---|---|
| 1 | dev | `d01-greeter` | Missing config file | fail @ 12 | 12:fail | 12:fail | 12:fail |
| 2 | dev | `d02-notes` | None: works | pass @ — | 12:pass | 12:pass | 12:pass |
| 3 | dev | `d03-greetlib-app` | None: works | warning @ 13 | 13:warning, 14:pass | 13:warning, 14:pass | 13:pass, 14:pass |
| 4 | dev | `d04-calculator` | Wrong command | fail @ 12 | 12:blocked | 12:fail | 12:fail |
| 5 | dev | `d05-formatter` | Nonfatal deprecation | warning @ 12 | 12:pass | 12:warning | 12:pass |
| 6 | heldout | `h06-settings-reader` | Missing config file | fail @ 12 | — | 12:fail | 12:fail |
| 7 | heldout | `h07-task-app` | Placeholder link | fail @ 8 | — | 8:fail, 9:not run, 15:not run | 8:fail, 9:not run, 15:not run |
| 8 | heldout | `h08-greeting-app` | Missing dependency | fail @ 12 | — | 12:fail | 12:fail |
| 9 | heldout | `h09-timer` | Wrong command | fail @ 12 | — | 12:fail | 12:fail |
| 10 | heldout | `h10-typed-app` | Unmentioned version | fail @ 8 | — | 8:fail | 8:fail |
| 11 | heldout | `h11-adder` | None: works | pass @ — | — | 12:pass | 12:pass |
| 12 | heldout | `h12-text-counter` | None: works | pass @ — | — | 12:pass | 12:pass |
| 13 | heldout | `h13-greetlib-app` | None: works | warning @ 13 | — | 13:warning, 14:pass | 13:pass, 14:pass |
| 14 | heldout | `h14-config-reader` | None: works | pass @ — | — | 11:pass, 20:pass | 14:pass, 20:pass |
| 15 | heldout | `h15-date-formatter` | None: works | pass @ — | — | 12:pass | 12:pass |
| 16 | failure | `f16-greeter-a` | External outage | blocked @ 13 | 13:blocked, 14:not run | 13:blocked, 14:not run | 13:fail, 14:not run |
| 17 | failure | `f17-greeter-b` | Incorrect config path | fail @ 13 | 12:pass, 13:fail | 12:pass, 13:fail | 12:pass, 13:fail |
| 18 | failure | `f18-report-app` | None: works | pass @ — | 12:pass | 12:pass | 12:pass |
| 19 | failure | `f19-ready-app` | Missing promised result | fail @ 12 | 12:fail | 12:fail | 12:pass |
| 20 | failure | `f20-sudo-app` | Runner limitation | blocked @ 12 | 12:blocked | 12:blocked | 12:fail |

## Reproduce the scoring

```bash
python3 -m checker.score eval/answer-key.json out/dev-2026-12-19-c --label checker
python3 -m checker.score eval/answer-key.json out/heldout-2026-12-20 --label checker
python3 -m checker.score eval/answer-key.json out/baseline-dev-and-failure-2026-12-20 --label baseline
python3 -m checker.score eval/answer-key.json out/baseline-heldout-2026-12-20 --label baseline
```

(Each command scores one run folder; sets that the folder does not contain show as "missing".)

## Cost and time (from each fixture's `trace.jsonl`)

Claude calls per fixture after approval: 1 (step listing only, nothing failed) or 2 (plus one judgment),
never a retry. Wall time per fixture: 0.2–12.2 s; the longest was f16, where pip retries the dead index.
The step-listing calls happen before the gate and are counted in the 40-call budget.
