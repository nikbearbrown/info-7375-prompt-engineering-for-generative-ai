# Job-Search Agent 4: The Plan, the Evidence, and the Memory

Riya Kapadnis · INFO 7375 · Fall 2026 · Assignment JS4 · 2026-11-30

**Started from:** my JS3 agent (`../js3-filter-tool-score/`, `671d983`) and, through it, my JS2 loop
(`../js2-loop-tools-diff/`, `6a800a2`): its board adapters, permission policy, saved 2026-11-10 bodies (Day 0), and
the fictional persona **Arya Sahni**. No Lectern or Reallocation Engine code. Who did what: `SOURCES.md`.

## Where each deliverable is

| The brief asks for | Here |
|---|---|
| PLAN.md before the run: steps with inputs/outputs/permissions, an acyclic graph + "is it executable", evidence on every edge, stops and refusals, budgets and who changes them | `PLAN.md` §1–§7. v1.0 `d4947cb` and v1.1 `757c9f0`, both **before any code or run** |
| The review (who, verified), one counterexample that changed the plan | `PLAN.md` §8–§9; raw review `review/claude-review-1.json`; fact checks `review/fact-checks.txt`. Counterexample: review #1 |
| A later finding reopening a decision, logged, not edited in | `PLAN.md` §11 (A1, A2), `FINDINGS.md` F1, F2 |
| Tool evidence matrix; ≥3 checks run; one catching a planted error | `EVIDENCE.md` (§1–§2 before the checks; §3 results). All 7 checks ran; 3 planted errors all caught (`runs/runs/20261130T200933Z-day1-live/PLANTED-*`) |
| Memory: version, stale write rejected, two-day diff, fresh-is-not-true, sources labeled | `MEMORY.md`; versions `runs/VERSIONS.md` and `runs/memory/versions/`; diff `runs/diffs/` |
| Two workers, one notes file; independence; premortem predicted then triggered; injection as data | `WORKERS.md`, `PREMORTEM.md` (§1–§2 before code, §3 after), `demo/premortem/`, `demo/injection/` |
| Sign-off and driver's seat | `SIGNOFF.md` |
| SOURCES.md, FRICTIONAL.md | here |

## Language and toolchain

- **Python 3.13.7**, standard library only (json, gzip, hashlib, os, re, threading, urllib, unittest).
- **Claude Code CLI 2.1.332**: the main session (wrote the code, ran the runs) and one headless `claude -p` review of
  PLAN v1.0. **The agent itself makes 0 Claude calls.**
- macOS live HTTPS needs `SSL_CERT_FILE=$(python3 -m certifi)` (found in JS1).
- Network: GET over https only, to `boards-api.greenhouse.io` and `api.ashbyhq.com` (`js4/policy.py`). The agent never
  applies, emails, messages, or logs in; there is no code path for any of these.

## Exact commands

```bash
cd fall-2026/riya-k/js4-plan-evidence-memory

python3 -m unittest discover -s tests -v          # 29 offline tests, under 1 s

# memory starts at v0 (already done in runs/; refuses if it exists)
python3 -m js4.run init

# Day 0, SEEDED: replay JS2's saved 2026-11-10 bodies (needs ../js2-loop-tools-diff/)
python3 -m js4.run run --label day0-seeded --replay-js2 --day-label "Day 0 (SEEDED replay of JS2 2026-11-10 19:45 UTC)"

# a live day
SSL_CERT_FILE=$(python3 -m certifi) python3 -m js4.run run --label day2-live --day-label "Day 2 (live, 2026-12-01 ET)"

# evidence, memory, workers
python3 tools/plant.py --run runs/runs/20261130T200933Z-day1-live        # the 3 planted errors
python3 tools/diff.py --from 2 --to 4                                    # diff by version pair
python3 tools/versions.py                                                # every version, sha-verified
python3 tools/premortem.py                                               # the lost-update trigger (demo/premortem/)
python3 tools/injection.py --raw runs/runs/20261130T200933Z-day1-live/raw/ashby-notion.json.gz   # SEEDED, PLANTED
python3 tools/recheck_sponsorship.py --run runs/runs/20261130T200933Z-day1-live                 # offline, v1.2 rule
```

Exit codes: 0 `finished`, 3 `incomplete`, 4 `budget_exhausted`, 5 `error`. With the planted board, every run ends
`incomplete` **by design**.

**Reruns add versions.** `run` always writes new memory/notes versions under `runs/`. To try it without touching the
recorded state, pass `--out /some/scratch/folder` after `init --out` there.

## What ran

| Run | When (UTC) | Who ran it | Kind | Result |
|---|---|---|---|---|
| Claude review of PLAN v1.0 | 2026-11-30 19:57 | headless `claude -p` | live Claude | 21 findings, `review/` |
| Day 0 | 2026-11-30 20:09 | Claude Code, in my session | **SEEDED** (JS2 bodies of 2026-11-10) | memory v1, v2; 2,576 postings; `incomplete` (planted board) |
| Day 1 | 2026-11-30 20:09 (3:09 PM ET) | Claude Code, in my session | **live** | memory v3, v4; 2,567 postings, 411 new, 10 confirmed gone; `incomplete` |
| Planted errors P1–P3 | 2026-11-30 ~20:10 | Claude Code | on copies of Day 1 | all caught |
| Premortem trigger | 2026-11-30 ~20:11 | Claude Code | demonstration | as predicted |
| Injection demo | 2026-11-30 ~20:12 | Claude Code | **SEEDED, PLANTED** | 0 claims changed |
| v1.2 tests before/after | 2026-11-30 | Claude Code | offline | 4 fail → 29 pass |
| **Day 2** | 2026-12-01 17:19 (12:19 PM ET) | **me**, in my terminal | **live**, under PLAN v1.2 | memory v5, v6; 2,558 postings, 32 new, 6 confirmed gone, 4 listed verified live; `incomplete` (planted board) |

Two probe GETs to the Ashby API before Day 1, and one smoke-test replay in a scratch folder, are disclosed in
`SOURCES.md`. Nothing else ran.

## Folder map

| Path | What |
|---|---|
| `js4/` | `run.py` (S0–S7, workers, join), `vstore.py` (versioned store), `claims.py` (S3), `checks.py` (S4), `report.py` (S7 + C-TRACE), `ats.py`, `policy.py`, `text.py` |
| `tests/` | `test_js4.py`, `test_v12.py`; `logs/` (01–04) |
| `tools/` | `plant.py`, `diff.py`, `versions.py`, `premortem.py`, `injection.py`, `recheck_sponsorship.py` |
| `runs/memory/`, `runs/notes/` | the versioned stores (`HEAD`, `versions/v{N}.json` + `.sha256`) |
| `runs/runs/<run_id>/` | per run: `raw/*.json.gz` (live bodies), `trace*.jsonl`, `claims.jsonl.gz`, `verdicts.jsonl.gz`, `boards.json`, `notes-this-run.json`, `report.md/.json` |
| `demo/` | the premortem trigger and the injection demo (not the agent's memory) |
| `review/` | the review prompt, raw response, and fact checks |
| `boards.json`, `persona/` | the board list (PLAN §6) and the fictional persona |

No credentials, no caches, no real résumé. Posting data comes from public APIs. The persona is fictional.
