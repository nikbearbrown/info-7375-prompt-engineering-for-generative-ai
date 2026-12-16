# DECISIONS — Cite-the-Line (final project)

Design decisions made by Pavan Majji on 2026-12-14, **before any code or packet document was drafted**.
Provenance: Claude proposed 2–4 options per question; I chose one for each. The choices are mine; the option wording is Claude's.

| # | Question | My choice |
|---|---|---|
| 1 | Who it is for | A backend engineer on call during an incident, deciding where to look first. It proposes a likely cause with the exact log lines, or says "not enough evidence." |
| 2 | What it must never do | Never touch a real system: no restarts, rollbacks, config changes, or network calls. It writes only to its own `results/` folder. |
| 3 | Budget | Two caps, whichever comes first: at most 40 Claude calls per run, and at most 15 minutes per run. |
| 4 | Stop conditions | 3 runs per incident; at most 1 retry when an answer breaks the format; the run stops when every incident is done or the budget runs out. |
| 5 | What it may read | Claude gets the incident's log text in the prompt, with all of Claude Code's own tools turned off. Python code reads the file; Claude cannot open files, run commands, or browse. |
| 6 | Human gate | "Not enough evidence" answers, checker rejections, and incidents whose 3 runs disagree go to a review queue. The reviewer sees the evidence card (claimed cause, cited lines highlighted in the log, checker verdict) and chooses approve, refuse, or defer. The record stores a SHA-256 of the exact card they saw. |
| 7 | Incidents and held-out split | 12 incidents: 7 development, 5 held-out (set aside before any tuning), plus an ablated twin of each held-out incident with the decisive line removed, whose correct answer is "not enough evidence." |
| 8 | Acceptance check | Adopt the professor's check exactly: pass only if the cited lines include the cause, not just the symptom; the ablated twin must get "not enough evidence." |
| 9 | Premortem (my prediction, written before building) | It will name the symptom as the cause — for example, blaming the API when the database was slow — because the loudest error dominates the log. |

## Addendum — 2026-12-15, after the dev run, before the held-out run

| # | Question | My choice |
|---|---|---|
| 10 | dev-07 failed 3/3 (Claude said `db_slow`, key says `resource_exhaustion`). Genuine failure or false positive? | **Genuine; keep the key unchanged.** I set the key before any output; changing it after seeing the answer would be moving the goalposts. The ambiguity, and the service's timer counting pool-wait time as query time (which produced misleading "slow query" lines), go in the audit note. |
| 11 | Change the prompt before the held-out run? | **No. Keep prompt v1.** ho-04 comes from the same scenario family as dev-07, so tuning on dev-07 would inflate the held-out score. |
