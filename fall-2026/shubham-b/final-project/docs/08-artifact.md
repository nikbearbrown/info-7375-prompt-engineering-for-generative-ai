# 08 · Artifact

> **State: drafted by Claude Code on 2026-12-18.** The artifact is the working system in this folder. It is a TypeScript codebase with three command-line entry points (`a11yproof` and `gate` have npm scripts; `release` runs with `npx tsx`) and a test suite. It is not published as a package and not a deployed service. The saved type-check and default-suite outputs ([evidence manifest](evidence/MANIFEST.md)) come from runs made before the final scanner redirect fix, so they do not verify the code as submitted. No run from a clean copy of this folder is saved, so none is claimed, and no stranger run has happened ([STRANGER-RUN.md](../STRANGER-RUN.md)).

## What it is

TypeScript. `package.json` declares Node 22.12 or later (`engines`); every recorded run used Node 24.22.3, and Node 22 was not tried. 48 source files under `src/`. 36 test files under `test/`: 27 in the default suite and 9 opt-in adapter files in `test/adapters/` (plus 7 helper files). Entry points under `src/cli/`: `a11yproof` (a run), `gate` (the human gate: key generation, the review page, revocation) and `release` (lift the block on a violation).

## Run it

From the folder that holds `package.json`:

```bash
npm ci
```

```bash
npm run typecheck
```

```bash
npm test
```

Expected: the type check prints nothing after `tsc --noEmit`; the suite ends with `Test Files  28 passed` and `Tests  1107 passed` (the counts in the latest saved run, [evidence/final-verification-2026-12-20/](evidence/final-verification-2026-12-20/), and in the earlier [evidence/cli-fix-verification-2026-12-20/](evidence/cli-fix-verification-2026-12-20/)).

Opt-in adapter tests (11 files in `test/adapters/`: the git sandbox and publisher, the file ledger, key files, the gate end to end, the review gate driven by a real browser, the entry point's exit with the browser running, the Claude adapter on a stub client, and browser tests against servers on 127.0.0.1). Without `A11YPROOF_ADAPTER_BROWSER=1` the browser tests are skipped; with it they drive a real Chromium, which is installed first:

```bash
npx playwright install chromium
```

```bash
A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters
```

Expected with `A11YPROOF_ADAPTER_BROWSER=1`: `Test Files  11 passed` and `Tests  96 passed` (the counts in the latest saved run, [evidence/final-verification-2026-12-20/](evidence/final-verification-2026-12-20/), and in the earlier [evidence/cli-fix-verification-2026-12-20/](evidence/cli-fix-verification-2026-12-20/)).

## What you can and cannot run

- **Can:** the whole test suite; the check-only mode of the entry point (reads a run configuration, prints the plan and which environment variables are set, makes no network call, spends nothing): `npm run a11yproof -- --config run.json` (the configuration format is in [STEP-3.md](STEP-3.md)); the gate locally with a throwaway key ([STEP-3.md](STEP-3.md)); the release command against a ledger file (`npx tsx src/cli/release.ts --ledger .a11yproof/ledger.jsonl --repo owner/name --proposal <proposal id> --by "Your Name" --reason "<why>"`; see [STEP-3.md](STEP-3.md)).
- **Cannot, without your own setup:** a real run (`--run`). It needs a GitHub App installed on a target repository, a gate signing key, an Anthropic API key and a target, plus a running gate service (`npm run gate -- serve …`, see [STEP-3.md](STEP-3.md)) and five environment variables: `A11YPROOF_GATE_SUBMIT_TOKEN`, `A11YPROOF_GITHUB_APP_ID`, `A11YPROOF_GITHUB_INSTALLATION_ID`, `A11YPROOF_GITHUB_APP_KEY_FILE` and `ANTHROPIC_API_KEY` (the entry point refuses `--run` if one is missing). The code refuses to start without a repository, an allow-list and both budget caps.
- **Real runs made by the author:** five with model output, on 2026-12-20, plus one attempt that made no model call. Each used `claude-opus-5-5` against synthetic pages served on 127.0.0.1 from a private throwaway repository. Their evidence is kept outside this folder and summarized in [07-evidence.md](07-evidence.md).
  - **Three PF-04 runs** ([the last of them](07-evidence.md#the-final-real-model-pf-04-run-2026-12-20-after-adr-0022-and-the-entry-point-fixes), `run_d9d4a5203e48`, used the code in this folder). In the last one the model declined both attempts at the logo's alt text, the run stopped as `refusal / nothing_eligible`, and no proposal reached the gate. It cost 0.0677 USD. It was not a remediation and not a test of the gate.
  - **Two human-gate runs** ([summary](07-evidence.md#the-human-gate-experiments-2026-12-20-one-refusal-one-approval)), on the same code: their `git diff -- src test` checksum equals the one in [evidence/cli-fix-verification-2026-12-20/](evidence/cli-fix-verification-2026-12-20/). Each was offered one violation on its own page, and in each the model proposed a one-line fix that the re-scan verified.
    - **Refusal** (`run_b916442092dd`): the author refused the `label` fix on `newsletter.html` at the gate. The refusal was signed and recorded, and the run stopped as `refusal / human_refused`. Nothing was pushed and no pull request was opened. 0.031 USD (5,680 input and 418 output tokens). Exit status 0.
    - **Approval** (`run_ece612c152a2`): the author approved the `html-has-lang` fix on `opening-hours.html` (`<html>` → `<html lang="en">`). The approval was signed and bound to the diff hash. The GitHub App then opened pull request #1 in `bagwe-shubham1727/a11yproof-throwaway-test`, from `a11yproof/run_ece612c152a2` into the fixture branch `fixture-gate-2026-12-20`, not `main`. The pull request is open and unmerged, and `main` is still at `a6549fd`. The run stopped as `clean_rescan`. 0.028 USD (5,238 input and 350 output tokens). Exit status 0.
  - **One failed attempt** (`run_26358a6d2db1`), before the approval run: the fixture server and the gate had stopped, so every scan failed and the run stopped on the step budget. No model call, no cost, nothing pushed. It is an infrastructure failure, not a model result.
  - These are single runs on synthetic pages with deliberately simple fixes. They show that the gate, the signature check and the pull request path work end to end once each. They are not a success rate, and they are not evidence of readiness for real repositories.

## Toolchain recorded for the runs

macOS on arm64, Node 24.22.3, npm 11.19.1, TypeScript 5.9.3, Vitest 5.1.2, Playwright with Chromium headless shell 153 (the opt-in tests only; the version is read from the installed `playwright` package's `browsers.json`, revision 1243 = 153.0.8010.12, and no saved run records the browser version), git. The dependency list and licences are in [SOURCES.md](../SOURCES.md). Windows and Linux were not tried.

## Where things are

| Path | What |
|---|---|
| `src/loop.ts`, `src/budget.ts`, `src/stop.ts`, `src/verify.ts` | the loop, the budget, the stop reasons, the fix judge |
| `src/policy.ts`, `src/content-lint.ts`, `src/adapters/network-policy.ts` | the permission policy and its helpers |
| `src/ledger.ts`, `src/release.ts`, `src/adapters/file-ledger.ts` | memory |
| `src/approval.ts`, `src/gate/`, `src/adapters/gate-server.ts`, `src/adapters/key-files.ts` | the human gate and keys |
| `src/github/`, `src/adapters/git-publisher.ts`, `src/adapters/github-app.ts` | the PR opener |
| `src/adapters/playwright-*.ts`, `git-sandbox.ts`, `claude-agent.ts` | scanner, re-scanner, editor, model adapter |
| `src/adapters/page-content.ts` | decides whether a scanned page is worth scanning (a blank or error page must not read as a clean scan) |
| `src/run.ts`, `src/adapters/compose.ts`, `src/cli/` | one run end to end (config check, one run id, sandbox, loop), the real adapters assembled into the run's ports, and the three entry points |
| `test/` | the contract tests, the policy and loop tests, and `test/adapters/` (opt-in) |
| `eval/manifest.json` | the evaluation plan (nine planted failures; the pages are not built) |
