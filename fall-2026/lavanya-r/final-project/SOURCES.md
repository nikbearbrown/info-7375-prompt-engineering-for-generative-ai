# Sources

> Drafted by Claude on 2026-12-17, updated 2026-12-20. Checked by Lavanya R on 2026-12-20.

## What was used

| Thing | Version | Role | License |
|---|---|---|---|
| Python standard library | 3.11.5 | all code and tests; no third-party Python packages | PSF License |
| Docker Desktop | 29.1.2 | runs the sandbox containers and the local index | Docker subscription terms (a tool on the build machine; nothing redistributed) |
| Docker image `python:3.11-slim` | pip 24.0 inside | base of every container | Python under the PSF License, Debian packages under their own licenses; pulled from Docker Hub, not redistributed in this repo |
| Claude Code CLI with model `claude-opus-5-5` | CLI 2.1.312 | lists README steps and judges failed steps at run time (`checker/claude_call.py`) | used under the university's Claude access |
| Brutalist (course video tool) | commit 519fcbb | assembled the demo film; not part of the checker | course-provided; no license file in the copy used; not redistributed |
| Kokoro voice model via `kokoro-onnx` | model v1.0, package 0.6.1 | generated voice reading Lavanya R's demo script | upstream license not checked here; not redistributed |
| ffmpeg, Pillow, Manim | 9.0.1, 12.3.0, 0.20.1 | cut and framed the capture, drew the callouts and animated scenes | LGPL/GPL, HPND and MIT; tools on the build machine, not redistributed |
| Course materials | INFO 7375, Fall 2026 | Chapter 15 packet structure; the final-project assignment | course repository |

No third-party code is copied into this project.

## What Lavanya R wrote

Rules, cases and decisions are saved unchanged, with dates, in [`notes/`](notes/). Gate decisions are in the terminal transcripts in [`evidence/gate/`](evidence/gate/) and the run folders' `approval.json`. Packet sections are in the packet files themselves:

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
- the packet sections in Lavanya R's own words (2026-12-20): the brief; the pre-mortem's residual-risk column; the retention commitments in the data boundary; the audit note's judgments, responses, predictions paragraph, Gap Account and sign-off; the transfer reflection, including the narrow decision and the driver's seat
- the check of the Claude-drafted documents (action-surface map, artifact, evidence, gates, plan, this file) (2026-12-20)
- FRICTIONAL.md's seven entries and the README's two sections (2026-12-20)
- the demo: the narration script and the screen capture of the real demo run (2026-12-20)
- STRANGER-RUN.md (2026-12-20)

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
- On 2026-12-20: checking each of Lavanya R's packet sections against the code and evidence and reporting mismatches; fixing facts in its own drafts (data boundary rows 3, 7, 8; evidence rows); adding evidence links and correcting two links in Lavanya R's sections; replacing pronouns it had wrongly used for Lavanya R in comments and notes.
- The demo film's assembly (2026-12-20): the animated scenes (intro, October story, results, decision, outro), framing the capture segments with step labels and callouts, the SEEDED banner, the Brutalist beat sheet and its fact-check, and rendering. The narration text is Lavanya R's, unchanged except that file paths are spelled out for the voice.
- The reviewer in the audit note was a separate Claude Code subagent (same model), given read-only access
  to this folder and not shown Lavanya R's predictions (2026-12-20).

## Claude responses shown in this project

Every Claude reply used by the system is saved raw, with its prompt, under `out/<run>/claude/` and
`evidence/claude/`, in files named with the date of the run.
