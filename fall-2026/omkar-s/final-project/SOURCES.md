# SOURCES

## Course material used
- INFO 7375 course repo (nikbearbrown/info-7375-prompt-engineering-for-generative-ai):
  `prerequisites/ai-policy.md`, `frictional.md`, `github-submission.md`, `relative-quartile.md`;
  Chapter 15 "Supervised capstone" (`chapters/15-supervised-capstone.md`,
  `lessons/15-supervised-capstone/`) — the ten-document packet and the three devices.

## What I wrote
✍️ (filled in as the project proceeds)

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

## Other AI tools
- 2026-12-18 — ChatGPT helped reword my three audit predictions (`packet/audit-note.md`) after
  Claude's feedback. The first versions were mine.

- 2026-12-20 — Claude wrote Memo A (`packet/memo-a-claude.md`), a comparison of ship / narrow /
  defer / stop, at my request. The decision, Memo B and the sign-off are mine.

## Code contribution estimate (2026-12-18)
About 1,950 lines of TypeScript in `src/`, `tests/`, `eval/`: written by Claude from my gate and test
list. Lines typed by me: none so far. My contribution is the design decisions in `gate/`, which the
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
