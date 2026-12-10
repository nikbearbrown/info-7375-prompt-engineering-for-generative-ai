# MEMORY — versioned, a stale write rejected, two days, fresh is not true, sources labeled

Riya Kapadnis · 2026-11-30. All numbers below come from files in `runs/`, named in each section.

## 1. The revision rule

Memory (`runs/memory/`) and notes (`runs/notes/`) are versioned stores (`js4/vstore.py`, PLAN §3a):

- `versions/v{N}.json` is immutable. **The commit point is creating it with `O_CREAT|O_EXCL`.** A writer asks for
  version `parent + 1`. If that file already exists, someone else got there first, and the write is **rejected as
  stale** (`StaleWrite: based on v{parent}, but v{found} already exists`). Nothing is overwritten.
- `versions/v{N}.sha256` is the hash. `HEAD` is a pointer, replaced atomically. S0 trusts the newest version file
  whose hash verifies; it doesn't trust HEAD alone (tests `test_head_repaired_after_crash`, `test_tampered_version_not_used`).
- After a rejection the worker re-reads the newer version and merges **only its own boards** on top, once. If that
  is stale too, it stops and saves its work to `runs/rejected/` (never needed so far).

Every version, from `python3 tools/versions.py` → `runs/VERSIONS.md`:

| version | parent | written by | day |
|---|---|---|---|
| v0 | – | init | – |
| v1 | v0 | AB, Day 0 run | Day 0 (SEEDED replay of JS2 2026-11-10 19:45 UTC) |
| v2 | v1 | GH, Day 0 run (after a rejection) | Day 0 (SEEDED) |
| v3 | v2 | AB, Day 1 run | Day 1 (live, 2026-11-30) |
| v4 | v3 | GH, Day 1 run (after a rejection) | Day 1 (live) |
| v5 | v4 | AB, Day 2 run | Day 2 (live, 2026-12-01 ET) |
| v6 | v5 | GH, Day 2 run (after a rejection) | Day 2 (live) |

## 2. A stale write, rejected (real, not staged)

From the Day 1 live trace `runs/runs/20261130T200933Z-day1-live/trace.jsonl`:

```json
{"t": 9.293, "worker": "AB", "kind": "memory_write", "version": 3, "parent_version": 2, "v_read": 2, "merged_onto": null}
{"t": 14.019, "worker": "GH", "kind": "memory_stale_write_rejected", "expected": 2, "found": 3, "attempt": 1}
{"t": 14.091, "worker": "GH", "kind": "memory_write", "version": 4, "parent_version": 3, "v_read": 2, "merged_onto": 3}
{"t": 14.093, "worker": "GH", "kind": "notes_stale_write_rejected", "expected": 2, "found": 3, "attempt": 1}
{"t": 14.097, "worker": "GH", "kind": "notes_write", "version": 4, "parent_version": 3, "v_read": 2, "merged_onto": 3}
```

Both workers read v2 at S0. AB finished first and wrote v3. GH tried to write v3 on top of v2: **rejected**. It
re-read v3, merged, and wrote v4 with parent 3. This is PLAN review #1's counterexample, handled: under PLAN v1.0's
edge rule, GH would have stopped here and Databricks and Anthropic would have dropped out of the run. Same pattern on
Day 0. Also in tests: `test_commit_and_stale_write_rejected`, `test_two_threads_same_parent_one_wins`.

## 3. The two-day diff

**Day 0 → Day 1 = memory v2 → v4** (`python3 tools/diff.py --from 2 --to 4`, saved at
`runs/diffs/v2-to-v4_day0-seeded_to_day1-live.md`). Day 0 is a **SEEDED** replay of JS2's real 2026-11-10 bodies;
Day 1 is **live**, 20 days later.

| board | remembered v2 | remembered v4 | first seen in v4 | listed → gone (confirmed) | listed → missing (unverified) |
|---|---|---|---|---|---|
| greenhouse:databricks | 914 | 1,025 | 111 | 5 | 133 |
| greenhouse:anthropic | 677 | 757 | 80 | 5 | 122 |
| ashby:openai | 830 | 1,017 | 187 | 0 | 144 |
| ashby:notion | 155 | 188 | 33 | 0 | 11 |

Of the 411 new postings, 31 have an employer date **before** the Day 0 fetch (`new_since_published_before`: 21
Databricks, 9 Anthropic, 1 OpenAI). They are new to my memory, not new on the board (FINDINGS F4).

**Day 1 → Day 2 = memory v4 → v6** (`python3 tools/diff.py --from 4 --to 6`, saved at
`runs/diffs/v4-to-v6_day1-live_to_day2-live.md`). Both days are **live**, on two calendar days: Day 1 on 2026-11-30 at
20:09 UTC (3:09 PM ET), and Day 2 on 2026-12-01 at 17:19 UTC (12:19 PM ET), run by me in my terminal, about 21 hours apart.
Day 2 ran under PLAN v1.2 (A1, A2).

| board | remembered v4 | remembered v6 | first seen in v6 | listed → missing (unverified) | → gone (confirmed) |
|---|---|---|---|---|---|
| greenhouse:databricks | 1,025 | 1,033 | 8 | 11 | 3 (2 listed on Day 1, 1 already missing) |
| greenhouse:anthropic | 757 | 771 | 14 | 6 | 3 (all already missing on Day 1) |
| ashby:openai | 1,017 | 1,025 | 8 | 20 | 0 (no lookup possible) |
| ashby:notion | 188 | 190 | 2 | 2 | 0 (no lookup possible) |

Of Day 2's 32 new postings, 3 have an employer date before the baseline (Databricks 2, Anthropic 1).

The Day 2 run also showed the stale-write rejection again: GH `expected v4, found v5`, merged, wrote v6.

## 4. Fresh is not true

Memory v2 said these 10 postings were listed (Day 0). On Day 1 they were missing from the list, **and** a
per-posting lookup to the source returned **HTTP 404**. Memory v4 now says `gone`, with the check that showed it:

| board | id | title | remembered from | gone: shown by |
|---|---|---|---|---|
| greenhouse:anthropic | 4595463008 | Security Software Engineer, Detection & Response Platform | Day 0 (replay, fetched 2026-11-10 19:45 UTC) | C-LIVE HTTP 404, 2026-11-30 20:09 UTC |
| greenhouse:anthropic | 4720576008 | TPU Performance Engineer | Day 0 | C-LIVE 404 |
| greenhouse:anthropic | 4741104008 | Engineering Manager, GPU (ML Accelerator) | Day 0 | C-LIVE 404 |
| greenhouse:anthropic | 4989155008 | Director, Technical Accounting - M&A | Day 0 | C-LIVE 404 |
| greenhouse:anthropic | 4991194008 | Senior Business Systems Analyst, Finance Systems | Day 0 | C-LIVE 404 |
| greenhouse:databricks | 6117719002 | Solutions Architect - Digital Native Business | Day 0 | C-LIVE 404 |
| greenhouse:databricks | 6709301002 | Senior Software Engineer (Backend) | Day 0 | C-LIVE 404 |
| greenhouse:databricks | 6716344002 | Staff Software Engineer (Core Experiences) | Day 0 | C-LIVE 404 |
| greenhouse:databricks | 6865698002 | Software Engineer - New Grad (2027 Start) | Day 0 | C-LIVE 404 |
| greenhouse:databricks | 6865704002 | Software Engineer - New Grad, Distributed Data Systems (2027 Start) | Day 0 | C-LIVE 404 |

**Day 2 (live) added 6 more**, under the v1.2 sample (`runs/runs/20261201T171943Z-day2-live/`): Databricks
5507088002 "Staff Data Scientist", 5634684002 "Senior Data Scientist", 6866549002 "Software Engineer - New Grad (2027
Start) - Amsterdam"; Anthropic 5098092008, 5104756008, 5108111008. Four of these were already `missing_from_list`
(unverified) on Day 1. A day later the source confirmed them gone, which is the reason "missing" never meant "gone".

On Day 2, 4 **listed** postings got a C-LIVE lookup for the first time (all HTTP 200), so memory marks them
`live: verified`: Databricks 8644002002, 8514430002; Anthropic 5443897008, 5445989008.

Two of the Day 1 ten are **new-grad roles Arya would want**. I opened one myself (6865698002) in my browser on
2026-11-30: `{"status":404,"error":"Job not found"}`. A memory that trusts itself would still be showing them as open.

The other 410 missing postings stay `missing_from_list` with `live: unverified`, never `gone`. The list leaving
them out isn't proof by itself (PLAN §4), and Ashby has no per-posting endpoint on my allow-list.

## 5. Every remembered fact says where it came from

One real record from memory v4 (Databricks 6117719002):

```json
{
 "title": "Solutions Architect - Digital Native Business",
 "status": "gone", "live": "no",
 "first_seen": {"run_id": "20261130T200909Z-day0-seeded", "kind": "replay", "fetched_at": "2026-11-10T19:45:01+00:00",
                "raw": "js2-loop-tools-diff/runs/raw/greenhouse-databricks-20261110T194501Z-live-day2-a1.json"},
 "last_seen":  {"run_id": "20261130T200909Z-day0-seeded", "kind": "replay", "...": "..."},
 "gone_source": {"check": "C-LIVE", "found": "HTTP 404: gone", "run_id": "20261130T200933Z-day1-live",
                 "at": "2026-11-30T20:09:43+00:00"},
 "published": "2022-05-17T17:29:50-04:00"
}
```

- `kind` is `replay` (SEEDED, Day 0), `live`, or `fixture` (demo). A seeded fact can't pass as a live one.
- `live` is `verified` only when a C-LIVE lookup passed. Otherwise it is `unverified`, with `why`.
- Every note in `runs/notes/` carries `worker`, `run_id`, `based_on_memory_version`, `memory_version_written`, and any
  posting text only inside `quoted_text`.
