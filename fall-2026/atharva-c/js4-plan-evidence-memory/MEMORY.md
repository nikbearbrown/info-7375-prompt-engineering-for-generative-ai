# MEMORY.md — versioned memory, the stale write, and the two-day diff (Chapter 12)

*Drafted by Claude (Opus 5.5) on 2026-11-30 from the run outputs. I (Atharva) review it and rewrite it in my own words before signing.*

## The revision rule

`agent/memory.py` `Store` holds one JSON document, `{"version", "written_by", "written_at", "note", "data"}`.

- A writer passes the version it read. Under a lock file (`O_CREAT|O_EXCL`), the store re-reads the current version. If it differs, the write is **rejected**: `StaleWrite` is raised and a line is appended to `rejections.jsonl`.
- An accepted write gets version + 1. The store writes an immutable `history/<name>-v000N.json` first, then atomically renames the current file into place.
- If a lock file is present, or the version doesn't match the number of history files, S1 stops with `memory-inconsistent` and repairs nothing.
- `write_unchecked` (no version check) exists only so the premortem can show what the rule prevents. No run step calls it.

Two stores use this rule: `state/seen.json` (seen postings, written by S9) and `notes/notes.json` (shared by the two workers, written by S6).

## Every version that exists

| File | Version | Written by | At (UTC) |
| :--- | :--- | :--- | :--- |
| `state/history/seen-v0001.json` | 1 | Day 1 **seeded** run `seeded-20261130-044216Z-of-run-20261123-185425Z` | 2026-11-30 04:42:16 |
| `state/history/seen-v0002.json` | 2 | Day 2 **live** run `run-20261130-044309Z` | 2026-11-30 04:43:25 |
| `notes/history/notes-v0001/2.json` | 1, 2 | worker A, then worker B (Day 1) | 04:42:16 |
| `notes/history/notes-v0003/4.json` | 3, 4 | worker A, then worker B (Day 2) | 04:43:25 |
| `notes/history/notes-v0005/6.json` | 5, 6 | worker A, then worker B (the stale-write rerun, below) | 04:43:56 |

## The stale write, rejected on the real memory

`python3 -m agent.run --replay out/run-20261130-044309Z --as-of-version 1` starts a run from memory **v1**, as a second process would if it began before Day 2 finished. By the time it reaches S9, the store is at v2:

```
  S1 recall  {"base_version": 1, "stored_version": 2, "remembered": 400, "as_of": 1}
  ...
  S9 commit  {"rejected": "stale write to seen by run rerun-20261130-044342Z-of-run-20261130-044309Z: read v1, stored is 2 (version changed since read)"}
rerun-20261130-044342Z-of-run-20261130-044309Z: exit stale-write | summary verified
```

`state/rejections.jsonl`:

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
