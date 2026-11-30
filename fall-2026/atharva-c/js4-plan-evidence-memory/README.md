# Job-Search Agent 4: The Plan, the Evidence, and the Memory

*Drafted by Claude (Opus 5.5) on 2026-11-30. I (Atharva) review it and rewrite it in my own words before submitting.*

The agent watches three public job boards. It plans the run before acting (`PLAN.md`, reviewed and revised before any run), checks each claim it would rely on against the source (`EVIDENCE_MATRIX.md`), and remembers postings across two days in versioned memory that rejects stale writes and labels where every fact came from (`MEMORY.md`). Two workers share one notes file, and a predicted failure was triggered on purpose (`WORKERS.md`, `PREMORTEM.md`).

**Persona:** Sam Rivera, a fictional new-grad software engineer (`examples/persona.example.json`). No real résumé, contacts or tracker is stored here. The agent never applies, emails, messages or logs in. Network access is GET only, to two allow-listed hosts (`boards-api.greenhouse.io`, `api.lever.co`), and every request goes through `agent/policy.py`.

## Starting point

My **Job-Search Agent 3** (`../js3-filter-tool-score/`). Copied unchanged: `agent/loop.py`, `postings.py`, `filter.py` (rules v1.2), `skills.py`, the persona, `boards.json`, and my 90 hand labels (`labels/`). Changed: `agent/policy.py` (writes allowed in `state/` and `notes/`; PLAN.md and plan.json protected). Seed data: JS3's saved Nov 23 responses (`seed/run-20261123-185425Z`). I did not use the Reallocation Engine or Lectern code (`SOURCES.md`).

## Language and toolchain

- Python **3.12.7**, standard library only (no third-party packages).
- Tests: `unittest`. Tested on macOS (Darwin 27.2).
- Optional: the `claude` CLI 2.1.283, for one budgeted summary-writer call. It failed to authenticate, see below.

## Commands (run from this folder)

```bash
python3 -m unittest discover -s tests -t .
```

```bash
python3 -m agent.plan_check
```

```bash
python3 -m agent.run --replay seed/run-20261123-185425Z
```

```bash
python3 -m agent.run
```

```bash
python3 -m agent.run --replay out/run-20261130-044309Z --as-of-version 1
```

```bash
python3 -m agent.verify out/run-20261130-044309Z
```

```bash
python3 -m agent.verify out/run-20261130-044309Z --plant 'count:new=99'
```

```bash
python3 -m agent.memdiff state/history/seen-v0001.json state/history/seen-v0002.json
```

```bash
python3 -m agent.premortem
```

```bash
python3 -m agent.independence
```

What each does, in order: all 50 tests; plan check (acyclic and executable); Day 1 **seeded** replay (no network); Day 2 **live** (3 board GETs + up to 20 liveness GETs); the deliberate stale write; re-checking every Day 2 claim; a planted error (`WITHHELD`); the two-day memory diff; the premortem trigger plus the injection case; worker independence against my labels.

**Re-running changes state.** `agent.run` writes new memory and notes versions. To reproduce from scratch, check out the commit, delete `state/`, `notes/` and `out/`, then run Day 1 and Day 2. Day 2 is live, so its numbers will differ from mine.

## What ran (all outputs committed)

| When (UTC) | What | Result |
| :--- | :--- | :--- |
| 11-30 04:33 | Claude review of PLAN v1.0 | 13 findings; all checked; plan → v1.1 (`REVIEW.md`) |
| 04:42:16 | **Day 1, SEEDED** (replay of Nov 23 responses) | 400 postings, 116 claims verified, memory **v1**, notes v1–2 |
| 04:42:54 | Premortem trigger | lost update without the version check; rejection and rebuild with it; injection stored as data |
| 04:43:09 | **Day 2, live** | 399 postings, 22 new, 23 not listed, 20 liveness GETs (15 live, **5 gone**), 123 claims verified, memory **v2**, notes v3–4 |
| 04:43:42 | Stale-write rerun (from v1) | memory write **rejected** (`state/rejections.jsonl`); also made 20 unplanned live liveness GETs (since fixed) |
| 04:44–04:45 | 5 planted errors + 1 gap demo | all 5 caught (`WITHHELD`); the sponsorship misreading **passes** (a known gap) |
| 04:45:31 | Claude summary-writer (1 call) | **failed:** `OAuth session expired`; skipped, not retried |

## What is where

| Requirement | Where |
| :--- | :--- |
| Plan written before the run, with review | `PLAN.md` (v1.0 `3586d97` → v1.1 `8f69606` → v1.2 post-run log), `plan.json`, `REVIEW.md`, `review/claude-review-2026-11-29.md` |
| Acyclic + executable check | `agent/plan_check.py` (10 steps, 27 derived edges) |
| Evidence on every edge | `agent/edges.py`; PLAN v1.1 "Evidence on every edge" |
| Counterexample that changed the plan | PLAN v1.1: a failed board would be remembered as all-gone → S4 scoped per ok board; `tests/test_run.py::test_day2_failed_board_is_not_gone` |
| Tool evidence matrix + checks run + planted error | `EVIDENCE_MATRIX.md`; `agent/verify.py`; `out/run-20261130-044309Z/{verify.json, planted-*/}`; `out/gap-sponsorship-misreading.txt` |
| Versioned memory, stale write rejected, two-day diff, fresh-is-not-true, sources | `MEMORY.md`; `agent/memory.py`; `state/`; `out/two-day-diff.md` |
| Two workers, independence, premortem, injection | `WORKERS.md`, `PREMORTEM.md`, `out/premortem/result.json`, `out/independence.txt` |
| Sign-off + driver's seat | `SIGNOFF.md` |
| Sources, friction log | `SOURCES.md`, `FRICTIONAL.md` |

## Layout

`agent/` code · `tests/` 50 tests · `seed/` Nov 23 responses (from JS3) · `state/` memory + history + rejections · `notes/` shared notes + history · `out/<run>/` everything one run wrote · `labels/` my JS3 hand labels · `review/` the verbatim review.
