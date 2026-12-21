# SOURCES — who did what, and what was used

Varnika M · Final project · 2026-12-20. *Drafted by Claude Code from the commits and the session. Varnika has not
checked these lines yet; where a line says "Varnika", it is her own act, recorded as she gave it.*

## What Varnika did

| Step | When | How it is shown |
|---|---|---|
| Chose the job-search agent as the final project (replacing the October Terraform pitch) | 2026-11-23 | [../final-project-film/four-part-film/README.md](../final-project-film/four-part-film/README.md) |
| Every decision of JS1–JS5 that this agent carries: the boards, the fictional persona, the rule R1–R5 (her `CONTRACT.md` in JS1), her labeling rule and 53 of the 62 JS3 audit labels, the pass lines, budget 10 and expiry 24 h, her two gate decisions of 2026-12-13 | 2026-10-31 to 2026-12-13 | each assignment's own SOURCES.md; copied records in `data/` |
| Today's four scope choices: local commits only; close JS5's gaps; a live run today; no stranger, so a clean-clone test | about 14:50, in Claude Code's question dialog | [CONTRACT.md](CONTRACT.md), "Who chose what" |
| Asked "what to select?", then said **"please do everything on your own"** | about 14:54 | the same |
| Judged the review's 10 findings after reading each one and Claude Code's checks: all genuine, one part of finding 5 not supported | about 16:35, in chat | [review/JUDGMENTS.md](review/JUDGMENTS.md), her column and her words |
| Wrote her Gap Account lines, her "Checked by" line, **withheld** the sign-off with her reason, decided **NARROW**, wrote her two transfer answers and why her part stays hers, and FRICTIONAL Part 2 | about 16:50, in chat; Claude Code entered them word for word | [packet/09-audit-note.md](packet/09-audit-note.md), [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md), [FRICTIONAL.md](FRICTIONAL.md) |
| Chose Brutalist for the demo (her TA's and classmates' advice) and the computer voice; approved the demo script, with three accuracy changes | before 17:07, in chat | [DEMO.md](DEMO.md); `../final-project-demo/` on GitHub |
| Watched the demo film ("looks good") and uploaded it to YouTube: https://youtu.be/K_7tksBwnZk | 18:06 and about 18:15 | [DEMO.md](DEMO.md) |
| **To do, hers only:** OK or refuse the demo's two later wording changes; checking this file; pushing; the Canvas upload. Optional: the gate decision and apply; her own clean-clone run | — | [README.md](README.md), "What did not run" |

## What Claude Code did (Claude Opus 5.5 in Claude Code 2.1.283, on Varnika's machine)

| Step | Notes |
|---|---|
| Copied JS5 and JS2's tests unchanged and wrote `COPIED.json` | 99 hashes checked |
| Chose the three follow-up settings Varnika delegated (controlled failure (a); held-out 16, strict; A1 = log + terminal) | its own recommendations; recorded as its choices, not hers |
| Wrote CONTRACT.md, eval/PLAN.md and both amendments, eval/deliberate.json, the controlled-failure prediction | before `final/` existed (`0a8bdcdd`); Amendment 1 contained an unchecked, wrong cause ([FINDINGS F3](FINDINGS.md)) |
| Wrote **all code in `final/`** and **all tests in `tests/test_final.py`** | tests committed failing before the code (`cb5c26d6` → `271c2f7a`) |
| Ran the controlled failure, the live fetch, the proposal, the held-out draw, the 17 judge calls, the evaluation, the claims check, the refused `decide`/`apply` from its own shell | every command and output in [packet/07-evidence.md](packet/07-evidence.md) |
| Ran the clean-clone tests in place of a stranger (Python 3.9.6, 3.12.14, and the folder alone); found the Python 3.12 bug and fixed it, test first | [STRANGER-RUN.md](STRANGER-RUN.md); [FINDINGS F9](FINDINGS.md), `b0d43d04` then the fix |
| Ran the read-only review, judged its 10 findings (all genuine), fixed 4 in code with tests first and corrected the claims of the rest | [review/JUDGMENTS.md](review/JUDGMENTS.md); `2cd2610d`, `ba59064d`; [FINDINGS F10](FINDINGS.md). Varnika judged the findings herself after reading them (see below) |
| Read the boards' API docs and terms (through a web-fetch subagent) | [packet/02-data-boundary.md](packet/02-data-boundary.md); Varnika has not read them |
| Wrote every document in this folder, the review predictions, the judgments of the review's findings, the Gap Account draft, the option comparison and its recommendation | labeled in each file |
| Built the demo film (17:00–18:00): drafted its script, captured real outputs, drew the scenes, made the Kokoro audio, ran Brutalist's gates, and made two wording changes after her approval | `../final-project-demo/` on GitHub (README, SOURCES, FACTCHECK, gate-reports); [DEMO.md](DEMO.md) |
| Made local commits only | it never pushed; Varnika pushes |

**The live fetch ran without Varnika's per-fetch yes** that APPROVAL.md v1.2 asks for; it ran on her general instruction.
**The 17 judge calls and the review call** also ran on that instruction; the CLI reported their cost in each record.

## Claude output shown in this folder

| What | Date | Model reported | Where |
|---|---|---|---|
| 17 held-out and supplementary labels (`claude -p`, no tools, empty folder) | 2026-12-20, 15:05–15:08 | `claude-opus-5-5`, `claude-haiku-4-5-20251001` | `eval/heldout/labels*/` (raw replies kept) |
| The read-only review of `3345fb40` (`claude -p --safe-mode`, Read/Grep/Glob only), 10 findings, saved unedited | 2026-12-20, 15:35–15:44 | `claude-opus-5-5`, `claude-haiku-4-5-20251001`; USD 3.25 as the CLI reported | [review/](review/HOW.md) |

## Code reused

- JS2's loop, policy, tools, board reader, persona check and `check_run.py`; JS3's filter v1.1 and Claude-judge helper;
  JS4's day loading and shortlist; JS5's gate, flag v3, re-check, proposal and links check. All copied unchanged
  ([COPIED.json](COPIED.json)), except one guard added to `agent/tools.py` for Python 3.12 ([FINDINGS.md](FINDINGS.md)
  F9). `final/gate.py` starts as a copy of `js5/gate.py`; every change is in
  [final/gate-changes.diff](final/gate-changes.diff).
- Python's standard library only. No third-party package, so no third-party licence applies to the code.

## Data

- Greenhouse (`anthropic`), Lever (`palantir`), Ashby (`linear`) public job-board APIs: today's fetch (2026-12-20T20:04:32Z)
  and JS5's three of 2026-12-13, through JS2's allow-list. Postings remain the employers' text.
- JS4's 2026-12-06 fetch and shortlist; JS3's 2026-11-10 audit labels (Varnika's).
- The fictional persona Aarav Patel, originally from the Reallocation Engine's examples.
- **Not used:** Varnika's real résumé or contacts, any posting page, any other host, any real person's data.

## Course sources

- The final-project brief (`assignments/assignment-final-project.md` in the course repository) and
  [the course AI policy video](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz).
- Chapter 15 (`chapters/15-supervised-capstone.md`): the ten documents, the casebook, the Gap Account, the sign-off template.
- Varnika's film appendix pass lines (`../final-project-film/four-part-film/APPENDIX.md`, section 4).

## Terms of use

Read on 2026-12-20 by Claude Code, not by Varnika: [packet/02-data-boundary.md](packet/02-data-boundary.md), "Terms of use".
Greenhouse's terms page returned 404. Whether storing whole responses in a public repository is permitted is **unknown**.
