# MEMORY.md: versioned memory, the stale-write rejection, the two-day diff, fresh is not true

Job-Search Agent 4. Deepak Kumaran T S, INFO 7375, fall 2026. Written by Claude Code
(claude-opus-5-5) on 2026-12-06 from committed files only. Each section names its evidence.

## The memory and its revision rule
`state/seen.json` is the seen-postings memory. It carries:
- `schema_version` 1, so the JS2 loop can read it.
- `version`, which every accepted write raises by 1.
- `boards.<system:slug>.seen_ids`.
- `facts`: per posting and per claim, the value plus its provenance (`source_run`,
  `fetched_at`, `url`, `raw_sha256`, `method`, `check_status`, and for checked claims `check`).
- `history`.

Every write is a compare-and-swap (jobwatch/js4cas.py `cas_write`):
1. Take an exclusive `fcntl.flock` on `state/seen.json.lock` (PLAN.md section 8, entry 1).
2. Re-read the file.
3. If its version is not the version the writer read, raise `StaleWrite`: nothing is written or
   merged, and the rejection gets a trace line.
4. Otherwise write version + 1.

The JS2 loop never writes this file in JS4 (PLAN.md section 8, entry 2). Only
`python -m jobwatch memory commit` (S8) does.

## The versions

| version | made by | from | snapshot | sha256 |
|---|---|---|---|---|
| 1 | `python -m jobwatch memory init --run runs/20261125T200226Z` (commit a108abb) | the imported day-1 run (real fetch of 2026-11-25): 1285 postings, 5 boards that fetched OK | evidence/memory/seen-v1.json | 1ab3fe21054febdadb574f813549a5b2b897a6855cbb15296f818a5fa0fbf4cf |
| 2 | `python -m jobwatch memory commit --run runs/20261206T190004Z --expect-version 1` (commit dbd63d2) | the day-2 run (real fetch of 2026-12-06T19:00:04Z) after S4 to S7 | evidence/memory/seen-v2.json; state/seen.json | ad3d43a9c98d62bbe40ce5a8890dd86468274196f6c93df697b60e1c4bc07de6 |

The sha256 values are those recorded in runs/20261206T190004Z/js4/state_write.json
(`sha256_before`, `sha256_after`). The day-2 loop read version 1:
runs/20261206T190004Z/state_before.json is identical to evidence/memory/seen-v1.json (`cmp`, commit
826dbe2), and summary.json says `state_version_read` 1 and `state_updated` false.

## The stale write, rejected (evidence/memory/stale_write_demo.txt, commit b8a9942)
After version 2 existed, a write based on the version-1 read was triggered on purpose:
`python -m jobwatch memory commit --run runs/20261206T190004Z --expect-version 1 --record state_write_stale_demo.json`.
- It printed "STALE WRITE REJECTED: stale write to state/seen.json: expected version 1, found 2;
  rejected, nothing merged" and exited 6.
- state/seen.json stayed byte-identical to evidence/memory/seen-v2.json (`cmp`).
- The record runs/20261206T190004Z/js4/state_write_stale_demo.json says `rejected_stale`, expected
  1, found 2.
- runs/20261206T190004Z/js4/trace.jsonl has the line `"outcome": "state_write", "result": "rejected_stale"`.

`--record` keeps the run's real record, runs/20261206T190004Z/js4/state_write.json (`accepted`,
version 1 to 2), from being overwritten.

## The two-day diff (evidence/memory/two_day_diff.txt; data in runs/20261206T190004Z/js4/diff.json)
Memory version 1 (day 1, run 20261125T200226Z) against run 20261206T190004Z (day 2). Every fact
carries its source run.

| board | new | gone candidates | changed fields |
|---|---|---|---|
| ashby:linear | 1 | 1 | 0 |
| ashby:notion | 14 | 9 | 1 |
| greenhouse:stripe | 58 | 79 | 15 |
| lever:palantir | 10 | 13 | 0 |
| total | 83 | 102 | 16 |

- The 16 changed fields are 15 titles and 1 location. greenhouse:stripe:8165267 moved from
  'US-Remote' [20261125T200226Z] to 'Toronto, Canada' [20261206T190004Z].
- `unknown` (postings of a board that failed today) is 0. The only failed board,
  greenhouse:stripe-js2-nonexistent (404, deliberate), has no seen ids.
- Of the 102 gone candidates, S5 (runs/20261206T190004Z/js4/liveness.json):
  - confirmed 6 as `gone (404)`: 3 Greenhouse and 3 Lever, the per-system caps of decision 15;
  - found 10 Ashby postings `gone (list membership)`;
  - left 86 `unverified (budget)`.

## Fresh is not true (evidence/memory/fresh_is_not_true.txt, commit 9274ab6)
Memory version 1 listed six postings as live (method `list_membership`, source run
20261125T200226Z). On 2026-12-06 their per-posting endpoints returned HTTP 404:
- greenhouse:stripe:5601879, 6717520 and 7554002;
- lever:palantir:12d13a31-..., 1a581b97-... and 1ef0cb77-....

Each 404 body's sha256 equals the 404 body captured by hand in CAPTURE.md: request 06 for
Greenhouse, request 07 for Lever. Version 2 now records each as `live: false`, label
`gone (404)`, source run 20261206T190004Z, check `trace_match` pass.
`python3 scripts/fresh_is_not_true.py runs/20261206T190004Z` re-derives this offline from
committed files. It reports "cases: 6; disagreeing: 0".

The other 86 candidates are absent from today's lists but were not looked up (budget). Version 2
records them as `live: null` with label `unverified (budget)`, not as live.

## Where every remembered fact came from
- **Day-1 facts** (version 1): method `list_membership`, `dataset_title` or `dataset_location`;
  `check_status` `unchecked`. They come from the list fetch of 2026-11-25, with that board's raw
  body sha256 and fetch time from runs/20261125T200226Z/trace.jsonl.
- **Day-2 facts** (version 2): each claim's producer as `method`, the S7 check and its status, the
  day-2 run id, the board URL or per-posting URL, and the raw body's (or the 404 body's) sha256.
- **Failed checks** are stored with `value: null` and the claimed value under `claimed`. They are
  never stored as true.
