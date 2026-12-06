# SOURCES

## Who wrote what

**Claude Code** (desktop app, model Claude Opus 5.5, 2026-12-06) wrote almost all of the new JS4 code, tests, tools and documents, working from my prompts. I set the rules, made the decisions, reviewed the plan and the premortem before anything ran, and wrote my own verification text. The details by phase are below. Commit hashes are on branch `js4-plan-evidence-memory-aravind-r`.

**Code reused from my earlier assignments**, copied unchanged in `b38d0969` (the tables are in README.md):
- JS2, `066ad25f`: the policy, the providers and the state module.
- JS3, `e591b7ce`: the normalizer, the filter and FILTER.md, the text and evidence helpers, `judge.mjs`, the persona, and their tests.

`src/policy.mjs` and `src/judge.mjs` were changed later in JS4 (fixes 4a, 4d and 4f, below).

## Phase 1: the plan

| File | Contributor |
|---|---|
| `PLAN.md` §1–7, `plan.json` 1.0.0 (`36d2d776`), `budget.json`, `config/permissions.json`, `config/boards.json` | Claude Code drafted them. The budget values and the permissions are mine to change; the agent never writes them |
| `src/plan-check.mjs`, `src/edges.mjs`, `src/canonical.mjs`, and their tests | Claude Code |
| `evidence/review/20261206-claude-subagent-review.md` | a Claude subagent, given my review prompt, returned that review. It is saved unedited |
| PLAN.md Review section: my verification of counterexample #1, and my notes on #2 and #3 | **me**, verbatim. The erratum (line 111 should be 112) is my correction, worded by Claude Code |
| The decisions in the Review: which fixes now, #7 and #8 deferred, #9 and #10 not fixed | **me** |
| Revisions 1 and 2, fixes 4a–4h, preflight (`213c4f63` to `b820245e`) | Claude Code implemented them, test-first, to my instructions |

## Phase 2: the evidence matrix and checks

| File | Contributor |
|---|---|
| `src/verify/*.mjs` (source decoder, quote, pay, location, claims, liveness, summary-trace) and their tests | Claude Code |
| `test/fixtures/phase2-claims.json` (CONSTRUCTED, PLANTED and FALSE-FRIEND claims about real seeded postings) | Claude Code |
| `test/fixtures/PLANTED-summary-99-vs-trace-42/` | Claude Code, from the 42/99 error the assignment specified |
| `tools/run-checks.mjs`, `EVIDENCE-MATRIX.md` and its updates 1–3 | Claude Code |
| `data/seed/js3-claude-replies/` | real Claude replies from claude.ai (model shown as Claude Opus 5.5), obtained 2026-11-25 in JS3, which I pasted in then |

## Phase 3: memory, runner, two days

| File | Contributor |
|---|---|
| `src/memory.mjs`, `src/run.mjs`, `src/config.mjs`, `src/fetch-listing.mjs`, `src/diff.mjs`, `src/extract.mjs`, `src/summarize.mjs`, `src/report.mjs`, `src/preflight.mjs`, `prompts/extract.v1.md`, and their tests | Claude Code |
| `tools/stale-write-demo.mjs`, `tools/make-diff-md.mjs`, `DIFF.md` (generated) | Claude Code |
| The live data in `evidence/runs/*-live*` | the public Greenhouse (Stripe) and Lever (Spotify) APIs, fetched by the runner on 2026-12-06 |
| The model claims in `claude-calls.json` and `claims.json` (day 3, day 3b) | `claude -p` (`claude-opus-5-5`), tool-less, called by the runner on 2026-12-06 |

## Phase 4: two watchers, premortem, injection

| File | Contributor |
|---|---|
| `INDEPENDENCE.md`, `PREMORTEM.md` (the predictions, the trigger #3 plan, the appended results) | Claude Code wrote them. **I reviewed and approved** the premortem commit `c8bdcb31` before any trigger, and set the order: trigger #1 pre-fix, the merge, trigger #2, the same-posting trigger, injection |
| `tools/interleave.mjs`, `tools/same-posting-demo.mjs`, the watcher options, the merge in `src/run.mjs`, and their tests | Claude Code |
| `test/injection.test.mjs`, `test/fixtures/INJECTION-posting.json` | Claude Code. The injected sentence is the one the assignment gave |
| `evidence/runs/20261206T220931Z-injection-obedient-model-SIMULATED/check.mjs` (the "obedient model" claims) | Claude Code. No model was called |
| PLAN.md Revision 3, `tools/select-evidence-targets.mjs`, `evidence/day3b-targets/` (scan, targets, prediction), `--evidence-targets` | Claude Code, under **my** conditions: a deterministic rule and a prediction committed before the run, one run, no widening of the pattern |

## Phase 5

`README.md` and this file were written by Claude Code. SIGNOFF.md, the driver's-seat table and FRICTIONAL.md are mine, not Claude's.

## Outside sources

- Greenhouse Job Board API (`boards-api.greenhouse.io/v1/boards/{token}/jobs`) and Lever Postings API (`api.lever.co/v0/postings/{token}`): public, read-only, GET only.
- Node.js v20.20.2 built-ins. No third-party packages.
- Course text: INFO 7375, Chapters 10–12, and the JS4 assignment.
