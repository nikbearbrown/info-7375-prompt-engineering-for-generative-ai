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

From this folder:

```bash
cd fall-2026/aravind-r/js4-plan-evidence-memory
```

```bash
node --test
```

Check the plan (acyclic and runnable are reported separately; exit 0 runnable, 3 acyclic but not runnable, 4 cyclic):

```bash
node src/plan-check.mjs --plan plan.json
```
