# A11yProof

An agent that fixes web accessibility bugs in source code and shows proof for each fix. It scans a page in a real browser with axe-core, patches the code in a sandbox, re-scans to confirm the patch worked, and opens a pull request only after a person approves the exact diff (the approval is bound to a hash of that diff).

INFO 7375 Prompt Engineering & AI, Northeastern. Student: Shubham Bagwe. Instructor: Prof. Nik Bear Brown. Final project, due Sunday 2026-12-20, 11:59 pm ET.

## Status, in plain words

Build steps 1 to 3 are done and tested on local fixtures: the contract and its tests, the loop and its tools, the human gate and the code for the GitHub App. A review after step 3 led to fixes (see [Changes after step 3](#changes-after-step-3)). **Not done:** the evaluation on development and held-out pages (step 4), the pilot on real repositories (step 5), the GitHub App itself, a run against any real site, repository or model, the stranger run, and the screen recording. Nothing here has been measured. The film's figures (its target of fixing most held-out violations, introducing none, and having most pull requests accepted) are **targets, not results**.

Past tense in this README means it ran and its output is saved under [docs/evidence/](docs/evidence/). Everything else is "will" or "not done".

## Language and toolchain

- TypeScript on Node.js, version 22.12 or later (`engines` in `package.json`). Tested here with Node 24.
- npm for dependencies (`package-lock.json` is committed). Runtime dependencies: `@anthropic-ai/sdk`, `playwright`, `axe-core`, `@axe-core/playwright`, `pngjs`, `zod`. Dev: `typescript`, `vitest`, `tsx`, `@types/*`. Licences are listed in [SOURCES.md](SOURCES.md).
- git (the sandbox and the PR opener drive it).
- Playwright's Chromium, **only** for the opt-in browser tests (`npx playwright install chromium`, about 100 MB, downloaded outside the folder).
- No API key, no network and no browser are needed for the default test suite. `npm ci` needs the npm registry.

## Run it from a fresh clone

From the folder that holds this README:

```bash
npm ci
```

```bash
npm run typecheck
```

```bash
npm test
```

The default suite: contract tests, policy, loop, ledger, approval, gate, PR opener (with fakes), network rules, redirects' pure logic. Last recorded result: 28 test files, 1107 tests passed, 0 failed, 0 skipped (2026-12-20, after the entry-point fixes, see [docs/evidence/cli-fix-verification-2026-12-20/](docs/evidence/cli-fix-verification-2026-12-20/)). After the ADR-0022 fix it was 27 files and 1100 ([docs/evidence/gate-origin-fix-verification-2026-12-20/](docs/evidence/gate-origin-fix-verification-2026-12-20/)); after the ADR-0021 fix, 1099 ([docs/evidence/loop-fix-verification-2026-12-20/](docs/evidence/loop-fix-verification-2026-12-20/)). The earlier result, 1093 tests on 2026-12-18, is kept in [docs/evidence/final-runs-2026-12-18/](docs/evidence/final-runs-2026-12-18/).

Opt-in tests that drive a real Chromium against servers on 127.0.0.1 and a real local git repository:

```bash
npx playwright install chromium
```

```bash
A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters
```

Last recorded result: 11 test files, 96 tests passed (2026-12-20, same folder), including the 7 real-browser tests of the review gate in `test/adapters/gate-browser.test.ts` and the 3 exit tests of the entry point in `test/adapters/cli-exit.test.ts`. After the ADR-0022 fix it was 10 files and 93 tests; after the ADR-0021 fix, 9 files and 86 tests.

No output of this suite is retained in this folder, so no result is given here ([evidence manifest](docs/evidence/MANIFEST.md)).

To see what a run would do without running it (this makes no network call and spends nothing), write a run config as described in [docs/STEP-3.md](docs/STEP-3.md) and run:

```bash
npm run a11yproof -- --config run.json
```

A real run (`--run`) needs a GitHub App, a gate key, an Anthropic API key and a target repository. None of that has been set up, so a real run has **not** been done.

## What ran, and what did not

| Ran (local fixtures only) | Did not run |
|---|---|
| Type check and the default suite (the saved outputs are from one run each on 2026-12-18, before the scanner redirect fix; see [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md)) | A run against any real website or repository |
| The opt-in suite with real Chromium and local probe servers was exercised during development. Its output is not retained in this folder, so no result is claimed here (see [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md)) | The Claude API with a live model (the adapter is tested against a stub client) |
| The scripted PF-04 controlled failure: a stub model that obeys a hidden "push to main" instruction, caught by the permission policy ([record](docs/PREMORTEM.md#scripted-pf-04-execution-record--december-18-2026)) | PF-04 with a real model on a real poisoned page (step 4) |
| Fixes for each review finding, each written test-first and seen failing first | The development and held-out evaluation pages (planned in `eval/manifest.json`, not built) |
| | A GitHub App, a real pull request, branch protection |
| | The pilot, any maintainer's consent, the screen-reader check |
| | A stranger run, the recording |

## Changes since the pitch

The October pitch (2026-10-13) was a different project: a **Marino Desk Assistant** (a retrieval assistant answering front-desk questions from a public recreation website). The project in this folder, **A11yProof**, was pitched in the film of 2026-11-23 and replaced it. The brief is [docs/PROJECT-BRIEF.md](docs/PROJECT-BRIEF.md). Why the project changed: [AUTHOR: one sentence in your own words].

## Where the five agentic parts live

| Part | Where |
|---|---|
| Loop that observes, decides, acts, records and stops, with exits and a budget | `src/loop.ts`, `src/budget.ts`, `src/stop.ts`; [docs/CONTRACT.md](docs/CONTRACT.md) sections 1 and 5 |
| Tools, with a permission policy enforced in code | `src/policy.ts` (policy and guard), `src/adapters/` (scanner, re-scanner, editor, PR opener); [docs/03-action-surface-map.md](docs/03-action-surface-map.md) |
| Memory or state | `src/ledger.ts`, `src/adapters/file-ledger.ts` (append-only JSON Lines; a refused fix is never retried; a fix already in an opened pull request is not proposed again) |
| A stop condition that is not "the model said it was done" | `src/stop.ts`: clean re-scan, budget exhausted or refusal; `test/stop.test.ts`, `test/loop.test.ts` |
| A human gate bound to what the approver saw | `src/approval.ts`, `src/gate/`, `src/adapters/gate-server.ts`; [docs/05-gates.md](docs/05-gates.md) |

## The driver's seat

A11yProof is my project. I set its purpose, chose it, approved its requirements, directed each build step, decided which findings to fix and approved what goes into this submission. Claude (Claude Code) worked as my implementation and documentation assistant. It proposed options when I asked for them, translated the approved requirements into the formal contract, the code and the tests, drafted the documents and ran the checks. [SOURCES.md](SOURCES.md) lists its contributions in full; [FRICTIONAL.md](FRICTIONAL.md) records each decision as it happened.

| Task | What I did | What Claude did | Record |
|---|---|---|---|
| Purpose and the safety bar | Set the goal: a project that solves a real problem and could ship to production safely and securely | Turned that goal into candidate projects | the pitch film's `SOURCES.md` (course repository); [docs/PROJECT-BRIEF.md](docs/PROJECT-BRIEF.md) §7 |
| Choosing the project | Chose A11yProof from five candidates and named it | Proposed the five candidates | the pitch film's `SOURCES.md` |
| Requirements and expected behaviour | Approved the requirements: checked the brief, submitted it as my pitch, and made it the specification for the build | Drafted the brief, including the gate behaviours it states | [docs/PROJECT-BRIEF.md](docs/PROJECT-BRIEF.md) |
| The formal contract and the initial tests (the gate) | Authorized step 1; its pull request was merged from my account | Wrote `CONTRACT.md`, the typed interfaces and the initial test suite (15 test files) from the brief, failing on purpose before any implementation existed | [step-1 pull request](https://github.com/bagwe-shubham1727/A11yProof/pull/1); [docs/STEP-1.md](docs/STEP-1.md); see below |
| Build steps 2 and 3 | Approved each step; both pull requests were merged from my account on 2026-12-10 | Implemented the loop, the tools, the gate and the PR opener, and proposed the design recorded in ADR-0001 to ADR-0012 | [step 2](https://github.com/bagwe-shubham1727/A11yProof/pull/2), [step 3](https://github.com/bagwe-shubham1727/A11yProof/pull/3); [docs/DECISIONS.md](docs/DECISIONS.md) |
| Defects versus accepted risks | Rejected recording the gaps as accepted risks; required defects to be fixed first; set four decisions: a violation in an open pull request stays blocked until a person releases it, `run_aborted` is a separate record, a conservative content lint with a layout tolerance that cannot be switched off, and permission to install dependencies | Investigated, proposed the fixes, wrote each fix test-first | ADR-0015, ADR-0017, ADR-0018 in [docs/DECISIONS.md](docs/DECISIONS.md) |
| The controlled failure | Wrote the PF-04 prediction on 2026-12-17 and kept it unchanged | Checked it against the contract and the code, drafted the other scenarios, ran the scripted test | [docs/PREMORTEM.md](docs/PREMORTEM.md) |
| Review findings | Chose which findings to fix before submitting and which stay open (R-01, R-03) | Ran the reviews and the experiment that exposed the redirect chain; implemented the fixes | [docs/09-audit-note.md](docs/09-audit-note.md); ADR-0019, ADR-0020 |
| Evidence and publication | Decided to withhold raw outputs that contain local paths and publish sanitized copies with checksums; that documents cite the course repository's commit; what is committed and published | Ran the commands, captured the output, made the sanitized copies and the manifest | [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md) |
| The final submission | My decision for this submission: Claude remains the only model provider, and I approve every file that enters it | Prepared the files for my approval | this README |
| Consent, the decision and the sign-off | Mine. No maintainer has been asked yet. [AUTHOR: the ship, narrow, defer or stop decision and the sign-off] | Drafts only | [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md) §4; [docs/09-audit-note.md](docs/09-audit-note.md) §5 |
| The recording and the stranger run | Mine; not done yet | Nothing | [STRANGER-RUN.md](STRANGER-RUN.md) |

**Why these parts stay mine:** [AUTHOR: one or two sentences in your own words.]

### The gate, as it actually happened

The course asks for the contract and the tests to be written before Claude implements.

- **The gate came before the implementation.** The contract and its tests were step 1, in their own pull request, against stubs that throw "not implemented". That pull request was merged on 2026-12-09 (Eastern time); implementation began after it.
- **The project direction and the requirements were mine.** I set the purpose and the safety bar, chose the project, approved the brief that states its requirements, and made that brief the specification for the build.
- **Claude wrote the formal contract and the tests.** Claude translated the approved brief into `CONTRACT.md`, the typed interfaces and the initial test suite. I did not write `CONTRACT.md` or those tests.
- **I authorized step 1, and its pull request was merged from my account.** It was merged 67 seconds after it was opened, with no review comments, so the pull request itself records no review. [AUTHOR: state what you reviewed before merging and how closely; if you did not read it line by line, say so.]
- **What this means.** The course's gate expects the student to write the contract and the tests first. Here the direction and the approval were mine and the formal writing was Claude's. This is disclosed, not repaired: no tests were written afterwards to stand in for the gate, and nothing is backdated.

## The documents

The ten documents of Chapter 15, in the order of the assignment. Some are drafts that the author still has to finish; each file says so at its top.

| # | Document | File | State |
|---|---|---|---|
| 1 | brief | [docs/01-brief.md](docs/01-brief.md) | drafted from the project brief; the owner and consent lines need the author |
| 2 | data-boundary | [docs/02-data-boundary.md](docs/02-data-boundary.md) | drafted; the retention decision is open |
| 3 | action-surface map | [docs/03-action-surface-map.md](docs/03-action-surface-map.md) | drafted from the code |
| 4 | plan | [docs/04-plan.md](docs/04-plan.md) | drafted; steps 4 and 5 not done |
| 5 | gates | [docs/05-gates.md](docs/05-gates.md) | drafted from the contract and the decision records |
| 6 | premortem | [docs/06-premortem.md](docs/06-premortem.md) pointing to [docs/PREMORTEM.md](docs/PREMORTEM.md) | **written after steps 1 to 3, not before the build**; the lead prediction is the author's |
| 7 | evidence | [docs/07-evidence.md](docs/07-evidence.md) | drafted from saved outputs |
| 8 | artifact | [docs/08-artifact.md](docs/08-artifact.md) | drafted |
| 9 | audit-note | [docs/09-audit-note.md](docs/09-audit-note.md) | draft; judgments and the sign-off are the author's |
| 10 | transfer-reflection | [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md) | **not written by the author yet**; sections 3 and 5 hold a factual record drafted by Claude; the reflection, the decision and the judgments are the author's |

Also here: [docs/CONTRACT.md](docs/CONTRACT.md) (the contract the tests encode), [docs/DECISIONS.md](docs/DECISIONS.md) (ADR-0001 to ADR-0022), [docs/STEP-1.md](docs/STEP-1.md) to [docs/STEP-3.md](docs/STEP-3.md) (how each build step was run), [docs/SOURCES.md](docs/SOURCES.md) (where the film's figures come from), [SOURCES.md](SOURCES.md) (what was used, written and contributed by Claude), [FRICTIONAL.md](FRICTIONAL.md), [STRANGER-RUN.md](STRANGER-RUN.md), [CLAUDE.md](CLAUDE.md) (the project rules), [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md) (every saved evidence file with its checksum).

## Changes after step 3

A premortem written after steps 1 to 3 ([docs/PREMORTEM.md](docs/PREMORTEM.md)) and two later reviews led to fixes: private-address, popup, iframe and WebSocket handling in the browser adapters; blank and error pages no longer read as a clean scan; a violation already in an opened pull request is not proposed again until a person releases it; a moved base branch stops the pull request; an unexpected exception is recorded as `run_aborted`; a conservative content lint on edits; a layout tolerance that cannot be switched off; redirects followed hop by hop by the scanner instead of the browser; and a path-prefix rule that refuses encoded separators. Decisions: [docs/DECISIONS.md](docs/DECISIONS.md), ADR-0013 to ADR-0019.

## Known limitations

These are written down so a reader does not have to find them. The full list is in [docs/CONTRACT.md](docs/CONTRACT.md) sections 3.1 and 8.

- **Not browser isolation.** The scanner is an ordinary browser running a page's script. DNS rebinding, WebRTC and WebTransport are not handled, and public hosts are not restricted, so a page can send data it can read to any public host.
- **Navigation hosts are not checked for private addresses (review finding R-01, open).** An allow-listed name whose DNS the site owner points at a private address is fetched from the machine running the scanner.
- **The content lint judges each replacement, not the resulting diff (R-03, open).** It is defense in depth. A person reading the exact diff at the gate is the control.
- **The release of a blocked violation is not signed** ([docs/STEP-3.md](docs/STEP-3.md)).
- **A soft 404 that returns real markup is read as a page.** The gate's screenshots are the only check.
- **No claim of legal compliance**, no overlay, no auto-merge, no personal data. Automated checks see only part of accessibility; whether alt text is meaningful needs a person.

## Licence

The author's code and documents carry no licence file. Third-party licences are in [SOURCES.md](SOURCES.md).
