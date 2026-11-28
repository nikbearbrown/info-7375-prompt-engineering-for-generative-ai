# Memory with a revision rule (Chapter 12)

## The state file and its versions
- `state/seen.json` = `{"version", "written_at", "writer", "data": {posting_id: record}}`.
- **Every version** ever written is also kept in `state/versions/seen.vNNNN.json`.
- **The rule** (`js4/memory.py`, PLAN §5 and §10.3):
  - a writer passes the version it read;
  - under an exclusive `flock` on a separate, never-renamed lock file, the store re-reads the file and compares;
  - it then writes version + 1 (temp file, fsync, rename), or raises **StaleWrite** and writes nothing.

| Version | Written | By | What |
|---|---|---|---|
| v1 | 2026-11-27 21:21:50 | `js4.seed` | **Day 1, seeded:** my JS3 collection from **2026-11-25 14:11 ET** (1,734 postings, 5 boards), not re-fetched. Every record: `source.kind = "seeded-from-js3-collection"`, with the board-list URL and the response sha256 from JS3 |
| v2 | 2026-11-27 21:22:03 | `js4.run day2` | **Day 2, live:** 22 new postings added (`board-list` source); 23 postings set to gone (`direct-get` source, HTTP 404); 1,756 records (1,733 live, 23 gone) |

The notes file `state/notes.json` follows the same rule: v1 by worker A, v2 by worker B after its stale write, v3 by the injection test.

## A stale write, rejected (shown twice)
1. **Live, during the day-2 run** (`logs/run_day2.txt`, `logs/workers_day2_events.json`):
   ```
   {"event": "written",    "worker": "A", "version": 1, "attempt": 1}
   {"event": "StaleWrite", "worker": "B", "read_version": 0, "attempt": 1, "detail": "notes.json: expected version 0, found 1 (written by A at 2026-11-27T21:21:59-05:00)"}
   {"event": "written",    "worker": "B", "version": 2, "attempt": 2}
   ```
2. **On the real memory file** (`tools/stale_write_demo.py`, `logs/stale_write_demo_seen.txt`). A writer still holding v1 tries to write after v2 exists:
   ```
   REJECTED: StaleWrite: seen.json: expected version 1, found 2 (written by js4.run day2 at 2026-11-27T21:22:03-05:00)
   seen.json sha256 after: 654c4797dcf09fc8  unchanged: True; version still 2
   ```

## The two-day diff
**Day 1:** v1, seeded from 2026-11-25. **Day 2:** the live run, 2026-11-27 21:21. Source: `out/day2/diff.json`, `out/day2/report.md`.

| Board | Day 1 | Day 2 | New | Missing from list |
|---|---:|---:|---:|---:|
| Greenhouse Klaviyo | 124 | 124 | 3 | 3 |
| Greenhouse Datadog | 390 | 390 | 5 | 5 |
| Greenhouse Stripe | 772 | 771 | 13 | 14 |
| Greenhouse Lyft | 143 | 143 | 1 | 1 |
| Lever Palantir | 305 | 305 | 0 | 0 |
| **Total** | **1,734** | **1,733** | **22** | **23** |

- **All 5 boards passed the suspect-board gate** (PLAN §10.2). No board answered with 0 postings, or with under half its remembered count.
- **All 23 missing postings were checked** by direct GET (the budget was 40). All 23 returned **HTTP 404**.

## Fresh is not true
Memory v1 said this posting was **live**. On day 2 it was missing from the Datadog list, and its own URL returned **404**.

- **v1 record** (seeded):
  ```json
  {"title": "Strategic Account Executive, Public Sector Japan, SLED", "status": "live", "status_at": "2026-11-25T14:11:32-05:00",
   "source": {"kind": "seeded-from-js3-collection", "board_list_url": "https://boards-api.greenhouse.io/v1/boards/datadog/jobs?content=true", "response_sha256": "bd24085b…"}}
  ```
- **The check** (`out/day2/live_checks.json`): `GET https://boards-api.greenhouse.io/v1/boards/datadog/jobs/7439152` → **HTTP 404** at 2026-11-27T21:21:59.
- **v2 record:** `"status": "gone"`, `"source": {"kind": "direct-get", "http": 404, …}`, `"last_seen": "2026-11-25T14:11:32-05:00"` (unchanged: when it was last actually seen).

**22 more postings** had the same history. Without the direct GET, the report would still have called them live, at 2 days old.

## Every remembered fact has its source
| `source.kind` | Means | Carries |
|---|---|---|
| `seeded-from-js3-collection` | in my 2026-11-25 JS3 collection | file, board-list URL, response sha256, time |
| `board-list` | in today's board list | URL, response sha256, fetch time |
| `direct-get` | its own API URL answered | URL, HTTP status, detail, time |

A separate `last_check` field records the latest direct GET, so a status and the reason for it are never mixed.

## What the merge rule does (`js4/merge.py`, PLAN §10.4/§10.6)
- **The newer source time wins.** At the same time, a direct GET beats a board list.
- **No observation, no change:**
  - postings on failed or suspect boards are left alone;
  - so are postings the budget did not check;
  - so are checks that ended `unknown` (a network error does not erase "live").
- **A posting that is listed again** goes from gone to live.
- **Not exercised today:** no board failed and no check was unknown, so these two paths are covered by tests only (`tests/test_memory.py`). The pending-delta path (a second StaleWrite in S9) did not happen either. It exists in code (`js4/run.py`) and is not tested.
