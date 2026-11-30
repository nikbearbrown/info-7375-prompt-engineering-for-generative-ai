# Memory with a revision rule (Chapter 12)
*Written by Claude Code (2026-11-27; day 3 added 2026-11-30).*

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
| v3 | 2026-11-30 15:21 | `js4.run day3` | **Day 3, live:** 17 new; 30 set to gone (HTTP 404); **1 gone → live** (Stripe 8387820, listed again); 1,773 records (1,721 live, 52 gone) |

The notes file `state/notes.json` follows the same rule: v1 by worker A, v2 by worker B after its stale write, v3 by the injection test, v4 by worker A and v5 by worker B after its day-3 stale write.

## A stale write, rejected (shown three times)
1. **Live, during the day-2 run** (`logs/run_day2.txt`, `logs/workers_day2_events.json`):
   ```
   {"event": "written",    "worker": "A", "version": 1, "attempt": 1}
   {"event": "StaleWrite", "worker": "B", "read_version": 0, "attempt": 1, "detail": "notes.json: expected version 0, found 1 (written by A at 2026-11-27T21:21:59-05:00)"}
   {"event": "written",    "worker": "B", "version": 2, "attempt": 2}
   ```
2. **Live again on day 3** (`logs/workers_day3_events.json`): A wrote v4; B: `StaleWrite` "expected version 3, found 4", re-read, wrote v5.
3. **On the real memory file** (`tools/stale_write_demo.py`, `logs/stale_write_demo_seen.txt`). A writer still holding v1 tries to write after v2 exists:
   ```
   REJECTED: StaleWrite: seen.json: expected version 1, found 2 (written by js4.run day2 at 2026-11-27T21:22:03-05:00)
   seen.json sha256 after: 654c4797dcf09fc8  unchanged: True; version still 2
   ```

## The diffs: day 1 → day 2 → day 3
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
- **All 23 missing postings were checked** by direct GET (35 of the 40 GETs go to missing postings, 5 to controls). All 23 returned **HTTP 404**.

**Day 3:** the live run, 2026-11-30 15:21 (3 days later). Source: `out/day3/diff.json`, `RESULT_day3.md`.

| Board | Day 2 live | Day 3 | New | Newly missing | Listed again |
|---|---:|---:|---:|---:|---:|
| Greenhouse Klaviyo | 124 | 124 | 1 | 1 | 0 |
| Greenhouse Datadog | 390 | 392 | 6 | 4 | 0 |
| Greenhouse Stripe | 771 | 765 | 9 | 16 | 1 |
| Greenhouse Lyft | 143 | 141 | 0 | 2 | 0 |
| Lever Palantir | 305 | 299 | 1 | 7 | 0 |
| **Total** | **1,733** | **1,721** | **17** | **30** | **1** |

- **Each board adds up:** day 2 live − newly missing + new + listed again = day 3. For Stripe: 771 − 16 + 9 + 1 = 765.
- **The edge check** (v1.3) held. The recount from the saved files (`js4/recount.py`) re-derived the same numbers: 0 mismatches.
- **All 30 newly missing were checked** (30 of the 35 GETs for missing postings): **30 × HTTP 404**, including **7 on Lever**.
- **The 22 still-gone postings** were not re-checked: S5 checks only live or unknown ones.

## Fresh is not true
Memory v1 said this posting was **live**. On day 2 it was missing from the Datadog list, and its own URL returned **404**.

- **v1 record** (seeded):
  ```json
  {"title": "Strategic Account Executive, Public Sector Japan, SLED", "status": "live", "status_at": "2026-11-25T14:11:32-05:00",
   "source": {"kind": "seeded-from-js3-collection", "board_list_url": "https://boards-api.greenhouse.io/v1/boards/datadog/jobs?content=true", "response_sha256": "bd24085b…"}}
  ```
- **The check** (`out/day2/live_checks.json`): `GET https://boards-api.greenhouse.io/v1/boards/datadog/jobs/7439152` → **HTTP 404** at 2026-11-27T21:21:59.
- **v2 record:** `"status": "gone"`, `"source": {"kind": "direct-get", "http": 404, …}`, `"last_seen": "2026-11-25T14:11:32-05:00"` (unchanged: when it was last actually seen).

**22 more postings** had the same history on day 2, and **30 more** on day 3. Without the direct GET, the report would still have called them live.

## And "gone" is not true forever
- **Stripe `8387820`, "Deal Pricing":**
  - **v2** (day 2): `"status": "gone"`, source `direct-get`, HTTP 404 at 2026-11-27T21:22:02.
  - **Day 3:** it is back in Stripe's list. **v3:** `"status": "live"`, source `board-list` at 2026-11-30T15:21:28. Its `last_check` still records the day-2 404, so the history is kept.
  - **A direct GET at 15:22:05:** HTTP 200, same id (`logs/check_one_stripe_8387820.txt`).
- **This is the merge rule's "listed again → live" path, on real data, for the first time.**
- **The limit:** S5 never re-checks a `gone` posting. If one came back on its own URL but not in the list, memory would not notice.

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
- **Not exercised on any day:** no board failed or was suspect, and no check was unknown, so these paths are covered by tests only (`tests/test_memory.py`, `tests/test_v13.py::TestMergeUnknown`).
- **The pending-delta path** (a second StaleWrite in S9, then replay at the next run's S2):
  - on 2026-11-27 it existed in code with no test, and nothing replayed it;
  - since v1.3, `js4/pending.py` replays and moves the file (`tests/test_v13.py::test_pending_is_replayed_once_then_moved`);
  - day 3 replayed nothing, because nothing was pending.
