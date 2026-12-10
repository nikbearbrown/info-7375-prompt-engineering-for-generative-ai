# Memory report — Job-Search Agent 4

**Draft by Claude, 2026-11-29, for Revan to verify.** Every value here comes from the files named in the table below. Day 1 is a **seeded** replay of the saved 2026-11-10 JS2 response. Day 2 is a **live** fetch made at 2026-11-29 04:07:22 UTC.

## The memory and its revision rule

| What | Where |
|---|---|
| Shared memory (seen postings) | `state/js4/postings.json`: `version`, `written_at`, `written_by`, `run_id`, `records{"board:id": …}` |
| Shared notes (both watchers) | `state/js4/notes.jsonl`: one ASCII JSON object per LF byte, fixed keys |
| Rule | `jsmemory/memory.py`, `Store.commit` |
| Each write attempt | the run trace, `memory.commits` and `memory.rejections` |

Each write states the version it was computed from. Under one lock, the store compares that version with the file. If they are equal, it writes a complete new file with an atomic rename, adds 1 to the version, and appends one note. If they differ, it **rejects the write and changes nothing**. It records the expected and actual versions and the state hash before and after the rejection. The watcher then gets one recovery: re-read the file and recompute its operations (S6′), then write again (S7′). A second rejection stops the run as `refused`.

## Every version, and the stale writes that were rejected

Times are UTC on 2026-11-29. The SHA-256 values are the first 16 hex characters of `postings.json` before and after each attempt.

| Run | Watcher | Attempt | Outcome | Expected → resulting version | State before → after | Operations |
|---|---|---|---|---|---|---|
| day 1 (seeded) | W-GH | 1 | accepted | 0 → **1** | absent → `fe4785bdbd8d5b27` | 210 |
| day 1 (seeded) | W-LV | 1 | **rejected_stale** | expected 0, file at 1 | `fe4785bdbd8d5b27` → `fe4785bdbd8d5b27` (unchanged) | — |
| day 1 (seeded) | W-LV | 2 (S7′) | accepted | 1 → **2** | `fe4785bdbd8d5b27` → `75469e3519e9bacb` | 5 |
| day 2 (live) | W-GH | 1 | accepted | 2 → **3** | `75469e3519e9bacb` → `c3d891b53eb49f83` | 238 |
| day 2 (live) | W-LV | 1 | **rejected_stale** | expected 2, file at 3 | `c3d891b53eb49f83` → `c3d891b53eb49f83` (unchanged) | — |
| day 2 (live) | W-LV | 2 (S7′) | accepted | 3 → **4** | `c3d891b53eb49f83` → `8e3c9bb82f54f9ca` | 5 |

- **The chain is intact.** Each accepted write starts from the previous version's hash. The current `state/js4/postings.json` hashes to `8e3c9bb82f54f9ca…`, which is v4, committed in `cd15973`.
- **The notes match.** They hold `state_version` 1, 2, 3, 4 in order, with the watchers W-GH, W-LV, W-GH, W-LV. `notes.check_consistency` returned no problem in either run.
- **Neither stale rejection was forced.** In both real runs the two watcher threads read the same version before either wrote. W-GH won the lock, and W-LV's proposal was rejected with the state bytes unchanged, then recovered. This is the failure predicted in PLAN.md §9, occurring in ordinary runs. Which watcher loses the race is not deterministic. The forced, repeatable version is in PREMORTEM.md.

### Gap: earlier version files were not kept

Each accepted production write replaces the file, so **only production v4's bytes were retained**. The separate premortem fixture has its own temporary state; it is not a copy of production v1–v3. Those earlier production versions are evidenced by:
- the hash chain above, from the two traces;
- the notes, with one record per version;
- the operation counts.

Their contents cannot be re-read. I (Claude) designed the store this way, and it was noticed only after the runs. It is listed under "Not checked" in the sign-off. Re-running day 1 in a copy would not reproduce v1 or v2 byte for byte, because `written_at` differs.

## Two-day diff

The diff is recomputed in S8 from the two saved response bodies, not from memory. On 2026-11-29 an independent script that does not import `jsmemory` produced the same ID lists.

| Board | 11-10 (seeded) | 11-29 (live) | New | Gone from listing | Retained |
|---|---|---|---|---|---|
| klaviyo | 149 | 124 | 22 | 47 | 102 |
| duolingo | 61 | 54 | 6 | 13 | 48 |
| patchmypc | 5 | 5 | 0 | 0 | 5 |

Every ID list is in `runs/js4/2026-11-29T04-07-22Z_day2-live_diff.json`. Memory went from 215 to 243 records: 183 `present_at_fetch` and 60 `gone_from_listing`. Gone records are kept and relabeled, not deleted.

## Fresh is not true

Before the day-2 write, memory (v2) listed **215** postings as `present_at_fetch`, observed 2026-11-10. The live 11-29 response omits **60** of them, so `raw_id_presence` contradicted those prior statuses (the trace's `fresh_not_true`). One of the 60 was on JS3's shortlist:

```text
klaviyo:7855793003  "Software Engineer II, Test Frameworks & Tooling"   (JS3 filter v1: kept)
  memory v2 said:  present_at_fetch, observed 2026-11-10T06:33:08+00:00
                   source: seeded, evidence/js2/2026-11-10T06-33-08Z_klaviyo.body, sha256 d92c86bc…
  source says:     absent from evidence/js4/2026-11-29T04-07-22Z_day2-live_klaviyo.body (HTTP 200, 124 postings),
                   sha256 66e6f898…, observed 2026-11-29T04:07:22+00:00
  memory v4 says:  gone_from_listing; status_sources = [seeded presence, live absence]
```

A memory that only says "seen" would still offer this posting as a shortlist candidate. Being gone from the listing does not prove the employer closed the role, only that this board stopped listing it.

## Source labels and one derived-field limit

These labels are taken from the v4 record for `klaviyo:7855793003`:

- **`first_seen`:** `{mode: "seeded", path, sha256, observed_at}`. Day 2 keeps it; the after-implementation test for M11 checks this.
- **`status_sources`:** a list of `{mode, path, sha256, observed_at, check}`. A gone record cites both responses.
- **`facts[]`:** each fact has `claim`, `value`, `field_path`, `excerpt`, `check`, `verdict: "supported"`, and a `source` with mode, path, hash and time. Facts on this record still say `seeded`, because they were last checked against the 11-10 body.
- **`history[]`:** each earlier status, with its mode and hash.
- **`filter`:** `{version: "v1", fate}`. This is derived by the JS3 filter and **not** a checked fact (see EVIDENCE_MATRIX.md row 10). The `filter` object has no separate source path or check result; the record's observation fields give context but do not explicitly label the filter fate's provenance.

Only checked, `supported` claims enter `facts[]`. Every record from a seeded replay says `seeded`, and nothing seeded is labeled live. The `filter` field remains an exception to a literal “every remembered fact has its own source label” claim.
