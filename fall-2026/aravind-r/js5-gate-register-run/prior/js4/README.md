# Job-Search Agent 4: the plan, the evidence, and the memory

INFO 7375, Chapters 10–12. The job seeker is the fictional persona **Maya Sehgal**. No real résumé is used anywhere.

## Starting point

JS4 is its own branch, `js4-plan-evidence-memory-aravind-r`, cut from `origin/main` (`83b18f3d`), so the branch diff contains JS4 only. The code below was copied in with `git show <commit>:<path>`, unchanged, in the first JS4 commit.

From my **JS2**, `fall-2026/aravind-r/js2-loop-tools-diff/` at `066ad25f` (tip of `js2-loop-tools-diff-aravind-r`):

| File | What it is |
|---|---|
| `src/policy.mjs` | the permission policy: GET-only allow-list of two hosts and path shapes, no redirects, no credential headers, request and wall-clock budgets, repeat rule |
| `src/providers/greenhouse.mjs`, `src/providers/lever.mjs` | listing fetch through the policy session, parse, duplicate-id rejection |
| `src/state.mjs` | JS2 seen-id state (canonical ids, `STATE_INTEGRITY`); kept as the baseline that `src/memory.mjs` replaces |
| `test/providers.test.mjs`, `test/state-regression.test.mjs` | their JS2 tests |

From my **JS3**, `fall-2026/aravind-r/js3-filter-tool-score/` at `e591b7ce` (tip of `js3-filter-tool-score-aravind-r`):

| File | What it is |
|---|---|
| `src/text.mjs` | HTML-entity decoding and plain-text normalization |
| `src/evidence.mjs` | verbatim-substring quote check |
| `src/normalize.mjs` | raw board response → `{id, board, title, location, department, text, url}` |
| `src/filter.mjs`, `src/spec.mjs`, `src/boilerplate.mjs`, `FILTER.md` | the scorer (filter v1.1.0-e) and its spec |
| `src/judge.mjs` | the one tool-less `claude -p` call |
| `persona/` | the fictional persona and its preferences |
| `testlib/helpers.mjs`, `test/evidence.test.mjs`, `test/filter.test.mjs`, `test/spec.test.mjs` | their JS3 tests (synthetic fixtures) |
| `.gitignore` | JS3's ignore list |

JS2's `policy.test.mjs` was not copied: it imports JS2's `loop.mjs` and reads `GATE.md`, neither of which is part of JS4. JS3's `normalize.test.mjs` was not copied: it reads the JS3 snapshot under `data/raw/`.

## Language and toolchain

| | Version |
|---|---|
| Language | JavaScript, ES modules (`.mjs`) |
| Runtime | Node.js v20.20.2 (my default `node` is v24, so I run `~/.nvm/versions/node/v20.20.2/bin/node`, or `nvm use 20` first) |
| Dependencies | none; Node built-ins only, no `package.json` |
| Tests | `node --test` |

## Commands

Run everything from this folder with Node 20:

```bash
cd fall-2026/aravind-r/js4-plan-evidence-memory
```

**Prerequisite: a `claude` on the PATH.** plan-check looks for the `claude` binary on the PATH only (`src/plan-check.mjs`, `onPath`). Without one, plan-check reports `binary_missing`: tests that expect `runnable: YES` fail, and every run is refused with exit 12. Claude Code installs `claude` in `~/.local/bin`:

```bash
export PATH="$HOME/.local/bin:$PATH"   # where Claude Code installs claude
```

Without Claude Code, a stub is enough, because the tests stub claude anyway:

```bash
mkdir -p /tmp/fakebin && printf '#!/bin/sh\nexit 1\n' > /tmp/fakebin/claude && chmod +x /tmp/fakebin/claude
```

```bash
PATH=/tmp/fakebin:$PATH node --test
```

`node` must be on the PATH too, because `plan.json` lists it as a binary for every step. Checked 2026-12-06, outputs in `evidence/tests/`:

| PATH holds only | Result | Output |
|---|---|---|
| an empty folder | 192 pass, 14 fail (`binary_missing`: node and claude) | `20261207T013458Z-suite-no-claude-on-path.txt` |
| the stub folder | 192 pass, 14 fail (`binary_missing`: node) | `20261207T013459Z-suite-stub-claude-only-path.txt` |
| node 20's folder | 192 pass, 14 fail (`binary_missing`: claude) | `20261207T013515Z-suite-node-only-path.txt` |
| the stub folder and node 20's folder | 206 pass | `20261207T013517Z-suite-stub-claude-and-node-path.txt` |

Run the tests: 206 tests, no network. The tests never call the real claude: every run inside a test is SIMULATED, with a stubbed network and a stubbed claude. They still need a `claude` on the PATH (above), because plan-check looks for it.

```bash
node --test
```

Check the plan. Acyclic and runnable are reported separately; the exit code is 0 runnable, 3 acyclic but not runnable, 4 cyclic.

```bash
node src/plan-check.mjs --plan plan.json
```

### Every run that produced evidence, and the command for it

Each run starts with preflight: plan-check must print `runnable: YES`, or the run is refused with exit 12. A run writes only to `evidence/runs/<UTC stamp>-<label>/` and `state/`. `state/` is not committed; each run saves `memory-before.json` and `memory-changes.json` in its own folder instead. A fresh clone therefore starts from empty memory, and re-running a command makes a **new** run with new results; it does not reproduce the old one.

| Run (`evidence/runs/`) | Kind | Command | Exit | Memory | Commit |
|---|---|---|---|---|---|
| `20261206T213438Z-phase2-checks-SEEDED-PLANTED` | offline checks: SEEDED raw data, PLANTED and CONSTRUCTED claims, PLANTED 42/99 summary | `node tools/run-checks.mjs` | 0 | none | `ba738071` |
| `20261206T214714Z-day1-SEEDED` | **SEEDED**: saved responses of 2026-11-10, no request, no claude | `node src/run.mjs --label day1 --seed 20261110T225032086Z-post-patch-2 --max-claude-calls 0` | 0 | v0 to v1 | `e2558d04` |
| `20261206T214729Z-day2-live` | **live**; all 6 claude calls failed on CLI authentication, rule fallback | `node src/run.mjs --label day2-live` | 0 (should have been 10, fixed in `b9cb34df`) | v1 to v2 | `083bbf9f` |
| `20261206T214834Z-stale-write-demo-SIMULATED` + `...-stale-write-SIMULATED-SEEDED` | **SIMULATED** second writer, SEEDED data, private memory file | `node tools/stale-write-demo.mjs` | 12 (STALE_WRITE) | private | `b3c6f0f7` |
| `20261206T220433Z-premortem-trigger-1-pre-fix` (+ watcher A and B folders) | **live**, two watcher processes, forced interleave, no claude | `node tools/interleave.mjs --tag premortem-trigger-1-pre-fix` | A 0, B 12 | v2 to v3 | `640a3fe8` |
| `20261206T220618Z-premortem-trigger-2-post-fix` (+ watcher A and B folders) | **live**, same interleave after the merge, no claude | `node tools/interleave.mjs --tag premortem-trigger-2-post-fix` | A 0, B 0 | v3 to v4 to v5 | `f458a054` |
| `20261206T220807Z-premortem-trigger-3-same-posting-SIMULATED` (+ 3 run folders) | **SIMULATED**: two writers on the same posting, stubbed network, private memory file | `node tools/same-posting-demo.mjs` | 0, 0, 0 | private | `fc9a5ff7` |
| `20261206T220931Z-injection-obedient-model-SIMULATED` | **SIMULATED**: hand-written "obedient model" claims through the checks, offline | `node check.mjs` in that folder | 0 | none | `da6db402` |
| `20261206T221652Z-day3-live` | **live**, claude worked (6 of 6) | `node src/run.mjs --label day3-live` | 0 | v5 to v6 | `895b11ec` |
| `20261206T222256Z-day3b-live-EVIDENCE-TARGETS` | **live**, targets selected before the run | `node tools/select-evidence-targets.mjs 20261206T221652Z-day3-live evidence/day3b-targets`, then `node src/run.mjs --label day3b-live --evidence-targets evidence/day3b-targets/targets.json` | 0 | v6 to v7 | `4c4ba0d1` |

Two more commands:
- `node tools/make-diff-md.mjs 20261206T214714Z-day1-SEEDED 20261206T214729Z-day2-live` regenerates `DIFF.md` from the saved run folders.
- `node src/verify/summary-trace.mjs --summary <run>/summary.json --trace <run>/trace.jsonl` re-checks any run's summary against its trace.

**Runner flags.**
- `--label` (required)
- `--seed <name>`: SEEDED; no request is sent
- `--max-claude-calls N`: can only lower budget.json
- `--board <id>`: a watcher; repeatable
- `--hold-before-commit <file>`: forced interleave
- `--evidence-targets <file>`: PLAN.md Revision 3

The claude calls use the local `claude` CLI, logged in. If it is not logged in, every call fails and the run falls back to the rule extractor, exiting 10.

## What ran, and what is seeded or simulated

- **Live:** day 2, day 3, day 3b, and both premortem triggers #1 and #2. They made requests to `boards-api.greenhouse.io` and `api.lever.co` only, GET only, within `budget.json`.
- **Live claude:** day 3 and day 3b only, 12 calls, all `ok` on `claude-opus-5-5`. In day 2 all 6 calls failed on authentication.
- **SEEDED:** day 1, the stale-write demo, and the Phase 2 check run. Seed data is in `data/seed/`: a JS2 run fetched 2026-11-10, sha256 in `SEED-MANIFEST.json`, plus 7 real JS3 Claude replies obtained 2026-11-25.
- **SIMULATED:** every test, the stale-write demo's second writer, premortem trigger #3, and the obedient-model check.
- **PLANTED or CONSTRUCTED:**
  - `test/fixtures/PLANTED-summary-99-vs-trace-42/`
  - `test/fixtures/phase2-claims.json`: claims written by Claude Code about real seeded postings
  - `test/fixtures/INJECTION-posting.json`

## Where things are

| | |
|---|---|
| The plan, with the review, the erratum and Revisions 1–3 | `PLAN.md`, `plan.json` (1.2.0), `budget.json`, `config/` |
| Edge predicates, plan-check, preflight | `src/edges.mjs`, `src/plan-check.mjs`, `src/preflight.mjs`; saved outputs in `evidence/plan-check/` |
| The tool evidence matrix | `EVIDENCE-MATRIX.md`, with updates 1–3 at the end |
| Checks | `src/verify/`: liveness, quote-grounding, pay, location/remote, summary-vs-trace, and an independent decoder |
| Versioned memory | `src/memory.mjs`; per-run `memory-before.json` and `memory-changes.json` |
| Two-day diff and fresh-is-not-true | `DIFF.md` |
| Stale write | `test/memory.test.mjs`, `test/run.test.mjs`, `evidence/runs/20261206T214834Z-stale-write-demo-SIMULATED/` |
| Two watchers, independence, premortem | `INDEPENDENCE.md`; `PREMORTEM.md` (committed `c8bdcb31`, before any trigger, with the results appended); `tools/interleave.mjs` |
| Injection | `test/injection.test.mjs`, `test/fixtures/INJECTION-posting.json`, `evidence/runs/20261206T220931Z-injection-obedient-model-SIMULATED/` |
| Red and green outputs for every code change | `evidence/tests/` |
| What Claude contributed | `SOURCES.md` |
| Sign-off, driver's seat, frictional log (drafted by Claude in a claude.ai chat, edited and signed by Aravind; see `SOURCES.md`) | `SIGNOFF.md`, `FRICTIONAL.md` |
| By-hand checks (run by Aravind), with the 404 screenshot | `evidence/manual/` |
| Prompts: every prompt Aravind sent to Claude Code, and the review prompt as the subagent received it | `evidence/prompts/`, `evidence/review/20261206-review-prompt.md` |
| Memory versions v1–v7 (version, run, time, hashes, posting counts) and a copy of v7 | `evidence/state-versions-manifest.json`, `evidence/state-versions/v7.json` |
