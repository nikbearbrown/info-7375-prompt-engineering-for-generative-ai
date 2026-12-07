# JS4 day-run 2026-11-30T00-53-02Z (premortem trigger: seeded replay, copy of the memory)

Memory v0003 → v0005. Steps in order: watchers {'gh': ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7'], 'ashby': ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7']}, orchestrator ['O1', 'O2', 'O3', 'O5', 'O4']; a topological order of PLAN.md: {'gh': True, 'ashby': True}.

## Metrics (from the trace; recounted from the memory files)

| metric | value |
|---|---:|
| fetched_total | 1125 |
| boards_complete | 5 |
| boards_incomplete | 0 |
| new | 1 |
| relisted | 0 |
| still_listed | 1124 |
| missing | 193 |
| gone_confirmed | 0 |
| kept_new | 1 |
| checks_failed | 28 |
| stale_writes_rejected | 1 |
| memory_version | 5 |

Independent recount from memory files: {'new': 1, 'relisted': 0, 'still_listed': 1124, 'missing': 193, 'gone_confirmed': 0, 'kept_new': 1}; mismatch: none.

## Watchers

- **gh**: {'watcher': 'gh', 'base_version': 3, 'result': 'accepted', 'version': 5, 'sha256': '7d3876a1b05e677165ecb13603b19919e3fb9d6290b1271911d8dfc6ad273901', 'stale_writes_rejected': 1}; budget {'requests': 17, 'per_job_checks': 15, 'stopped': ['max_per_job_checks'], 'unchecked_missing': 170}
  - greenhouse/stripe: status 200, 771 postings, complete=True 
  - greenhouse/figma: status 200, 140 postings, complete=True 
- **ashby**: {'watcher': 'ashby', 'base_version': 3, 'result': 'accepted', 'version': 4, 'sha256': '408557d7705ba993e5daa243a66483007b731c37216ff1cc3de4e036f3a29ae6', 'stale_writes_rejected': 0}; budget {'requests': 3, 'per_job_checks': 0, 'stopped': [], 'unchecked_missing': 0}
  - ashby/ramp: status 200, 183 postings, complete=True 
  - ashby/linear: status 200, 30 postings, complete=True 
  - ashby/seeded-injection: status 200, 1 postings, complete=True 

## Claim checks (result counts)

| check (claim) | pass | fail | cannot_check |
|---|---:|---:|---:|
| K1 (L1) | 0 | 0 | 46 |
| K2 (N1) | 0 | 0 | 1 |
| K2 (all new postings) | 0 | 0 | 1 |
| K3 (R1) | 1 | 14 | 31 |
| K4 (C1) | 46 | 0 | 0 |
| K4 (C2) | 152 | 0 | 0 |
| K4 (C3) | 46 | 0 | 0 |
| K4 (C4) | 36 | 0 | 10 |
| K4 (C5) | 0 | 0 | 46 |
| K5 (P1) | 9 | 14 | 23 |

## Claude summary (O2) and its check (O3)

Verdict: **accepted**.

- `fetched_total` = 1125: Fetched 1125 postings in total.
- `boards_complete` = 5: 5 boards were fetched completely.
- `boards_incomplete` = 0: 0 boards were incomplete.
- `new` = 1: 1 new posting was found.
- `still_listed` = 1124: 1124 postings are still listed.
- `missing` = 193: 193 postings were missing from this run.
- `gone_confirmed` = 0: 0 postings were confirmed gone.
- `kept_new` = 1: 1 new posting was kept by the filter.
- `checks_failed` = 28: 28 checks failed.
- `stale_writes_rejected` = 1: 1 stale write was rejected.
- `memory_version` = 5: Memory is at version 5.

- pass: fetched_total: 1125 = trace
- pass: boards_complete: 5 = trace
- pass: boards_incomplete: 0 = trace
- pass: new: 1 = trace
- pass: still_listed: 1124 = trace
- pass: missing: 193 = trace
- pass: gone_confirmed: 0 = trace
- pass: kept_new: 1 = trace
- pass: checks_failed: 28 = trace
- pass: stale_writes_rejected: 1 = trace
- pass: memory_version: 5 = trace


## Day diff (O5)

- ashby/seeded-injection: new 1

## Fresh is not true: 0 postings memory listed as live, found missing or gone


M5: 0 of these had an `as_of` older than 24 hours.

