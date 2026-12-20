# Sources

## What I used

| Item | Use | Licence / terms |
|---|---|---|
| *Moffatt v. Air Canada*, BC Civil Resolution Tribunal (Feb 2024). The sources are as cited in [my October SOURCES](../final-project-film/SOURCES.md) | the failure shape the system is built against | public ruling and news reports |
| My October slice, [final-project-film/slice/](../final-project-film/slice/) (2026-10-22 to 10-25) | starting checker and policies, ported unchanged in FP-CP1 | my own work |
| Python 3 standard library | everything | PSF licence |
| Claude Code CLI (`claude -p`, 2.1.323) | live claim extraction only | Anthropic terms; NEU-provided access |
| Docker Desktop 4.48.0, image `python:3.12-slim` | offline container runs | Docker terms; PSF |
| Frictional (nikbearbrown/frictional, ad1df6f, 2026-12-04) | self-audit | as published by the course |

No real customer, company or personal data is used. The airline (Northwind Air), its policies and every ticket record are synthetic.

## Who did what

| Part | Mayank | Claude Code (Claude Opus 5.5) |
|---|---|---|
| Project choice, need, design rules | Every decision, D1–D11 in [notes/decisions-mayank.md](notes/decisions-mayank.md), in his own words with UTC times | Asked open questions. Recorded the answers verbatim |
| Gate contract, loop rules, coverage check | Wrote them (D5, D8) | Turned them into tests first, then code |
| Held-out and failure cases, PREDICTIONS | Wrote them (D9, D10, PREDICTIONS.md) | Transcribed them into `eval/heldout.json`, locked them, ran them once |
| Controlled failure | Predicted it (Oct §6), confirmed it, ran the recovery and reviewed it (D11) | Built the trigger script and ran it |
| Code, tests, scripts, README, VERIFICATION, fact tables | Reviewed | Wrote them |
| Additions beyond his words | Confirmed or rejected each one (D4, D10) | Flagged each one as EXTENSION or MECHANISM in code and tests |

I am responsible for every claim in this project.
