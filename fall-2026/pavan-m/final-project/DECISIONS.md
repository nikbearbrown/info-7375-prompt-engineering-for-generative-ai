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
## Addendum — 2026-12-17, v2 (MCP tools), before any v2 code and before held-out set 2 exists

MCP feasibility probe passed first (`02fab82e`, evidence/07). Same provenance as above: Claude proposed the options; the choices are mine. Where I gave no separate reason, I accepted Claude's proposed option.

| # | Question | My choice |
|---|---|---|
| 12 | Which tools Claude gets in v2 | Three read-only MCP tools, current incident only: `incident_info()`, `read_lines(start, end)` (max 40 lines per call), `grep_log(pattern)` (max 20 matches, with line numbers). |
| 13 | Does the log still go in the prompt? | **No.** "Removing the log from the prompt forces Claude to actively query and inspect evidence through the MCP server instead of pattern-matching over a static dump, giving abstentions and citations real operational meaning." |
| 14 | Tool-call cap per diagnosis | 10, enforced in the MCP server; past it, the tool refuses. |
| 15 | New check | **Add a "seen" check:** every cited line must be one the server actually returned to Claude. "Recording returned line numbers at the server boundary lets the checker catch fabricated or uninspected citations that would otherwise slip past format and existence checks." |
| 16 | Fresh held-out set | 5 new incidents (ho-06 to ho-10) plus their 5 ablated twins, generated before any v2 code, not opened before the run. Frozen v1, v2, and the baseline are all evaluated on it. |
| 17 | v2 budget | 40 calls and 30 minutes per run. |
| 18 | The pool-timer flaw (decision 10) | Left in the service unchanged, so held-out set 2 comes from the same service as everything else. |
| 19 | Test `test_split_is_fixed_seven_dev_five_heldout` failed after held-out set 2 was added | Changed one assertion from 5 to 10 held-out (5 original + 5 from decision 16). Its purpose, that the split is fixed in code, stays; the original 12 scenarios are unchanged. First test edited after implementation. |
