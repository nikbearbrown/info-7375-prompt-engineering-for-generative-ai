# Job-Search Agent 4 — plan, evidence, memory

- **Language:** Python 3.13 (tested with 3.13.9)
- **Toolchain:** pytest, plus the Python standard library only (json, re, urllib, fcntl, threading, importlib, hashlib, pathlib). No third-party runtime dependencies.
- **GitHub folder:** `fall-2026/sreevarshan-s/js4-plan-evidence-memory/`
- **Built on:** JS3's `eng_job_3/output/filter_results.json` (47 passed postings) and scorer `eng_job_3/js3/scorer.py`, and JS2's raw files in `eng_job 2/output/raw/` (fetched 2026-11-06). All read-only; never modified. Since 2026-12-01 the code reads bundled subsets of these files in `inputs/` (see `inputs/MANIFEST.json`), so the project runs from a clean extraction without the sibling folders.
- **Final commit:** the course repo commit hash given in Canvas. It is not written here, because a commit cannot contain its own hash.

## What ran

PLAN.md was committed (cc04f2d) before any code. The six steps, in order:

1. **Load** the 47 passed postings and join them to JS2 raw data by id to get URLs (`js4/load_postings.py`). 47 of 47 joined; none excluded.
2. **Liveness check** against the Greenhouse and Lever APIs (`js4/liveness.py`), run live on 2026-11-30 at 16:59:42Z: 47 requests in 13 s, **35 live, 12 gone**, 0 errors. The 12 gone results were confirmed absent from each board's current job list (`output/confirmation/`). → `output/liveness_results.json`
3. **Versioned memory** (`js4/memory.py`): version 1 (run_1) from the liveness results. → `output/memory_v1.json` (version 1, kept as written). `output/memory.json` is now version 2 after run_2.
4. **Two workers** (`js4/workers.py`): worker_a scores live postings with JS3's scorer; worker_b flags titles with no seniority word (18 of 35). → `output/notes.json`, `output/summary.json`, `output/trace.jsonl`
5. **Verify claims** (`js4/verify.py`): four cross-checks against `liveness_results.json`. The clean summary passed all four; a planted error (live_count + 10) was caught. → `output/verification_report.md`, `output/summary_with_error.json`
6. **Run report** (`js4/run_report.py`). → `output/run_report.md`

Demonstrations:
- **Run 2** (`js4/run_2.py`): version 2 of memory (`output/memory.json`, copy in `output/memory_v2.json`), **seeded from run_1's data**, not a real second day. Same data gives 47 of 47 unchanged; one planted gone → live change shows as 1 newly_live. → `output/run_2_diff.md`
- **Stale write** (`js4/stale_write_demo.py`): a write expecting version 1 when version 2 is on disk is rejected, and memory.json is byte-for-byte unchanged. → `output/stale_write_demo.txt`
- **Premortem** (`output/PREMORTEM.md`, `js4/trigger_premortem.py`): with the notes lock removed, one worker's notes were overwritten; with the lock, both survived. → `output/premortem_result.txt`
- **Fresh is not true** (`js4/fresh_not_true.py`): JS2's saved 2026-11-06 responses, as a labelled HISTORICAL SEEDED STATE (no version number, not a memory write), diffed against memory version 1: 12 postings listed on 2026-11-06 are gone on 2026-11-30. → `output/fresh_not_true/`
- **Tool evidence matrix:** `output/TOOL_EVIDENCE_MATRIX.md`
- **AI-assisted external cross-check (ChatGPT, 2026-11-30):** six postings checked against public career pages. 2 corroborated, 2 inconclusive, 2 blocked; no conflict established. Not performed by me. → `output/external_checks/JS4_AI_Assisted_External_Check.md`

## Exact commands

Run from the repo root. Step 2 makes real HTTP requests to boards-api.greenhouse.io and api.lever.co; everything else is offline.

```bash
python3 -m js4.load_postings
```

```bash
python3 -m js4.liveness
```

```bash
python3 -c "import json; from js4.memory import write_memory, MEMORY; from js4.liveness import OUTPUT; write_memory(json.loads(OUTPUT.read_text()), 'run_1', MEMORY)"
```

```bash
python3 -m js4.workers
```

```bash
python3 -m js4.verify
```

```bash
python3 -m js4.run_report
```

```bash
python3 -m js4.run_2
```

```bash
python3 -m js4.stale_write_demo
```

```bash
python3 -m js4.trigger_premortem
```

```bash
python3 -m js4.fresh_not_true
```

```bash
pytest
```

The commands are not idempotent on purpose. Re-running Step 3 or run_2 against existing memory is refused as a stale write. Re-running Step 4 is refused with notes_conflict while notes.json has notes. To reproduce from scratch, start without `output/memory.json` and `output/notes.json`.

`pytest.ini` puts the repo root on the import path so plain `pytest` works. All 179 tests run from a clean extraction with no skips; they read only files inside this folder.

To re-check the bundled inputs against the JS2/JS3 originals (needs the sibling `eng_job_3` and `eng_job 2` folders; writes nothing):

```bash
python3 -m js4.bundle_inputs --check
```

Tests use fake HTTP and never touch the network. Some tests read the committed output files and the bundled inputs.

## Other files

- `PLAN.md`: the plan, written before code, with review findings, author verification and version history
- `SOURCES.md`: data sources and what Claude did vs. what I did
- `FRICTIONAL.md`: what went wrong, what was accepted or changed, what is unresolved
- `SIGN_OFF.md`: what was checked, not checked and not claimed, plus the driver's seat table
