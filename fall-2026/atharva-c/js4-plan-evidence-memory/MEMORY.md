# MEMORY.md — Versioned Memory, Stale-Write Rejection, and Two-Day Diff

## Revision & Concurrency Rule

`agent/memory.py` (`Store`) stores a single JSON envelope: `{"version", "written_by", "written_at", "note", "data"}`.

- **Compare-and-swap under file lock:** Every writer passes the `expected_version` it originally read. Under an exclusive lock file (`O_CREAT | O_EXCL`), the store re-reads the current version on disk. If it differs, `StaleWrite` is raised and an entry is appended to `rejections.jsonl`.
- **Immutable history + atomic swap:** An accepted write increments `version` by 1, writes `history/<name>-v000N.json` first, and atomically replaces the active JSON file with `os.replace`.
- **Fail-closed startup:** If any lock file is present (S1 cannot tell a crashed writer's leftover lock from a live one) or the active `version` disagrees with the count of history files, S1 halts with `memory-inconsistent` and performs no automatic repair.
- **Premortem-only bypass:** `write_unchecked` (which skips version comparison) exists solely so `agent/premortem.py` can demonstrate the lost update that compare-and-swap prevents. No normal run step calls it.

Two stores use this mechanism: `state/seen.json` (posting memory, written at S9) and `notes/notes.json` (shared worker notes, written at S6).

## Committed Store Versions

| File | Version | Written by | Timestamp (UTC, Nov 30) |
|---|---|---|---|
| `state/history/seen-v0001.json` | 1 | Day 1 seeded replay (`seeded-20261130-044216Z-of-run-20261123-185425Z`) | `04:42:16` |
| `state/history/seen-v0002.json` | 2 | Day 2 live run (`run-20261130-044309Z`) | `04:43:25` |
| `notes/history/notes-v0001.json`, `v0002` | 1, 2 | Worker A, then Worker B (Day 1) | `04:42:16` |
| `notes/history/notes-v0003.json`, `v0004` | 3, 4 | Worker A, then Worker B (Day 2) | `04:43:25` |
| `notes/history/notes-v0005.json`, `v0006` | 5, 6 | Worker A, then Worker B (stale-write rerun) | `04:43:56` |

## Stale-Write Rejection on Real Memory

Running `python3 -m agent.run --replay out/run-20261130-044309Z --as-of-version 1` simulates a second process that read memory `v1` before Day 2 committed `v2`:

```text
S1 recall  {"base_version": 1, "stored_version": 2, "remembered": 400, "as_of": 1}
...
S9 commit  {"rejected": "stale write to seen by run rerun-20261130-044342Z-of-run-20261130-044309Z: read v1, stored is 2 (version changed since read)"}
rerun-20261130-044342Z-of-run-20261130-044309Z: exit stale-write | summary verified
```

Recorded in `state/rejections.jsonl`:

```json
{"at": "2026-11-30T04:43:56Z", "store": "seen", "writer": "run rerun-20261130-044342Z-of-run-20261130-044309Z", "expected": 1, "actual": 2, "why": "version changed since read"}
```

The stored version stayed at 2, and the run exited without retrying (PLAN v1.1 change 6). A second rejection, on the notes store, is in the premortem (`out/premortem/a-cas/rejections.jsonl`). Both cases are also unit tests (`tests/test_memory.py::CompareAndSwap`, `tests/test_run.py::test_stale_write_rejected`).

**Two things this rerun did that I did not plan (PLAN v1.2):**

1. Its S5 made 20 live liveness GETs. Since fixed: every replay now skips S5.
2. Its worker notes (v5, v6) were **accepted** even though its memory write was rejected. Notes and memory are two separate stores, each with its own compare-and-swap, and no transaction spans both. So `notes/notes.json` now holds the rerun's notes. Memory is still correct, because v2's `a_keep`/`b_keep` facts name `notes/notes.json v4` as their source, and v4 is in history. But "the current notes" and "the current memory" come from different runs. **Unresolved.** A fix would write notes only after S9 succeeds, or keep notes inside the memory document.

## Two-day diff (Day 1 seeded → Day 2 live)

`python3 -m agent.memdiff state/history/seen-v0001.json state/history/seen-v0002.json` → `out/two-day-diff.md`:

| | count |
| :--- | ---: |
| remembered in v1 | 400 |
| remembered in v2 | 422 |
| new uids (not in v1) | 22 |
| listed → not listed | 23 |
| listed in both, re-observed (new `observed_at`) | 377 |
| liveness facts added | 20 |
| **fresh is not true**: listed in v1, own page 404 now | **5** |

Day 1 is labeled **seeded** everywhere: its facts carry `"seeded": true` and `observed_at` = `2026-11-23T18:54:25Z` (when the responses were captured), not the replay time. The gap between the two observations is Nov 23 18:54 → Nov 30 04:43 UTC, not one day.

## Fresh is not true

Memory v1 said these five postings were listed. On Day 2 their own API pages returned 404:

| uid | title | v1 said | Day 2 check |
| :--- | :--- | :--- | :--- |
| `affirm:8005408003` | Staff Software Engineer, Backend (Search) | listed, from the seed's `raw/02-affirm-a1.json` @ Nov 23 (seeded) | `GET …/affirm/jobs/8005408003 -> 404` @ 04:43:22 |
| `affirm:8012584003` | Manager, Software Engineering (Identity) | listed (seeded) | 404 @ 04:43:24 |
| `affirm:8013700003` | Product Support Specialist I (Merchant Care) | listed (seeded) | 404 @ 04:43:23 |
| `robinhood:8164943` | Senior Software Engineer, Developer Experience (DevX) | listed (seeded) | 404 @ 04:43:23 |
| `robinhood:8402939` | Senior Technical Recruiter, GenEng | listed (seeded) | 404 @ 04:43:25 |

The other 18 postings that dropped off the lists were **not** checked: S5's 20 requests went first to the 15 remembered shortlist postings, all still live. For those 18, memory v2 records `listed: false` (absent from a list) and no `live` fact. That is the honest state: absent from a list is a hint, not a 404.

## Where every remembered fact came from

Each fact is `{"value", "source", "observed_at"}`, plus `"seeded": true` for Day 1 and `"verified": true|false` (with `failed_check`) for facts behind a claim. Sources in v2:

| Fact | `source` looks like |
| :--- | :--- |
| `title`, `location`, `listed: true`, `first_listed`, `pay`, `sponsorship` | `out/run-20261130-044309Z/raw/02-affirm-a1.json` (the raw board response) |
| `listed: false` | `absent from out/run-20261130-044309Z/raw/02-affirm-a1.json` |
| `live` | `GET https://boards-api.greenhouse.io/v1/boards/affirm/jobs/8017340003 -> 200` |
| `a_keep`, `b_keep` | `notes/notes.json v4 (rules-v1.2)` / `(title-loc-v1)` |

`edges.check_memory` runs `memory.check_sources` on every read. A fact with no source or no `observed_at` stops the run. In both versions, 0 facts lacked one. `out/two-day-diff.md` ends with one full posting record as an example.
