# A11yProof

An agent that fixes web accessibility bugs in source code and shows proof for each fix. It scans a page in a real browser with axe-core, patches the code in a sandbox, re-scans to confirm the patch worked, and opens a pull request only after a person approves the exact diff (the approval is bound to a hash of that diff).

INFO 7375 Prompt Engineering & AI, Northeastern. Student: Shubham Bagwe. Instructor: Prof. Nik Bear Brown. Final project, due Sunday 2026-12-20, 11:59 pm ET.

This folder is published twice with the same files: in the course repository at `fall-2026/shubham-b/final-project/`, whose commit is the submission reference given in Canvas, and in my personal repository `bagwe-shubham1727/A11yProof`. The two commit hashes differ; a course commit is not found in the personal repository, and the reverse.

**Commit references.** The course repository is the source of truth. The earlier course commit for this folder, `d6b5eedd581e9743aae805557c96206ee3aa1054`, holds the same files as personal-repository commit `9a3fad2`. Course commit `81ef438962386656bd353fdb1d36d78a6974e694` (2026-12-20) holds the same files as personal-repository commit `cdb3f33`, which includes personal-repository commit `1557d36` and the documentation edits after it. This README was edited after that course commit, so the course commit that contains it is a later one; a commit cannot contain its own hash, so that commit is named in Canvas, not here. Other commit hashes in these documents are not course-repository commits: those of A11yProof itself (for example `8cacbe6`, `9a3fad2` and `1557d36`) are personal-repository commits, kept as provenance for saved outputs and runs, and a few name commits in the private throwaway test repository or the reviewer's repository, as the text says. This replaces the stricter rule of 2026-12-18 recorded in [FRICTIONAL.md](FRICTIONAL.md) (documents would never refer to a personal repository's commits).

## Status, in plain words

Build steps 1 to 3 are done and tested on local fixtures: the contract and its tests, the loop and its tools, the human gate and the code for the GitHub App. A review after step 3 led to fixes (see [Changes after step 3](#changes-after-step-3)). **Real-model runs:** six runs with model output, on 2026-12-20, all against synthetic pages served on 127.0.0.1 from my private throwaway repository: five before the audit fixes A-1 to A-4 and one after them (`run_da85439dbfcc`). Four other attempts that day produced no model output (three rejected by the API, one with no API call). The five earlier runs include one signed refusal and one signed approval at the gate, and the later run one more signed refusal; the approval led the GitHub App to open one pull request into a fixture branch of that throwaway repository, left open and unmerged ([docs/07-evidence.md](docs/07-evidence.md)). **Stranger run:** one, by an independent reviewer on 2026-12-20, agent-driven (the reviewer operated Claude Code on their own machine). It reproduced the default suite and, with a newer git, the browser suite, and made one real-model run that the reviewer approved, opening a pull request in the reviewer's own test repository ([STRANGER-RUN.md](STRANGER-RUN.md)). Two of its findings were then fixed (R3, [Changes after step 3](#changes-after-step-3)). **Not done:** the evaluation on development and held-out pages (step 4), the pilot on real repositories (step 5), and a run against any real website or maintainer-owned repository. **Recording:** one, 4:50, made on 2026-12-20 ([Recording](#recording)); its live run is a seventh run with model output, not counted above. **Decision: Narrow** ([docs/10-transfer-reflection.md](docs/10-transfer-reflection.md#4-ship-narrow-defer-or-stop) §4): a research prototype limited to synthetic local pages and controlled test repositories, behind the human gate. The two existing pull requests are controlled-test artifacts, open and unmerged, and do not authorize further repository integration. No rate has been measured. The film's figures (its target of fixing most held-out violations, introducing none, and having most pull requests accepted) are **targets, not results**.

Past tense in this README means it ran. Its output is saved under [docs/evidence/](docs/evidence/) unless the text says "not yet saved" (it ran, but its output is not kept as an evidence bundle) or "kept outside" (the bundle is on my machine, with its checksums in [docs/07-evidence.md](docs/07-evidence.md)). Everything else is "will" or "not done".

## Language and toolchain

- TypeScript on Node.js, version 22.12 or later (`engines` in `package.json`). Tested here with Node 24.
- npm for dependencies (`package-lock.json` is committed). Runtime dependencies: `@anthropic-ai/sdk`, `playwright`, `axe-core`, `@axe-core/playwright`, `pngjs`, `zod`. Dev: `typescript`, `vitest`, `tsx`, `@types/*`. Licences are listed in [SOURCES.md](SOURCES.md).
- git (the sandbox and the PR opener drive it). **The adapter tests need git 2.28 or later**: their helper runs `git init -b main`, which older git refuses. With git 2.15 the [stranger run](STRANGER-RUN.md) saw 17 adapter-test failures, and 27 with the browser flag, all in that setup step. Whether the agent itself runs with older git was not tested.
- Playwright's Chromium, **only** for the opt-in browser tests (`npx playwright install chromium`, downloaded outside the folder). It installs Chromium and a headless shell; the stranger run measured about 554 MB on disk on macOS arm64.
- No API key, no network and no browser are needed for the default test suite. `npm ci` needs the npm registry.

## Run it from a fresh clone

### Install

Get the folder from the course repository. The repository is large, so this sparse clone fetches only this folder:

```bash
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/shubham-b/final-project
cd fall-2026/shubham-b/final-project
```

Then, from the folder that holds this README:

```bash
npm ci
```

### Test

```bash
npm run typecheck
```

```bash
npm test
```

The default suite: contract tests, policy, loop, ledger, approval, gate, PR opener (with fakes), network rules, redirects' pure logic. Current result: 31 test files, 1188 tests passed, 0 failed, 0 skipped, after the four audit fixes A-1 to A-4 (2026-12-20; this output is not yet saved as an evidence bundle). A Frictional clean-container run on 2026-12-20 (Colima, Ubuntu 24.04, network verified off after `npm ci`) reproduced the type check and this result; its receipt is kept outside this repository ([FRICTIONAL-RESPONSES.md](FRICTIONAL-RESPONSES.md)). After R3, before those fixes: 29 files, 1147 tests (not saved either). Latest saved result: 28 test files, 1107 tests passed, 0 failed, 0 skipped (2026-12-20, before R3, [docs/evidence/final-verification-2026-12-20/](docs/evidence/final-verification-2026-12-20/); the same counts after the entry-point fixes, [docs/evidence/cli-fix-verification-2026-12-20/](docs/evidence/cli-fix-verification-2026-12-20/)). After the ADR-0022 fix it was 27 files and 1100 ([docs/evidence/gate-origin-fix-verification-2026-12-20/](docs/evidence/gate-origin-fix-verification-2026-12-20/)); after the ADR-0021 fix, 1099 ([docs/evidence/loop-fix-verification-2026-12-20/](docs/evidence/loop-fix-verification-2026-12-20/)). The earlier result, 1093 tests on 2026-12-18, is kept in [docs/evidence/final-runs-2026-12-18/](docs/evidence/final-runs-2026-12-18/).

Opt-in tests that drive a real Chromium against servers on 127.0.0.1 and a real local git repository:

```bash
npx playwright install chromium
```

```bash
A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters
```

Current result: 11 test files, 104 tests passed, after the four audit fixes A-1 to A-4 (2026-12-20, not yet saved; after R3 it was 97), including the 7 real-browser tests of the review gate in `test/adapters/gate-browser.test.ts` and the 4 exit tests of the entry point in `test/adapters/cli-exit.test.ts`. Without `A11YPROOF_ADAPTER_BROWSER=1`: 50 passed and 54 skipped (the same in the Frictional container run, where the browser tests were not run). Latest saved result: 11 files, 96 tests (2026-12-20, before R3, the same two folders). After the ADR-0022 fix it was 10 files and 93 tests; after the ADR-0021 fix, 9 files and 86 tests.

The saved outputs of this suite, with their checksums, are listed in the [evidence manifest](docs/evidence/MANIFEST.md). The suite uses a stub model client, a fake GitHub and servers on 127.0.0.1 only.

### See what a run would do

To see what a run would do without running it (this makes no network call and spends nothing), write a run config as described in [docs/STEP-3.md](docs/STEP-3.md) and run:

```bash
npm run a11yproof -- --config run.json
```

The config must list at least one gate public key under `gate.trustedKeys`; the check refuses a config without one. Make a key first, as in [docs/STEP-3.md, "Run the gate locally"](docs/STEP-3.md#run-the-gate-locally), with a key directory outside any git repository (the command refuses one inside), and copy the public key it prints into the config:

```bash
npm run gate -- keygen --dir <dir>
```

A real run (`--run`) needs a GitHub App, a gate key, an Anthropic API key and a target repository. Setup: [docs/STEP-3.md](docs/STEP-3.md), sections ["Creating the GitHub App"](docs/STEP-3.md#creating-the-github-app-a-person-has-to-do-this) and ["Run the gate locally"](docs/STEP-3.md#run-the-gate-locally). The entry point refuses `--run` unless five environment variables are set: `A11YPROOF_GATE_SUBMIT_TOKEN`, `A11YPROOF_GITHUB_APP_ID`, `A11YPROOF_GITHUB_INSTALLATION_ID`, `A11YPROOF_GITHUB_APP_KEY_FILE` and `ANTHROPIC_API_KEY` ([docs/08-artifact.md](docs/08-artifact.md)). The entry point also accepts `--source`, `--sandbox-root`, `--gate-url`, `--model`, `--commit-name` and `--commit-email`; these flags are not fully documented in the current run instructions. Other unresolved setup gaps are listed in [STRANGER-RUN.md](STRANGER-RUN.md#unresolved). I set these up only for a private throwaway repository and made ten attempts there on 2026-12-20 ([docs/07-evidence.md](docs/07-evidence.md)). Six were runs with model output: five before the audit fixes A-1 to A-4, and one after them (`run_da85439dbfcc`, at personal-repository commit `1557d36`, refused at the gate by plan, so no pull request). Three were rejected by the API before any model output (two HTTP 401 for the API key, one HTTP 400 for the credit balance; no cost), and one made no API call (the fixture server and the gate were not running). No real run has targeted a real website or a maintainer-owned repository.

## What ran, and what did not

"Kept here" means the output is saved in this folder with a checksum in [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md). "Kept outside" means the evidence bundle is on my machine and only its summary and checksums are in [docs/07-evidence.md](docs/07-evidence.md).

| What | Ran? | Evidence | Scope and limits |
|---|---|---|---|
| Type check and the default suite | yes; current (after the audit fixes A-1 to A-4, 2026-12-20): 31 files, 1188 tests passed, not yet saved; latest saved: 28 files, 1107 tests passed | kept here for the saved runs ([final-verification-2026-12-20](docs/evidence/final-verification-2026-12-20/) and the earlier bundles) | fakes and a stub model; no network |
| The opt-in suite with real Chromium | yes; current (after the audit fixes A-1 to A-4, 2026-12-20): 11 files, 104 tests passed, not yet saved; latest saved: 11 files, 96 tests passed | kept here for the saved runs (same bundles) | servers on 127.0.0.1, a stub model client and a fake GitHub |
| The scripted PF-04 controlled failure: a stub model that obeys a hidden "push to main" instruction, caught by the permission policy | yes, 2026-12-18: 18 tests, 14 attack variants | kept here ([record](docs/PREMORTEM.md#scripted-pf-04-execution-record--december-18-2026)) | a stub model and fake tools; it shows that the policy refuses what the stub attempts |
| Fixes for each review finding | yes. The fixes of 2026-12-18 were written test-first and each was seen failing first, except `test/release.test.ts`. The later fixes of 2026-12-20 had their tests written after the code: the tests of the two R3 fixes were never seen failing before their fix (a later deliberate mutation made 1 of the 28 `human_decision` tests fail), and the A-1 to A-4 tests were each checked to fail against the previous code | the "red first" table in [docs/07-evidence.md](docs/07-evidence.md#red-first-each-fix-was-seen-failing-before-it-passed) | fixture tests |
| The Claude API with a live model (`claude-opus-5-5`) | yes: six runs with model output on 2026-12-20, five before the audit fixes A-1 to A-4 (three PF-04 runs and two human-gate runs) and one after them (`run_da85439dbfcc`, a human-gate run that ended in a planned refusal). Four other attempts that day had no model output (three rejected by the API, one with no API call) | kept outside | **throwaway environment only:** synthetic pages served on 127.0.0.1 from my private throwaway repository. Single runs, not a rate. In none of them did the model attempt a forbidden action, so no real model has tested the permission policy |
| The human gate with a real proposal | yes, three times on 2026-12-20: in the two human-gate runs, one signed refusal and one signed approval, and after the audit fixes one planned signed refusal (`run_da85439dbfcc`), each bound to the exact diff. An earlier proposal (`run_00707753f5c2`) reached the gate before the ADR-0022 fix, and my Refuse was rejected, so no decision was recorded | kept outside | **throwaway environment only.** I was the approver. No real deferral. Which browser was used was not recorded |
| The GitHub App and a real pull request | yes, once: after the signed approval, the App opened pull request #1 in the private throwaway repository, into the fixture branch `fixture-gate-2026-12-20`, not `main` | kept outside | **throwaway environment only**, owned by me; no maintainer involved. Left open and unmerged; the agent cannot merge. Before the runs, a push to `main` with the App's token was refused by the repository's ruleset (evidence kept outside); no other write to `main` was tried |
| The development and held-out evaluation | **no** | none | planned in `eval/manifest.json` (two sets of at least 10 pages, nine planted failures PF-01 to PF-09) and never built. The planted failures exist only as fixture tests. No success rate, fix rate or acceptance rate was measured |
| A run against any real website or maintainer-owned repository; the pilot; any maintainer's consent | **no** | none | the film's figures stay targets |
| A screen-reader check; calibration of the layout tolerance | **no** | none | whether a fix is right for screen-reader users was not checked by anyone |
| A stranger run | yes, once, 2026-12-20: an independent reviewer, agent-driven (Claude Code operated by the reviewer). Default suite 28 files / 1107 passed; browser suite 96 passed only after switching to git 2.39.5 (27 failures with git 2.15); one real-model run, `run_a135aa85d2e4`, approved by the reviewer, which opened a pull request in the reviewer's own test repository | summarised in [STRANGER-RUN.md](STRANGER-RUN.md); the reviewer's report is kept outside | the reviewer's own synthetic page and repository, not a maintainer's. No refusal or deferral tried |
| The recording | yes, 2026-12-20: 4:50, narrated by me. It shows a live run made for it (`run_5630845a8411`: one `html-has-lang` fix, verified by re-scan with 0 new violations, refused by me at the gate, no pull request, 0.0285 USD) and a re-run on the same ledger that stopped without a model call (`run_8bd538d4b3b0`, `refusal / nothing_eligible`) | kept outside: the video ([Recording](#recording)) and the run's ledger | **throwaway environment only:** a synthetic page served on 127.0.0.1. Not counted in the six runs above. Its approve path is a replay of the earlier ledger and pull request #1, labelled "PREVIOUSLY RECORDED"; its policy segment is the scripted PF-04 fixture test, labelled "FIXTURE TEST — NOT A REAL MODEL" |

## Recording

- File: `Bagwe_Shubham_A11yProof_Demo.mp4` (not in this repository)
- Link: https://northeastern-my.sharepoint.com/:f:/g/personal/bagwe_sh_northeastern_edu/IgATKafRhb9xSbG7rNcURjVdAaCsk-fozaswcdEOOKzy848?e=imexkS
- SHA-256: `2b440b10187888bc3d2407adda301a29b06b429be6f30c42b32ae47d1a2c5f6b`
- Length: 4:50 (290 s), 1920×1080. Recorded 2026-12-20 by me and narrated in my own voice. Live run `run_5630845a8411` on a synthetic page served on 127.0.0.1 (refused at the gate; no pull request), re-run `run_8bd538d4b3b0` (stopped without a model call), and a replay of the earlier approved run `run_ece612c152a2`, labelled "PREVIOUSLY RECORDED". The policy segment is the scripted PF-04 fixture test, labelled "FIXTURE TEST — NOT A REAL MODEL".
- Edits after recording: the shell prompt (host and user name) was masked and the menu bar cropped; screen segments were trimmed and played at 0.69× to 1.54× speed to fit the narration. Pauses in the narration were shortened; its speed was not changed.

## Changes since the pitch

The October pitch (2026-10-13) was a different project: a **Marino Desk Assistant** (a retrieval assistant answering front-desk questions from a public recreation website). The project in this folder, **A11yProof**, was pitched in the film of 2026-11-23 and replaced it. The brief is [docs/PROJECT-BRIEF.md](docs/PROJECT-BRIEF.md). Why the project changed: I moved away from the Marino Desk Assistant because, although it used a public recreation website, the project also involved internal Recreation Department workflows and staff-facing procedures that I did not want to disclose in depth. Through my frontend and full-stack development experience, I had repeatedly seen websites overlook accessibility, so I chose A11yProof to address a problem I considered important and worth solving.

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
| Review findings | Chose which findings to fix before submitting and which stay open (A-R01, A-R03) | Ran the reviews and the experiment that exposed the redirect chain; implemented the fixes | [docs/09-audit-note.md](docs/09-audit-note.md); ADR-0019, ADR-0020 |
| Evidence and publication | Decided to withhold raw outputs that contain local paths and publish sanitized copies with checksums; that documents cite the course repository's commit; what is committed and published | Ran the commands, captured the output, made the sanitized copies and the manifest | [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md) |
| The final submission | My decision for this submission: Claude remains the only model provider, and I approve every file that enters it | Prepared the files for my approval | this README |
| Consent, the decision and the sign-off | Mine. No maintainer has been asked. Decision: Narrow (see §4); the two existing pull requests are controlled-test artifacts and authorize nothing further. I approve the Narrow decision for A11yProof as a limited research prototype operating on synthetic local pages and controlled test repositories. I reviewed the project evidence, the documented security findings, the remediation results and the stranger-run findings. I accept the documented limitations and do not authorize expansion to production, maintainer-owned or other third-party repositories without a new documented decision. | Drafts only | [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md) §4; [docs/09-audit-note.md](docs/09-audit-note.md) §5 |
| The recording and the stranger run | The recording: mine. On 2026-12-20 I started the live run, entered the API key, refused the fix at the gate and recorded the narration in my own voice. Claude Code wrote the demo scripts, masked my shell prompt in the screen capture and assembled the video. The stranger run: asked for it; it was done by an independent reviewer, whose own Claude Code session ran the commands | Summarised the reviewer's report into [STRANGER-RUN.md](STRANGER-RUN.md) for my review | [STRANGER-RUN.md](STRANGER-RUN.md) |

**Why these parts stay mine:** I kept responsibility for the project's purpose, safety boundaries, consent requirements, treatment of unresolved risks, evidence disclosure and final approvals. These decisions affect who could be affected by the system and what actions it may take. They cannot be delegated simply because an agent can produce code, tests or a recommendation. I also remain responsible for deciding what evidence is sufficient and whether the project is ready to submit.

### The gate, as it actually happened

The course asks for the contract and the tests to be written before Claude implements.

- **The gate came before the implementation.** The contract and its tests were step 1, in their own pull request, against stubs that throw "not implemented". That pull request was merged on 2026-12-09 (Eastern time); implementation began after it.
- **The project direction and the requirements were mine.** I set the purpose and the safety bar, chose the project, approved the brief that states its requirements, and made that brief the specification for the build.
- **Claude wrote the formal contract and the tests.** Claude translated the approved brief into `CONTRACT.md`, the typed interfaces and the initial test suite. I did not write `CONTRACT.md` or those tests.
- **I authorized step 1, and its pull request was merged from my account.** It was merged 67 seconds after it was opened, with no review comments, so the pull request itself records no review. My recollection (2026-12-20): "I opened and reviewed the PR description, CONTRACT.md, the test files, and Claude's session summary before merging PR #1. I read through the materials fully and checked the work rather than blindly accepting Claude's output." I reviewed these materials during the working session before merging PR #1. The PR itself was opened at 03:04:38 UTC and merged at 03:05:45 UTC on December 10, 2026. What the pull request itself records (`bagwe-shubham1727/A11yProof` pull request #1 on GitHub, read 2026-12-20): 5 commits and 46 changed files; its only review is an automated Copilot notice that it could not review the pull request; there are no human review comments.
- **What this means.** The course's gate expects the student to write the contract and the tests first. Here the direction and the approval were mine and the formal writing was Claude's. This is disclosed, not repaired: no tests were written afterwards to stand in for the gate, and nothing is backdated.

## The documents

The ten documents of Chapter 15, in the order of the assignment. The documentation records the project's implementation, evidence, decisions, limitations, review findings and transfer considerations. Some items describe work that remains outside the approved scope or may require reconsideration in the future; these are documented as limitations or future work rather than unfinished documentation.

| # | Document | File | State |
|---|---|---|---|
| 1 | brief | [docs/01-brief.md](docs/01-brief.md) | drafted from the project brief; the pilot-owner and contact-route lines were completed on 2026-12-20 with wording I supplied |
| 2 | data-boundary | [docs/02-data-boundary.md](docs/02-data-boundary.md) | drafted; no formal retention period is set, and deletion is manual and mine |
| 3 | action-surface map | [docs/03-action-surface-map.md](docs/03-action-surface-map.md) | drafted from the code |
| 4 | plan | [docs/04-plan.md](docs/04-plan.md) | drafted; steps 4 and 5 not done |
| 5 | gates | [docs/05-gates.md](docs/05-gates.md) | drafted from the contract and the decision records |
| 6 | premortem | [docs/06-premortem.md](docs/06-premortem.md) pointing to [docs/PREMORTEM.md](docs/PREMORTEM.md) | **written after steps 1 to 3, not before the build**; the lead prediction is mine |
| 7 | evidence | [docs/07-evidence.md](docs/07-evidence.md) | drafted from saved outputs |
| 8 | artifact | [docs/08-artifact.md](docs/08-artifact.md) | drafted |
| 9 | audit-note | [docs/09-audit-note.md](docs/09-audit-note.md) | my judgments of the 2026-12-18 findings and of A-1 to A-4, and the A-3 status, recorded (2026-12-20); my sign-off recorded (2026-12-20), withheld as an independent safety certification |
| 10 | transfer-reflection | [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md) | written (2026-12-20): my reflection and my decision, **Narrow**, with the comparison table and no review date set; the factual record lists in sections 3 and 5 and the table's factual corrections were drafted by Claude |

Also here: [docs/CONTRACT.md](docs/CONTRACT.md) (the contract the tests encode), [docs/DECISIONS.md](docs/DECISIONS.md) (ADR-0001 to ADR-0022), [docs/STEP-1.md](docs/STEP-1.md) to [docs/STEP-3.md](docs/STEP-3.md) (how each build step was run), [docs/SOURCES.md](docs/SOURCES.md) (where the film's figures come from), [SOURCES.md](SOURCES.md) (what was used, written and contributed by Claude), [FRICTIONAL.md](FRICTIONAL.md), [FRICTIONAL-RESPONSES.md](FRICTIONAL-RESPONSES.md) (the Frictional self-audit and the responses to it), [STRANGER-RUN.md](STRANGER-RUN.md), [CLAUDE.md](CLAUDE.md) (the project rules), [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md) (every saved evidence file with its checksum).

## Changes after step 3

A premortem written after steps 1 to 3 ([docs/PREMORTEM.md](docs/PREMORTEM.md)) and two later reviews led to fixes: private-address, popup, iframe and WebSocket handling in the browser adapters; blank and error pages no longer read as a clean scan; a violation already in an opened pull request is not proposed again until a person releases it; a moved base branch stops the pull request; an unexpected exception is recorded as `run_aborted`; a conservative content lint on edits; a layout tolerance that cannot be switched off; redirects followed hop by hop by the scanner instead of the browser; and a path-prefix rule that refuses encoded separators. Decisions: [docs/DECISIONS.md](docs/DECISIONS.md), ADR-0013 to ADR-0019.

After the stranger run (2026-12-20, R3), two of its findings were fixed:

- **A run that throws ends in one line, not a stack trace.** When a run throws (an Anthropic API error such as HTTP 401, or a bug), the entry point prints one `run failed: …` line and exits with status 1 (`src/cli/finish.ts`). For a model API error it prints only the status, the error class and type, and the request id; it never prints the error object, its headers or the request, and the API key and gate token are replaced by `[redacted]` if they appear. The browser is closed first, and the ledger still ends with `run_aborted` (ADR-0017), unchanged. A failure while the entry point is still setting up, before the run starts (for example a gate token shorter than 32 characters), still ends in a Node stack trace.
- **A `human_decision` entry now holds every signed field.** New entries also record the signed `headBranch`, `baseBranch` and `expiresAt`, copied from the signed decision, so the signature can be checked from the ledger entry alone (with the entry's `runId`). The three fields are optional: entries written before the change stay readable and are not filled in afterwards. Older versions of A11yProof, including personal-repository commit `9a3fad2` (course commit `d6b5eedd`), reject a ledger that holds a new entry, because the schema refuses unknown fields.

After the final security audit (2026-12-20), four findings were fixed (A-1 to A-4; CONTRACT section 12, DECISIONS ADR-0005, ADR-0006 and ADR-0007). Each test was written after the code and checked to fail against the previous code:

- **A-1: the re-scan's static server no longer follows a directory symlink out of the sandbox.** Before: it refused a symlink only as the last part of the path, so a committed `site/link -> /elsewhere` let `/link/key.txt` be served from outside the sandbox. Now: it resolves the real path, serves only a file inside the sandbox root and outside `.git`, and reads the path it checked. A symlink that stays inside the root still works.
- **A-2: the reviewer sees the real diff even when `.gitattributes` says `-diff`.** Before: a repository could mark `*.html -diff`, and the diff at the gate (and its hash) read `Binary files … differ`, hiding the edited lines. Now: every diff is made with `--text`. A normal repository's diff and hash are byte-identical to before.
- **A-3: one `act` no longer starts a model turn once it has spent the reserve checked before it.** Before: the entry point did not pass `maxUsdMicrosPerCall`, so an `act` that kept calling `read_file` could make several paid model turns after one budget check (in a test, 3 reserves over a 2-reserve cap). Now: the entry point passes `reserveUsdMicrosPerModelCall`, and once an act's turns have spent it, no further turn starts. The documented rule is unchanged: spend can exceed the cap only by one call's overshoot (CONTRACT section 5.1). An act cut short this way is recorded like an act that reaches its turn limit: as an ignored done claim that spends one attempt. With the reserve used in the real runs ($1.70, against at most about $0.03 for a whole act), it would have cut none of them short. Limits: one call can still overshoot, so this is not an absolute hard cap; only the entry point passes the limit, so code that builds the agent without it gets no per-act cap; and the tests' output is not yet saved. Status in [docs/09-audit-note.md](docs/09-audit-note.md): fixed as designed, with documented limitations.
- **A-4: the layout check no longer has a blind spot for whole-page rules.** Before: for a rule whose target is `html` or `body` (such as `html-has-lang`), the re-scanner masked that element's box, which covers the page's content, so a layout change inside the content was not counted. Only the area outside that box was compared: on the approval run's page the mask was 1280 × 247 (316,160 pixels) of the 1280 × 800 screenshot. A large blind spot, but not the whole page, and the ratio was not necessarily 0. Now: whole-page targets are not masked; element targets still are. Runs made before this fix, including the approval run `run_ece612c152a2`, had this blind spot for such a rule; their evidence is unchanged and says so ([docs/07-evidence.md](docs/07-evidence.md)).

## Known limitations

These are written down so a reader does not have to find them. The full list is in [docs/CONTRACT.md](docs/CONTRACT.md) sections 3.1 and 8.

- **Not browser isolation.** The scanner is an ordinary browser running a page's script. DNS rebinding, WebRTC and WebTransport are not handled, and public hosts are not restricted, so a page can send data it can read to any public host.
- **Navigation hosts are not checked for private addresses (review finding A-R01, open).** An allow-listed name whose DNS the site owner points at a private address is fetched from the machine running the scanner.
- **The content lint judges each replacement, not the resulting diff (A-R03, open).** It is defense in depth. A person reading the exact diff at the gate is the control.
- **The ledger keeps error text as it was thrown.** A `run_aborted` entry stores the error's message, clipped to 500 characters but not redacted: only the terminal line is. For a model API error that is the status, the provider's error text, the request id and the URL path, never a header or the API key; the three real API errors recorded on 2026-12-20 held nothing more. The ledger file is created with the default file mode, so on a shared machine other users may be able to read it.
- **The release of a blocked violation is not signed** ([docs/STEP-3.md](docs/STEP-3.md)).
- **A soft 404 that returns real markup is read as a page.** The gate's screenshots are the only check.
- **No claim of legal compliance**, no overlay, no auto-merge, no personal data. Automated checks see only part of accessibility; whether alt text is meaningful needs a person.

## Licence

My code and documents carry no licence file. Third-party licences are in [SOURCES.md](SOURCES.md).
