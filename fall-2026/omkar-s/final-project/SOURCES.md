# SOURCES

## Course material used
- INFO 7375 course repo (nikbearbrown/info-7375-prompt-engineering-for-generative-ai):
  `prerequisites/ai-policy.md`, `frictional.md`, `github-submission.md`, `relative-quartile.md`;
  Chapter 15 "Supervised capstone" (`chapters/15-supervised-capstone.md`,
  `lessons/15-supervised-capstone/`) — the ten-document packet and the three devices.

## What I wrote
(List compiled by Claude from the session record. Where my text appears, Claude pasted it in as I
wrote it.)
- The gate answers in `gate/gate-short-version.md` (first version and Revision 1 in my own words;
  the choices in Revisions 2 and 3).
- The three audit predictions (ChatGPT helped reword them; see below).
- The held-out set 1 content check ("held-out OK").
- My F1 recovery review and my decision on d04 (`packet/evidence.md`, E11).
- My audit decisions on F1, F2, F3 and G1, and my judgment on every finding F2–F17
  (`packet/audit-note.md`).
- The Gap Account, Memo B, the decision (narrow) and the sign-off (`packet/audit-note.md`).
- Every approve / refuse / skip decision in my gate session (`evidence/22`).
- `packet/transfer-reflection.md`.
- The lines starting with `Me:` in `FRICTIONAL.md`.
- My two tests in `tests/omkar.test.ts` (no AI tool wrote them; Claude ran each draft and explained
  the type errors and the real function signatures, and checked that each test fails when the code
  it guards is broken, `evidence/30`). A third test (outside cc refused), added on 2026-12-20; Claude
  ran it (`evidence/47`) but did not mutation-check it.

## What Claude contributed
- 2026-12-18 — Claude Code (model: Claude Opus 5.5): summarized the assignment and course
  pages into a requirements list; proposed project options, an ordering of the work, and
  the repo layout; drafted the factual parts of FRICTIONAL.md and these stubs.
- 2026-12-18 — Claude Code (Opus 5.5): set up `package.json`, `tsconfig.json`, `.prettierrc.json`
  and installed the dependencies above; wrote the **questions** in `gate/gate-short-version.md`
  (the answers are mine).
- 2026-12-18 — Gate: Claude listed options for the open design questions; I chose among them. Claude
  pointed out that the approval hash check could not catch the injection; I fixed my prediction.
- 2026-12-18 — Claude arranged my gate answers into the six packet documents (`packet/`).
- 2026-12-18 — Claude wrote the dev and failure fixtures (`fixtures/dev`, `fixtures/failures`) and the
  fixture format; a separate Claude subagent wrote the held-out set (`fixtures/heldout`), which the
  implementing session did not read.
- 2026-12-18 — Claude drafted `src/contract.ts` (types and signatures only) and the vitest tests in
  `tests/` from my test list. I had not reviewed the assertions line by line before
  implementation started (I delegated the open choices to Claude; see gate Revision 2).

- 2026-12-18 — Claude wrote the implementation in `src/` (policy, gate, state, tools, model, reconcile,
  loop, cli) and `eval/run-eval.ts`, ran the tests, the dev evaluation, and the F1 trigger, and saved
  the outputs in `evidence/`. The tests were not changed to make them pass (Prettier reformatted
  layout only).

- 2026-12-18 — After my test review, Claude listed weaknesses and options; I chose three fixes (gate
  Revision 3). Claude wrote the opt-in live mode (`src/live-model.ts`, its tests, the `--live` flags),
  the held-out-2 template and its content-free validator, and ran the live model. The live-mode tests
  were written after `live-model.ts`, not before.
- 2026-12-18 — Live runs: Claude Sonnet 5.5 (`claude-sonnet-5-5`) and Claude Haiku 4.5
  (`claude-haiku-4-5-20251001`) made the agent's decisions in `evidence/08`–`10`, called through my
  Claude Code CLI. Their raw responses are saved there, dated.

- 2026-12-18 — Audit: a separate read-only Claude subagent wrote the reviewer report
  (`evidence/14`). Claude wrote the tests and code changes for every finding (F1–F17), test first;
  I decided F1–F3, and Claude chose the actions for F4–F17 on my "continue working" instruction
  (recorded as its choices; my judgments were added afterwards).
- 2026-12-20 — Gate session: Claude typed the setup commands into my terminal tab and ran the sends
  and the reconcile; every decision at the prompt was mine. Claude then fixed the silent skip I hit
  (G1), test first, on my "Yes, fix it".
- 2026-12-20 — On my request, Claude ran an end-to-end check from a fresh copy and a separate
  read-only Claude agent hunted for bugs; Claude wrote the tests and fixes (`tests/e2e-*.test.ts`,
  `src/lock.ts`, changes in `src/`), test first; a second and a third separate review agent
  checked those fixes and Claude reworked the ones they found wrong. One of those tests reached live mode by mistake and
  made 20 real calls to `claude-sonnet-5-5` on synthetic fixtures (disclosed in
  `packet/audit-note.md`).
- 2026-12-20 — A separate read-only Claude agent checked every link's claim against its target;
  Claude corrected the mismatches in its own text (the ones in my text are left for me), reran the
  end-to-end check on the final code (`evidence/28`), and compiled the README "Driver's seat" section
  and the labelled pointer at the end of `packet/transfer-reflection.md`.
- 2026-12-20 — On my "do end to end testing", Claude probed cases no earlier pass had tried and fixed
  four small bugs (U1–U4) test first (`tests/e2e-final-findings.test.ts`, changes in `src/cli.ts`,
  `src/reconcile.ts`, `src/contract.ts`, `eval/run-eval.ts`; `evidence/29a`–`29c`).
- 2026-12-20 — Claude ran my two tests, explained the errors between my drafts, ran the mutation
  check in `evidence/30`, and added `vitest.config.ts` (a 30 s test time limit for the whole suite).
- 2026-12-20 — On my request for one deep end-to-end test, Claude ran six full passes on fresh
  clones; separate read-only Claude reviewer agents checked the code and Claude's fixes between
  them. Claude wrote the tests and fixes (`tests/e2e-deep-findings.test.ts`, changes in `src/cli.ts`,
  `src/loop.ts`, `src/gate.ts`, `src/lock.ts`, `src/reconcile.ts`, `src/contract.ts`,
  `eval/run-eval.ts`; `evidence/31a`–`31k`).
- 2026-12-20 — Stranger run: my friend Shreyash's own Claude Code session typed the README commands on
  his Mac; he did the gate review himself. Claude read his report, fixed the three README gaps it
  found (`74c14557`), re-ran the README in order (`evidence/32`), added his shareable copy with his
  folder name redacted (`evidence/33-stranger-run`), and added labelled pointers under my text in
  `STRANGER-RUN.md`. Then a seventh review round: Claude fixed two more bugs test first
  (`tests/e2e-round7-findings.test.ts`, `src/gate.ts`, `src/reconcile.ts`, `eval/run-eval.ts`;
  `evidence/34`) and corrected the documentation mismatches a separate checker agent found.
- Throughout — Claude asked me questions, pointed out gaps in my wording, and saved my answers into
  the files; I chose which suggestions to take.
- 2026-12-20 — Demo video: Claude drafted the narration script, captured the terminal output on a
  fresh clone, and rendered the video with Brutalist (Remotion, external checkout). I recorded the
  narration in my own voice, and screen-recorded a live run that Claude joined to it with ffmpeg.

## Other AI tools
- 2026-12-18 — ChatGPT helped reword my three audit predictions (`packet/audit-note.md`) after
  Claude's feedback. The first versions were mine.

- 2026-12-20 — Claude wrote Memo A (`packet/memo-a-claude.md`), a comparison of ship / narrow /
  defer / stop, at my request, and later a dated addendum after my gate session. The decision,
  Memo B and the sign-off are mine.

## Code contribution estimate (2026-12-20)
About 6,000 lines of TypeScript in `src/`, `tests/`, `eval/`, `scripts/` (`wc -l`): written by Claude
from my gate, my test list and my audit decisions. Lines typed by me: the 85 lines of
`tests/omkar.test.ts` (my two tests; Claude set up the file header and imports). My contribution is the design decisions in `gate/`, which the
code and tests implement. No external code was copied; only the npm packages below are used.

## Third-party code and licenses
npm packages (installed 2026-12-18, versions pinned; licenses read from each package's `package.json`):

| Package | Version | License | Use |
|---|---|---|---|
| zod | 4.6.7 | MIT | runtime schema validation of tool calls |
| typescript | 7.1.2 | Apache-2.0 | type checking (dev) |
| tsx | 4.23.16 | MIT | run TypeScript directly (dev) |
| vitest | 5.1.2 | MIT | tests (dev) |
| prettier | 3.10.3 | MIT | formatting (dev) |
| @types/node | 22.20.8 | MIT | Node type definitions (dev) |

This project's own code: MIT (see `package.json`).

## Data
All mailbox, contact, and calendar data is synthetic and written for this project. No real
people, messages, or accounts.
