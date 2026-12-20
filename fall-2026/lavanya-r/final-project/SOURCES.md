# Sources

> **DRAFT by Claude, 2026-12-17, updated 2026-12-20.** Lavanya R checks every line, especially "What Lavanya R wrote",
> and adds anything missing.

## What was used

| Thing | Version | Role | License |
|---|---|---|---|
| Python standard library | 3.11.5 | all code and tests; no third-party Python packages | PSF License |
| Docker Desktop | 29.1.2 | runs the sandbox containers and the local index | Docker subscription terms (a tool on the build machine; nothing redistributed) |
| Docker image `python:3.11-slim` | pip 24.0 inside | base of every container | Python under the PSF License, Debian packages under their own licenses; pulled from Docker Hub, not redistributed in this repo |
| Claude Code CLI with model `claude-opus-5-5` | CLI 2.1.312 | lists README steps and judges failed steps at run time (`checker/claude_call.py`) | used under the university's Claude access |
| Course materials | INFO 7375, Fall 2026 | Chapter 15 packet structure; the final-project assignment | course repository |

No third-party code is copied into this project.

## What Lavanya R wrote

All saved unchanged, with dates, in [`notes/`](notes/):

- the five verdict rules, the verdict order, what "confirmed" means, and the premortem prediction (2026-12-14, drafts 1–4)
- the warning and network signal lists, and test cases 1–13 (2026-12-14 and 12-15)
- the decisions: steps include prose, matching is case-insensitive and whole-signal, one container per README run
- the loop budget and stop rules, and the gate rules (what the approver sees, the three choices, expiry)
- the fixture table, expected verdicts, scoring targets, the batch-gate rule, and the plan for the pip signals (2026-12-15)
- the gate decision on the smoke run, typed by Lavanya R in their own terminal (2026-12-15)
- the answer-key decisions: row 17, flag lines, false alarms, rows 3/13, approval scope, redaction (2026-12-19)
- refusing the first dev gate screen, and the rule that prerequisites are not steps (2026-12-19)
- the controlled-failure method, approval of the three signal phrases, and the d04 file-list fix (2026-12-19)
- the cited-path rule, the tuning freeze, and the audit predictions, written before the reviewer ran (2026-12-20)
- every gate approval, typed in Lavanya R's own terminal (2026-12-15, 12-19, 12-20 ×2)
- **[Lavanya R adds]** the packet sections in Lavanya R's own words, FRICTIONAL.md entries, STRANGER-RUN.md, the demo narration

## What Claude contributed (Claude Code, model Claude Opus 5.5, 2026-12-13 onward)

- **All code** in [`checker/`](checker/) and **all test code** in [`tests/`](tests/).
  Tests named "Case N", "Rule N" or "Batch rule" encode Lavanya R's written cases and rules. The
  sandbox safety tests take their requirements from Lavanya R's October brief. The contract, extraction,
  service, baseline and scorer tests are Claude's own. Each file's opening lines say which.
- `checker/claude_call.py`, adapted from Lavanya R's JS5 submission (`js5-gate-register-run/agent/claude_call.py`).
- The two prompts in [`checker/prompts/`](checker/prompts/). The judge prompt quotes Lavanya R's fail and blocked rules.
- The text and code of every fixture, written to Lavanya R's table, and the made-up `greetlib` package.
- Checking Lavanya R's drafts for gaps and conflicts (questions only, no answer text), the fixture review
  sheet, the answer-key template (Lavanya R's rows copied in, Lavanya R's decisions left blank), the README
  skeleton, and first drafts of data-boundary, action-surface map, gates and artifact.

- After 2026-12-17: the seeded replay tool (`checker/replay.py`), the file-list check, the signal
  additions code, the batch runs and scoring, [eval/RESULTS.md](eval/RESULTS.md), first drafts of
  plan and evidence, the FRICTIONAL facts table, the demo shot list, and the templates (headings and
  questions only) for the sections Lavanya R writes.
- The reviewer in the audit note was a separate Claude Code subagent (same model), given read-only access
  to this folder and not shown Lavanya R's predictions (2026-12-20).

## Claude responses shown in this project

Every Claude reply used by the system is saved raw, with its prompt, under `out/<run>/claude/` and
`evidence/claude/`, in files named with the date of the run.
