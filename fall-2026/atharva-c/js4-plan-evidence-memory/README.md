# Job-Search Agent 4: The Plan, the Evidence, and the Memory

This agent monitors three public job boards. Before acting, it checks a committed execution plan (`PLAN.md` and `plan.json`), verifies every claim it uses against the raw source data (`EVIDENCE_MATRIX.md`), and persists postings across days in versioned memory with source provenance and compare-and-swap conflict rejection (`MEMORY.md`). Two workers share a single notes store, and a predicted lost-update failure was intentionally triggered and verified (`WORKERS.md`, `PREMORTEM.md`).

- **Persona & scope:** Uses the fictional new-grad software engineer persona Sam Rivera (`examples/persona.example.json`). No personal résumé, contacts, or tracker data is stored in this repository.
- **Action boundary:** The agent never applies, sends messages, or logs in. Network access is `GET`-only to two allow-listed hosts (`boards-api.greenhouse.io` and `api.lever.co`), enforced by `agent/policy.py`.

## Starting Point

Built from my Job-Search Agent 3 (`../js3-filter-tool-score/`):
- **Copied unchanged:** `agent/loop.py`, `postings.py`, `filter.py` (rules v1.2), `skills.py`, `examples/persona.example.json`, `boards.json`, and my 90 hand labels (`labels/`).
- **Modified:** `agent/policy.py` (permits writes to `state/` and `notes/`; protects `PLAN.md` and `plan.json`, writable only with `--approve`) and `budget.json` (four new liveness/Claude keys, accepted in `REVIEW.md`).
- **Seed data:** Saved Nov 23 board responses from JS3 (`seed/run-20261123-185425Z`). No code from the Reallocation Engine or Lectern projects was used (`SOURCES.md`).

## Toolchain

- **Runtime:** Python 3.12.7, standard library only (zero third-party dependencies).
- **Tests:** `unittest`, run on macOS (Darwin 27.2).
- **Optional CLI:** `claude` CLI 2.1.283 for one budgeted summary-writer call (failed on expired OAuth session during the run; skipped rather than retried).

## Commands

Run all commands from inside `fall-2026/atharva-c/js4-plan-evidence-memory` (running from the repository root fails with module path errors):

```bash
python3 -m unittest discover -s tests -t .
python3 -m agent.plan_check
python3 -m agent.run --replay seed/run-20261123-185425Z
python3 -m agent.run
python3 -m agent.run --replay out/run-20261130-044309Z --as-of-version 1
python3 -m agent.verify out/run-20261130-044309Z
python3 -m agent.verify out/run-20261130-044309Z --plant 'count:new=99'
python3 -m agent.memdiff state/history/seen-v0001.json state/history/seen-v0002.json
python3 -m agent.premortem
python3 -m agent.independence
python3 -m agent.paytiers out/run-20261130-044309Z
python3 -m agent.verify out/run-20261130-044309Z --strict-pay
```

What each does, in order: all 62 tests; plan check (acyclic and executable); Day 1 **seeded** replay (no network); Day 2 **live** (3 board GETs + up to 20 liveness GETs); the deliberate stale write; re-checking every Day 2 claim; a planted error (`WITHHELD`); the two-day memory diff; the premortem trigger plus the injection case; worker independence against my labels; the v1.3 pay-tier before/after on the saved Day 2 files (no network, no memory write); the original Day 2 claims under the v1.3 tier check (`WITHHELD`, 111/123).

**Re-running changes state.** `agent.run` writes new memory and notes versions. To reproduce from scratch, check out the commit, delete `state/`, `notes/` and `out/`, then run Day 1 and Day 2. Day 2 is live, so its numbers will differ from mine.

## Committed Runs

| Time (UTC, Nov 30) | Run / Step | Outcome |
|---|---|---|
| `04:33` | Subagent review of `PLAN.md` v1.0 | 13 findings checked against code; plan updated to `v1.1` (`REVIEW.md`) |
| `04:42:16` | Day 1, seeded replay | 400 postings, 116 claims verified, memory `v1`, notes `v1`–`v2` |
| `04:42:54` | Premortem trigger | Lost update reproduced with version check off; rejected and rebuilt with it on; injection stored as data |
| `04:43:09` | Day 2, live | 399 postings, 22 new, 23 unlisted, 20 liveness `GET`s (15 live, 5 `404`), 123 claims verified, memory `v2`, notes `v3`–`v4` |
| `04:43:42` | Stale-write rerun (from `v1`) | Memory write rejected (`state/rejections.jsonl`); made 20 unplanned live liveness `GET`s (subsequently fixed) |
| `04:44`–`04:45` | 5 planted errors + 1 known gap | All 5 planted errors caught (`WITHHELD`); sponsorship quote-misreading gap passes as documented |
| `04:45:31` | Claude summary-writer (1 budgeted call) | Failed (`OAuth session expired`); skipped per budget policy |
| later Nov 30 | v1.3 pay-tier fix (after my hand check), rebuilt on saved Day 2 | v1.2: 12/16 pay claims miss tiers; v1.3: 0/16 (`out/run-20261130-044309Z/v1.3-pay-tiers/`) |

## Requirement Map

| Requirement | Location |
|---|---|
| Pre-run plan & review | `PLAN.md` (`v1.0` `3586d97` → `v1.1` `8f69606` → `v1.2`), `plan.json`, `REVIEW.md`, `review/claude-review-2026-11-29.md` |
| Acyclic & executable plan check | `agent/plan_check.py` (10 steps, 27 derived edges) |
| Edge preconditions & postconditions | `agent/edges.py`; `PLAN.md` v1.1 ("Evidence on every edge") |
| Counterexample that revised the plan | `PLAN.md` v1.1 (failed board scoped per `ok` board instead of marked gone); `tests/test_run.py::test_day2_failed_board_is_not_gone` |
| Tool evidence matrix & verification | `EVIDENCE_MATRIX.md`, `agent/verify.py`, `out/run-20261130-044309Z/{verify.json, planted-*/}`, `out/gap-sponsorship-misreading.txt` |
| Versioned memory, stale-write rejection & diff | `MEMORY.md`, `agent/memory.py`, `state/`, `out/two-day-diff.md` |
| Two workers, independence, premortem & injection | `WORKERS.md`, `PREMORTEM.md`, `out/premortem/result.json`, `out/independence.txt` |
| Sign-off & driver's seat boundaries | `SIGNOFF.md` |
| Sources & engineering friction log | `SOURCES.md`, `FRICTIONAL.md` |
| Local commit hashes cited in the docs → commits on this branch | `COMMIT_MAP.md` |

## Directory Layout

- `agent/` — Core agent, planner, verifier, memory, and worker modules
- `tests/` — 62 `unittest` tests
- `seed/` — Saved Nov 23 board responses from JS3
- `state/` — Current memory, version history (`state/history/`), and stale-write rejections (`state/rejections.jsonl`)
- `notes/` — Shared worker notes and version history
- `out/<run>/` — Per-run artifacts, verification reports, and planted-error outputs
- `labels/` — 90 hand-labeled postings from JS3
- `review/` — Verbatim subagent review report and prompt
