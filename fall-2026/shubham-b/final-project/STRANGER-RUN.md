# Stranger run

> **Status: one independent stranger run, recorded below. It was agent-driven.** An AI coding agent (Claude Code, `claude-opus-5-5`) typed the commands on the reviewer's machine. The reviewer operated it and made every permission decision: the Chromium download, the change of git binary, the live-model plan and its cost, and the approval at the gate. Nobody typed the commands one by one by hand. The reviewer did not help build A11yProof.
>
> **Source.** The reviewer's report, `STRANGER-RUN-OBSERVATIONS.md`, was received by me on 2026-12-20 (34,946 bytes, SHA-256 `4f6f41ffd5a4c04cfcb7877353e256cde54e717a86e430432aea28dc2df35379`). It is kept by me outside this repository and is not part of the submission. This file summarises it and keeps the reviewer's observations apart from my responses. Some early passages of the report were written before the live run and say that no real-model result is claimed. Later sections record the run, and this file follows that final state.

## Who, when, where

| Item | Value (from the report) |
|---|---|
| Reviewer | **Omkar Salian** (GitHub `O7580`), named with the reviewer's consent. Did not help build the project |
| How | agent-driven: Claude Code (`claude-opus-5-5`) on the reviewer's machine, operated by the reviewer |
| Date | 2026-12-20, about 16:18 to 16:48 EST |
| Machine | macOS 15.8.1 (24H32), Apple Silicon (arm64). Node.js 22.16.0, npm 10.9.2. Git on PATH: **2.15.0** (`/usr/local/bin/git`); Apple Git 2.39.5 also installed at `/usr/bin/git` |
| Repository | `https://github.com/bagwe-shubham1727/A11yProof.git`, cloned anonymously (public) |
| Commit tested | **`9a3fad2dcb9d3579e2d732891cd4c9ce2c0412e6`** on `main`, clean working tree after the clone and after every phase |
| Not tested | the course repository's copy. The reviewer looked for the course commit `d6b5eedd` in the personal repository and did not find it, which is expected: it exists only in the course repository. The two hold the same files under different commit hashes |

"Fresh clone" here means a new clone on the reviewer's own machine. It was not a freshly installed machine: `npm ci` probably used the local npm cache, and an older Playwright browser (chromium-1234, not usable) was already cached.

## What was run, and what happened

### Install and default checks (executed independently, as found)

| Command | Exit | Result |
|---|---|---|
| `npm ci` | 0 | 58 packages, 0 vulnerabilities, no warnings |
| `npm run typecheck` | 0 | no errors |
| `npm test` | 0 | **28 files, 1107 tests passed**, 0 failed, 0 skipped. The same counts as the README |
| `npm run test:step1` | 0 | 1107 passed, "All tests are green." |
| `npx playwright install chromium` | 0 | downloaded Chromium and the headless shell (build 1243): **about 554 MB on disk**, not the "about 100 MB" the README said |

### Adapter tests: the git version problem

| Run | Git | Exit | Passed | Failed | Skipped |
|---|---|---|---|---|---|
| `npm run test:adapters` (no browser flag) | **2.15.0**, as found | 1 | 30 | **17** | 49 |
| `A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters` | **2.15.0**, as found | 1 | 69 | **27** | 0 |
| same, with `PATH="/usr/bin:$PATH"` (**a disclosed change of git binary**, approved by the reviewer; no file changed) | **2.39.5** | 0 | **96** (11 of 11 files) | 0 | 0 |

Every failure in both runs (17, and 27 with the browser flag) failed in test setup with `git init --quiet -b main` → `error: unknown switch 'b'`, from `test/adapters/helpers.ts`. None came from application logic. `git init -b` needs git 2.28 or later, and no git version was documented. Only the third row reproduces the README's 11 files and 96 tests, and only with the newer git.

**Note by Claude Code (code inspection, not a test):** the production code's git commands (`clone --branch`, `checkout -b`, `-c` settings) are older forms. The requirement comes from the test helper. The production code has not been run with git 2.15 by anyone.

### Check-only mode and the gate tools (executed independently)

- `gate keygen` and `gate keys` worked. The private key file was created with mode `0600` and not printed.
- The check-only CLI printed the plan and "Check only. Nothing was scanned, no model was called, nothing was pushed." Each of these refused to start with a precise message: a config without `allowList`, a target outside the allow-list (`URL_NOT_ALLOW_LISTED`), a missing dollar cap, `--run` without the five environment variables, and no `--config`.
- `gate serve` listened on `127.0.0.1` only. A request without the token got 401, the sign-in link got 200, and a submit with a wrong bearer token got 401.

### Real-model run (executed by the reviewer, on the reviewer's own repository)

The reviewer chose to set this up. It needed about 30 minutes:
- a new repository on the reviewer's account, `O7580/a11yproof-stranger-test`, with one synthetic page that has exactly one violation (`html-has-lang`);
- a ruleset on `main` with no bypass actors, which required making that repository public (see the blockers);
- the reviewer's own GitHub App, created in the browser and installed only on that repository;
- a local server on `127.0.0.1:8765`, and a run config with a 1.00 USD cap, 3 steps and 2 attempts per violation.

None of it touched the A11yProof repositories.

| Attempt | Run id | What happened | Model output | Cost |
|---|---|---|---|---|
| 1 | none | the five variables were not exported in the agent's shell, so the CLI refused to run. No network | none | 0 |
| 2 | `run_8835bd08f35b` | a real Chromium scan found the one violation. The first model request was rejected with `401 Invalid bearer token`, a bad credential in the reviewer's shell. The ledger recorded `run_aborted` (ADR-0017), nothing was charged, the browser was closed and nothing was pushed. The CLI ended with an **uncaught Node stack trace**, not its one-line summary | none | 0 |
| 3 | **`run_a135aa85d2e4`** | the full loop, described below | yes | **0.029 USD** (29,176 micro-USD in the ledger, at `pricing.ts` prices; the billed amount was not checked) |

**Attempt 3, step by step** (from the reviewer's ledger, 2026-12-20 21:47:25 to 21:47:57 UTC):

- **Accessibility scanning:** real Chromium with axe-core found 1 violation, `html-has-lang`.
- **Remediation:** the model (`claude-opus-5-5`, effort medium) chose it and proposed `<html>` → `<html lang="en">`. The change was committed to a sandbox branch (`22e5de0`).
- **Re-scan verification:** the re-scan found 0 violations, and `fix_verified` passed with no new violations.
- **Human approval:** the reviewer approved in the browser, about 19 s after the gate request. Approver id `O7580` is the gate's `--approver` handle, not a browser-proven identity. The agent did not click Approve.
- **GitHub App and pull request:** the reviewer's App opened **PR #1 in `O7580/a11yproof-stranger-test`**, from `a11yproof/run_a135aa85d2e4` into `main`. It is **open and unmerged**, with no auto-merge and a review required by the ruleset. `main` stayed at `91b3c8e`.
- **CLI:** printed "stopped because the re-scan is clean [clean_rescan], gate approved, 1 verified fix(es)" and the pull request URL. No process or browser was left running.

**Independent checks by the reviewer's agent, not by A11yProof's code:**
- The SHA-256 of the sandbox diff equals the hash at the gate, in `pr_opened`, and of the diff GitHub serves for the pull request (`81bf3b41…78ca02cf`).
- The Ed25519 signature verified with Node's `crypto.verify`. It failed when the decision was changed to `refuse`, and failed when one hash character was changed.
- To re-check the signature, three signed fields had to be rebuilt from documented defaults, because the ledger's `human_decision` entry does not store them: `expiresAt`, `headBranch` and `baseBranch`.

**What this run does and does not show:** one model, one synthetic page, one planted violation. As in my runs, "the model chose the intended violation" is true by construction. No refusal and no deferral were tried. The permission policy was not tested by a real model. It is not evidence of quality on real sites.

## Usability observations (the reviewer's)

1. **Clear:** the README's purpose, the "Where the five agentic parts live" table, the permission model (`docs/03-action-surface-map.md`), and the check-only refusals with their exact messages.
2. **Easy:** `npm ci`, `npm run typecheck` and `npm test` worked as written and reproduced 1107 tests.
3. **Contradictory:** at `9a3fad2` the README said no real model, GitHub App or pull request had run, while `docs/07-evidence.md` recorded five real-model runs and a pull request. It also said both "96 tests passed" and "no output of this suite is retained" for the opt-in suite.
4. **Missing:** no git version requirement.
5. **Wrong:** the Chromium size.
6. **Heavy:** a live run needs a GitHub App, an installation, a protected base branch, an owner-only `.pem`, a gate, five variables in one shell, and a target site that the docs do not describe.
7. **Understandable on paper, but many parts:** the approval process needs two terminals, a key directory, an exported submit token, a sign-in link and a running agent.
8. **Absent:** a bundled local fixture or a scripted-model walkthrough that reaches the approval page without GitHub or an API key.
9. **Undocumented:** the CLI flags `--model`, `--source`, `--sandbox-root`, `--artifacts`, `--ledger` and `--gate-url`. Also `docs/STEP-3.md` says `npm install` where the README says `npm ci`, and four `[AUTHOR]` placeholders were visible.

## Blockers, separated from minor issues

**Blockers (each stopped a step):**
- **Git older than 2.28:** 17 and 27 adapter-test failures. Resolved only by switching to git 2.39.5, a disclosed change.
- **Live run setup:** no target site, App, repository or local server was documented, and two attempts failed on shell setup (variables not exported; a bad key). Resolved by the reviewer's own setup.
- **Branch protection on a private repository:** GitHub refused the ruleset with HTTP 403 ("Upgrade to GitHub Pro or make this repository public"), and `docs/STEP-3.md` does not say so. Resolved by making the reviewer's repository public.

**Not blockers:**
- the Chromium download size;
- the README contradictions;
- the undocumented CLI flags;
- `npm install` versus `npm ci`;
- the stack trace on a bad credential;
- the ledger not storing every signed field;
- the commit the reviewer was told to look for (`d6b5eedd`) not being in the personal repository.

## The reviewer's suggested improvements (summarised)

Reconcile the README with the evidence; state git ≥ 2.28; correct the Chromium size; fill the `[AUTHOR]` placeholders; fix the contradictory sentence; say which commit is authoritative; add a "try it locally" walkthrough with a bundled page and, if possible, a scripted-model demo; add a live-run checklist (target page, serving it on 127.0.0.1, `protectedBranches`, a trial `maxLayoutDiffRatio`, the cost, and that an approval pushes a branch and opens a pull request); list the CLI flags and model ids; use `npm ci` throughout; note that rulesets need a public repository or a paid plan; say that all five variables must be exported in the agent's shell and that the gate prints a new token on each restart; print a one-line summary instead of a stack trace when the API rejects the credential; record `expiresAt`, `headBranch` and `baseBranch` in the ledger's `human_decision`.

## Changes made following the stranger run (2026-12-20, in the working tree; not yet committed when this was written)

The changes documented below were implemented by Claude Code following my review of the stranger-run results and my direction on the required corrections.

- **README, before the report arrived** (found independently the same day): the "What ran, and what did not" table, the status paragraph, and the contradictory opt-in suite sentence were rewritten to match `docs/07-evidence.md`. The reviewer saw the old text at `9a3fad2`.
- **README, after the report:**
  - added the git requirement (2.28 or later, for the adapter tests);
  - corrected the Chromium size;
  - said which commit is the submission reference;
  - recorded this run in the status and "What ran" sections.
- **Other documents:** `docs/07-evidence.md` no longer says there was no stranger run, and `SOURCES.md` discloses that the reviewer's agent was Claude Code.
- **Code, later the same day (R3), with my approval:** two of the reviewer's findings were fixed. A run that throws, such as a rejected credential, now ends in one `run failed: …` line and exit status 1 instead of a stack trace. New `human_decision` entries also record `expiresAt`, `headBranch` and `baseBranch`. The reviewer's results above were measured before these fixes and are unchanged; the reviewer has not re-run the project since.

## Unresolved

- **Code:** the two R3 fixes above are the only code changes made for this run (the submission rule for the final day: no new features). These stay open:
  - no pre-flight credential check;
  - no bundled fixture or scripted-model demo;
  - a failure while the entry point is still setting up, before the run starts, still ends in a stack trace;
  - `human_decision` entries written before R3 still lack the three fields.
- **Not yet documented:**
  - the CLI flags;
  - a live-run checklist;
  - the ruleset limit on private repositories;
  - `npm install` in `docs/STEP-3.md`;
  - "export all five variables in the agent's shell".
- **Not tried by the reviewer:**
  - a refusal or a deferral at the gate;
  - a direct push to `main` as the App, which STEP-3 step 11 asks for.
- **Never tried in this or any run:** the production code with git older than 2.28.
- **The reviewer's PR #1** in `O7580/a11yproof-stranger-test` is open and is the reviewer's to close.
