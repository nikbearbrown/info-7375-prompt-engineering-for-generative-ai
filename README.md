# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

Ethan Gomes · INFO 7375 · 2026-12-06

This layer adds a reviewed plan (Chapter 10), checks that fail differently from the claims they check (Chapter 11), and a shared,
versioned memory written by two workers (Chapter 12). It works for the fictional persona Evan Gordon, with FILTER.md v1.3 unchanged.

**Started from:** my JS3 agent (commit `be80e94`: the filter, the snapshot loader, the JS2 network policy and adapters, and all 158
tests), and the JS3 snapshot of 2026-11-25 as Day 1. `CONTRACT.md`, `GATE.md` and `FILTER.md` are carried over unchanged. Their links
to `evidence/…` point to my earlier submissions.

## Language and toolchain

- Python 3.9.6 (`/usr/bin/python3`), standard library only, tests with `unittest`, macOS, git
- The network is used only by Run A's S2 (one GET per board, plus JS2's retries) and Run B's S6 (detail lookups), both through JS2's
  allow-listed, read-only GET fetcher (`boards-api.greenhouse.io`, `api.lever.co`)
- No model is called by anything in JS4

## Exact commands (run from this folder)

```
/usr/bin/python3 -B -m unittest discover -s tests       # 215 tests (158 from JS3, 57 for JS4)
/usr/bin/python3 -B scripts/check_plan.py                 # S0: is PLAN.md runnable? (no cycles is not enough)
/usr/bin/python3 -B scripts/js4_run_a.py --run 2026-12-06 # Run A: S0-S5 (network: S2). Refuses an existing snapshot folder
/usr/bin/python3 -B scripts/js4_run_b.py --run 2026-12-06 # Run B: S0, S6-S9 (network: S6)
/usr/bin/python3 -B scripts/js4_premortem.py --from memory/versions/v0002.json.gz --clear-lock   # SEEDED
/usr/bin/python3 -B scripts/js4_premortem_midwrite.py --from memory/versions/v0002.json.gz --clear-lock   # SEEDED
/usr/bin/python3 -B scripts/js4_check_remote.py --run 2026-12-06   # C3b, added after the runs (no network)
/usr/bin/python3 -B scripts/js4_injection.py              # SEEDED
/usr/bin/python3 -B scripts/js4_planted.py --run 2026-12-06   # SEEDED
# --dry-run on either runner serves Day 1's saved bytes instead of the network; use it only in a throwaway copy
```

Each SEEDED script refuses to run if its output folder already exists. The real runs can't be repeated in place: Day 2 and `memory/`
exist now.

## What ran (2026-12-06)

| What | Result | Where |
|---|---|---|
| PLAN.md v0.1, a review by a fresh Claude Code session, then v1 | 19 criticisms, all accepted; #11 (the 50% threshold against Samsara's real 46%) changed the plan | `PLAN.md` §11–§12 |
| 4 dry runs in throwaway copies | Found two bugs before any real request (a span check reading different text; unchecked board outcomes) | `EVIDENCE.md` §6 |
| Run A: Day 2 and the diff | 10 requests, 24 s; 277 new, 293 dropped off the list; Kraken's board now 404 | `out/2026-12-06/`, `snapshot/2026-12-06/` |
| Run B: lookups, claims, checks, report | 31 lookups: 19 postings listed in memory's Day-1 version are gone. 421 claims: 420 matched, 1 disputed | `out/2026-12-06/report.md` |
| The evidence matrix (C1–C8, plus C3b added after the runs) | C3 caught a real filter bug (Tel Aviv, IL read as Illinois); C2b: 68 "new" postings dated before Day 1; C5: Zoox pay only in a structured field | `EVIDENCE.md` §2 |
| Memory | 6 versions, every write logged, every fact sourced | `memory/` |
| SEEDED premortem | Rule off: the predicted lost update happened. Rule on: the stale write was rejected and recomputed. Stale lock: reported, not broken | `out/seeded/premortem/` |
| SEEDED premortem, mid-write | Prediction committed first; all 7 predictions right | `out/seeded/premortem-midwrite/`, PLAN.md §15 |
| SEEDED injection, planted 99 | 8/8 conditions; 99 vs a recount of 277 caught by key, report refused | `out/seeded/` |

## Files

| File | What it is |
|---|---|
| `PLAN.md` | The plan (v1), its review, the counterexample that changed it, and the decisions log with reopened decisions |
| `EVIDENCE.md` | The matrix and every check's output, the memory versions and diff, the two workers, the premortem, injection and planted error |
| `SIGNOFF.md` | The sign-off and the driver's seat |
| `SOURCES.md`, `FRICTIONAL.md` | Sources; the honest log |
| `jsagent/` | JS4: `plancheck.py`, `memory.py`, `collect.py`, `js4worker.py`, `js4claims.py`, `js4edges.py`, `js4run.py`, plus the JS4 permission tokens in `policy.py`; the JS1–JS3 modules |
| `scripts/` | `check_plan.py`, `js4_run_a.py`, `js4_run_b.py`, `js4_premortem.py`, `js4_injection.py`, `js4_planted.py`, plus the earlier scripts |
| `tests/test_js4_*.py` | Plan checker, memory, network actions and collector, workers, claims and report |
| `config/js4_budgets.json` | The JS4 ceilings (PLAN.md §10) |
| `memory/`, `snapshot/2026-12-06/`, `out/` | The state versions, Day 2, and every run's outputs |

No credentials, caches or real résumé are included. The persona is fictional.
