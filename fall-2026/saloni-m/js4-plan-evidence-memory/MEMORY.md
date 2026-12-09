# Memory with a revision rule (Chapter 12)

State file: `out/state/seen.json` (current) and every version in `out/state/versions/seen.v1.json`
… `seen.v10.json`. Rule and merge rule: PLAN.md §7; code: `js4/memory.py`.

## 1. Versions (all written 2026-12-09 UTC)

| version | writer | run | what |
|---|---|---|---|
| v1 | W2 | `day1-seeded` | ashby:openai, 876 postings, **SEEDED** from JS3's saved response of 2026-11-26 16:27 UTC |
| v2 | W1 | `day1-seeded` | greenhouse:anthropic 634 + figma 141, same seeded snapshot |
| v3 | W2 | `day2-live` | live fetch, liveness, 5 Claude reads |
| v4 | W1 | `day2-live` | live fetch, liveness, 5 Claude reads — **after its first write was rejected** |
| v5–v6 | W2, W1 | `premortem-fetch-fail` | W2's GET simulated to fail |
| v7–v8 | W2, W1 | `premortem-truncated-W2` | W2's list simulated truncated |
| v9–v10 | W2, W1 | `premortem-truncated-W1` | W1's lists simulated truncated (a second stale write, also rejected) |

The history is also inside the file (`history`), one entry per version.

## 2. A stale write, rejected (real, not staged)

On day 2 both watchers read **v2** at start (`trace.json`, `version_read: 2`, same sha256
`6606ed55…`). W2 finished first and wrote **v3**. W1 then tried to write with
expected version 2:

```json
{"utc": "2026-12-09T03:23:53+00:00", "writer": "W1", "run": "20261209T032317Z-day2-live",
 "expected_version": 2, "found_version": 3, "rejected": true, ...}
```

(`out/state/rejected_writes.jsonl`, which also keeps what W1 would have written.) W1 re-read v3,
re-applied only its own observations under the merge rule, and wrote **v4**
(`W1/trace.json`: `REJECTED (stale)` then `wrote v4 after re-read and re-apply`). W2's 881 OpenAI
postings in v3 survived W1's write: v4 still has them. The same thing happened again in the
`premortem-truncated-W1` run (expected 8, found 9). The unit test
`test_stale_write_is_rejected_and_logged` shows it deterministically.

## 3. Two-day diff

Day 1 is **seeded**: the agent ran on 2026-12-09 over the raw responses JS3 saved on 2026-11-26,
and every fact from it carries `observed_utc: 2026-11-26T16:27:25+00:00` and the saved file as its
source. Day 2 is live, 2026-12-09 03:23 UTC. `out/runs/*day2-live/diff.json` (v2 → v4):

| board | added | now gone | came back | still live |
|---|---|---|---|---|
| greenhouse:anthropic | 126 | 79 | 0 | 555 |
| greenhouse:figma | 19 | 18 | 0 | 123 |
| ashby:openai | 100 | 95 | 0 | 781 |
| **total** | **245** | **192** | 0 | 1,459 |

"Added" and "now gone" are counted only because both fetches of each board were complete. 13
days apart, so the diff is "what changed between two observations", not "what changed today".

## 4. Fresh is not true

Before day 2, memory listed these two kept postings as live. On day 2 they were not in the board
lists, and the per-job GET returned **404** (`W1/liveness.jsonl`, `memory_said`):

| uid | memory said | observed | source | today |
|---|---|---|---|---|
| greenhouse:anthropic:5446657008 | live | 2026-11-26 16:27:25 | listed in JS3's saved anthropic response | **HTTP 404** at 2026-12-09 03:23 |
| greenhouse:figma:6178851004 | live | 2026-11-26 16:27:25 | listed in JS3's saved figma response | **HTTP 404** |

Memory was never wrong about what it saw; it was 13 days old. That is why a remembered "live" is
stored as "live when last observed by <source> at <time>", and why the liveness step checks
remembered-live postings **first** when its budget is short.

## 5. Every remembered fact is labelled with where it came from

Each field of each posting is `{value, source, observed_utc, by}`. Example (excerpt of v10):

```json
"first_seen": {"value": "2026-11-26T16:27:25+00:00", "observed_utc": "2026-11-26T16:27:25+00:00",
  "source": "../js3-filter-tool-score/out/snapshots/20261126T162725Z/raw/greenhouse-anthropic.json.gz",
  "by": "W1@20261209T032308Z-day1-seeded"},
"kept_by_filter": {"value": true, "source": "FILTER.md v1.0", ...},
"live": {"value": false, "source": "absent from complete fetch out/runs/20261209T032636Z-premortem-truncated-W2/W1/snapshot/raw/greenhouse-anthropic.json.gz", ...}
```

Claim facts carry the Claude reply's start time and the check that labelled them. The test
`test_every_remembered_fact_has_source_and_time` fails if any field lacks a source or time.

**A weakness this example shows:** for 5446657008 the `live: false` from the day-2 per-job 404 was
later replaced by a newer `live: false` from "absent from complete fetch". Same value, weaker
source. The merge rule is "newer observation wins"; the reviewer also suggested "only the same
source may overwrite", which I did not adopt (SIGNOFF.md, Not checked).
