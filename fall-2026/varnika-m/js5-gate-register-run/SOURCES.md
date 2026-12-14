# SOURCES — who did what in JS5, and what was used

Varnika M · 2026-12-13. Times are Eastern. *Drafted by Claude Code from the commits, the gate log and the session. The
authorship lines were checked by me.*

## Who did each step

| Step | Who did it | How it is shown |
|---|---|---|
| Choices before the build: budget 10, expiry 24 h, one live fetch | **me**, in Claude Code's question dialog, about 19:44 | APPROVAL.md header (the "one fetch" was later amended: v1.2) |
| APPROVAL.md, REGISTER.md, every packet document, CLAIMS.md, FINDINGS.md, README, the controlled-failure record | **drafted by Claude Code** | commits; my edits are noted below |
| All code in `js5/` and `tests/test_gate.py` | **written by Claude Code** | commits from `f1e3664d` on. I did not write a test before reading Claude's code |
| Live fetches 1, 2 and 3 | **run by Claude Code**, each after my "yes" in a dialog in our chat (19:44, about 20:13, about 20:21). My approvals are in the chat, which stays on my machine. In the files they appear only as the `--note` text, which whoever runs the command types (review finding 8) | `jobs/runs/*.json` (`"approvals": []`, because JS2's loop records only state-reset approvals) |
| `propose`, `evalset`, the re-checks, the SEEDED trigger, every `apply`, the one-posting demo | **run by Claude Code**. The three applies at 01:22:01 UTC were run by Claude Code in one command | `state/gate-log.jsonl`, `gate-evidence/`, `controlled-failure/` |
| The controlled-failure prediction | **me, in my own words** (`bc3bc13d`, 20:02:01) | [controlled-failure/PREDICTION.md](controlled-failure/PREDICTION.md) |
| Both decisions (3 approve / 7 escalate; then 2 / 7) | **me, typed at my own terminal** (`gate decide` refuses a shell without a terminal) | decision files with `terminal: true` |
| The reasons in my decisions | **typed by me**. Most of the wording follows example reasons Claude Code suggested in the chat while I asked what to type | the decision files |
| The CONSTRUCTED fool attempts and their expected outcomes | **Claude Code**, from reading the code | [eval/constructed.json](eval/constructed.json) |
| My three review predictions | **me, in my own words** (`d7290699`, 20:33:10) | [review/PREDICTIONS.md](review/PREDICTIONS.md) |
| REGISTER confirmation (section 7) | **me, in my own words** | REGISTER.md |
| The review | **one `claude -p` call**, read-only (`--tools "Read,Grep,Glob"`), on a frozen copy of `d7290699`, 01:33:22–01:41:06 UTC, 76 turns, **$2.64**. The usage record lists `claude-opus-5-5` and `claude-haiku-4-5-20251001`. Run by Claude Code at my request | [review/](review/review-claude-2026-12-13.md) |
| Judging the 10 findings | **me**. I chose findings 1–4 myself. For findings 5–10 I accepted Claude Code's checked suggestion ("genuine") with a "yes" | [review/JUDGMENTS.md](review/JUDGMENTS.md) |
| The fixes after the review | **Claude Code** | `c4ca1304` |
| Gap Account, the decision, the transfer reflection, the sign-off, FRICTIONAL "what I learned" lines | **me** (see each file for exactly which lines) | packet 09, 10; README; FRICTIONAL.md |

## Code reused

- JS2's loop, policy, tools, board reader and persona check, and JS3's filter v1.1 and JS1's rule, all via JS4.
- JS4's `days.py` and `claims.py` (Day 2 loading and the shortlist).
- All copied byte for byte (`986ad3e3`), every hash checked against JS4. None of the copies was changed; JS5's own code is
  in `js5/`.

## Data

- Greenhouse (`anthropic`), Lever (`palantir`), Ashby (`linear`) public job-board APIs, 2026-12-13, through JS2's allow-list.
- JS4's 2026-12-06 fetch and shortlist (`data/js4-day2/`).
- The fictional persona Aarav Patel, originally from the Reallocation Engine's examples.
- **Not used:** Madison, any outreach drafts, my real résumé, any posting page, any other host.

## Course sources

- The JS5 brief (`assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md` in the course repo).
- Chapter 15 (`chapters/15-supervised-capstone.md`): the ten packet documents, the Gap Account, the sign-off template.
- My film appendix's pass lines (`../final-project-film/four-part-film/APPENDIX.md`, section 4).

## Not read

Greenhouse's, Lever's and Ashby's terms of use (as in JS1 and JS2; REGISTER.md section 4).
