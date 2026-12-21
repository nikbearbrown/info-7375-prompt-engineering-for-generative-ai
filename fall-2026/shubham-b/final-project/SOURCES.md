# SOURCES

What was used, what the author wrote, and what Claude contributed. Third-party licences are read from the installed packages, not from memory. A separate file, [docs/SOURCES.md](docs/SOURCES.md), lists where the film's figures come from.

## What was used

| Thing | Version | Licence | What for |
|---|---|---|---|
| `@anthropic-ai/sdk` | 1.19.0 | Apache-2.0 | the Claude adapter (tested against a stub client; no live call has been made) |
| `playwright` | 1.63.0 | Apache-2.0 | scanner and re-scanner. This is the package the code imports (`src/adapters/browser-common.ts`). It resolves its own nested `playwright-core` 1.63.0, whose `browsers.json` maps to Chromium headless shell 153.0.8010.12 |
| `playwright-core` (separate top-level copy) | 1.65.2 | Apache-2.0 | installed only because `@axe-core/playwright` lists `playwright-core` as a peer dependency, and used there for TypeScript types only. This project does not import it and `@axe-core/playwright` does not load it at run time. It is not the version that ran the browser |
| `axe-core`, `@axe-core/playwright` | 4.14.1 | MPL-2.0 | the accessibility checks; used unmodified as dependencies |
| `pngjs` | 7.0.0 | MIT | screenshot comparison |
| `zod` | 4.6.7 | MIT | configuration and ledger schemas |
| `typescript` | 5.9.3 | Apache-2.0 | dev: type check |
| `vitest` | 5.1.2 | MIT | dev: tests |
| `tsx` | 4.23.15 | MIT | dev: runs the command-line entry points |
| `@types/node`, `@types/pngjs` | 22.20.7; 6.0.5 | MIT | dev: type declarations |
| Chromium headless shell (downloaded by Playwright) | 153 | Chromium's own licences, not reviewed here | the opt-in browser tests; not part of this folder |
| Node.js, npm, git | 24.22.3, 11.19.1, system git | their own licences | runtime and tooling |

Only the direct dependencies above were checked. The packages they pull in (`package-lock.json`) were **not** individually reviewed for licences. Nothing third-party is copied into this folder.

## Course and background material used

The assignment text and Chapter 15 (the packet, the gate and the sign-off) from the course repository; the author's own pitch film of 2026-11-23 and its brief ([docs/PROJECT-BRIEF.md](docs/PROJECT-BRIEF.md), [docs/film/](docs/film/README.md)). The figures the film quotes (WebAIM Million 2026, UsableNet 2025, the FTC order against accessiBe, AccessGuru at ASSETS '25) are cited in [docs/SOURCES.md](docs/SOURCES.md) and were not re-verified here.

## What the author wrote or decided

The choice of project and its brief; the one prediction the premortem is built around (the PF-04 sentence, 2026-12-17); and the decisions recorded as approvals in the build sessions, including: which findings are defects to fix and which are limitations; that a violation in an opened pull request stays blocked until a person releases it; that an unexpected exception is recorded as `run_aborted` and not as a fourth stop reason; the conservative content lint; that the layout tolerance may not be 1 and is not chosen without calibration; that the scripted test of the controlled failure be run and recorded; that raw evidence containing a local path and commit identifiers be withheld and sanitized copies published; that documents cite the course repository's commit for this folder and not a personal repository's commits; what is committed, staged and published. [AUTHOR: add anything you wrote yourself, with where it is.]

## What Claude contributed

Claude (Anthropic) through Claude Code, in sessions between 2026-12-09 and 2026-12-18:

- **Everything in `src/` and `test/`**: the contract tests (written before the code, step 1), the loop, the policy, the ledger, the adapters, the gate and the PR opener (steps 2 and 3), and every fix since, each written test-first.
- **Documents:** the contract ([docs/CONTRACT.md](docs/CONTRACT.md)), the decision records ([docs/DECISIONS.md](docs/DECISIONS.md)), the step guides, the premortem's scenarios, remediation and execution record ([docs/PREMORTEM.md](docs/PREMORTEM.md)), and the drafts of the ten packet documents, this file, the README and the FRICTIONAL and STRANGER-RUN scaffolds.
- **Reviews:** a read-only review of the remediation, an experiment that exposed the redirect-chain bypass, and the running and saving of the outputs in [docs/evidence/](docs/evidence/MANIFEST.md).
- **Not Claude's:** the prediction sentence; the approvals; the ship, narrow, defer or stop decision; the reflection; the sign-off; any recording; any stranger.

The author approved at the points listed in [FRICTIONAL.md](FRICTIONAL.md). [AUTHOR: state which files you read line by line and which you did not; the course may ask you to explain any line.]

Any Claude response shown in this folder is one that was actually received, with its date.
