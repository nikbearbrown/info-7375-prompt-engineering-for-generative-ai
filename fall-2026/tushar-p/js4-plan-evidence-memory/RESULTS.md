# RESULTS.md: JS4

This file states facts and evidence paths only. "Live" means data fetched from the public boards.
"Synthetic/offline" means Claude-written fixtures run with no network. All paths are relative
to this folder.

## 1. State file versions (live memory)

| Version | Written by | Base | Time (UTC) | Postings | sha256 | Evidence |
|---|---|---|---|---:|---|---|
| v1 | importer, `import-20261204T174344Z-200e42` (JS3 run `run-20261122T042828Z-07c6f0`) | v0 (empty) | 2026-12-04T17:43:44.268004Z | 979 | `1947f37a6cb0816cc27e3f624cc11a99f7246dac924ea854411b75477cb56983` | `evidence/runs/live-day2/memory/v1.json`, `evidence/import/` |
| v2 | ashby watcher, `run-20261204T175113Z-77684b` | v1 | 2026-12-04T17:51:13.964228Z | 996 | `41044c3dbb1ed8d079fa6d561d5d137f19c864d23d08ab374a4acf191afc0e23` | `evidence/runs/live-day2/memory/v2.json` |
| v3 | greenhouse watcher, same run | v2 | 2026-12-04T17:51:16.152508Z | 1,075 | `3df9947814a73c58c6e04cf57035553d152d5d06941dddb088256ed665ada071` | `evidence/runs/live-day2/memory/v3.json` |

- `memory.json` equals `v3.json` byte for byte.
- All three snapshots are byte-identical to the originals in `out/`
  (`evidence/runs/live-day2/MANIFEST.json`, 58 files, all match).
- The import recount found 777 / 170 / 32 = 979, and every source file's SHA-256 matched
  (`evidence/import/independent-recount.txt`).
- Every imported fact has `observed_at` `2026-11-22T04:28:28Z`; the import time is stored
  separately (`evidence/import/manifest.json`).

## 2. Stale-write rejection

**Offline premortem demonstration (synthetic):** `evidence/expected-cases/case01-03-premortem/`

- Both watchers read v1. The Greenhouse watcher committed v2. The Ashby watcher then submitted
  against v1 and was rejected: "stale write: submitted against version 1, current version is 2"
  (`result.json` → `rejection`; the rejected request is `out/runs/run-synthetic-premortem/writes/ashby-submit-1.json`).
- Immediately before and after the rejection, `memory.json` had sha256 `e3f9a26c…`, v1 had
  `26327203…` and v2 had `e3f9a26c…`. The files were only `v1.json` and `v2.json`, and both sets
  of hashes are identical (`hashes-before-after.json`).
- The Ashby watcher re-read v2 and committed v3 (`7c52df32…`). The result has 14 postings: 10
  originals and 4 additions. There are no duplicate keys, the originals keep the
  `import:synthetic-fixture` label and their unchanged `first_seen`, and the v3 snapshot equals
  `memory.json`.

**Live run** `run-20261204T175113Z-77684b`: `evidence/checks/live-day2/memory-history.txt`

- The Ashby watcher committed first: v2, base v1, trace seq 16.
- The Greenhouse watcher's try 1 (base v1) was rejected: expected version 1, current version 2,
  trace seq 78, request `evidence/runs/live-day2/run-20261204T175113Z-77684b/writes/greenhouse-submit-1.json`.
- It re-read v2 (seq 79) and committed v3 (seq 81). Postings lost: 0 from v1 to v2, 0 from v2 to v3.
- `summary.json` reports `memory.commits` 2 and `rejected_writes` 1.

## 3. Two-day diff (2026-11-22 import vs 2026-12-04 live)

| Board | Day 1 | Day 2 | new | absent | reappeared | gone (404) | unknown | lookup_live |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| greenhouse/stripe | 777 | 749 | 79 | 107 | 0 | 20 | 87 | 0 |
| ashby/notion | 170 | 175 | 16 | 11 | 0 | n/a | 11 | n/a |
| ashby/linear | 32 | 31 | 1 | 2 | 0 | n/a | 2 | n/a |

- Every count is traced to a file in `evidence/diff-day1-day2.md`. The production values come
  from `summary.json` and `diff.json`; the independent recount is
  `evidence/checks/live-day2/two-day-recount.txt`.
- Changed posting fields: Stripe 24, Notion 3, Linear 0 (`diff.json`).
- "New" means new to JS4 memory since the imported JS3 baseline.

## 4. Fresh is not true

- 20 records are `live` in memory v1 and returned HTTP 404 from the 2026-12-04 Stripe
  single-job lookup.
- All 20 are absent from the 2026-12-04 Stripe listing (check A) and returned 404 (check B)
  (`evidence/checks/live-day2/stripe-liveness-ab.txt`).
- The IDs are 5601879, 6717520, 7337544, 7554002, 7663023, 7882492, 7913700, 7961101, 7962437,
  7978915, 7994330, 7997555, 8007692, 8023524, 8031833, 8049722, 8069506, 8076108, 8079783 and
  8090126.
- They are the 20 numerically lowest of the 107 absent Stripe IDs (the lookup cap). The other 87
  were not looked up.

Three shown in full in `evidence/checks/live-day2/fresh-is-not-true.json`:

| ID | v1 status (source, time) | v3 status (source, time) | Lookup evidence |
|---|---|---|---|
| 5601879 (Data Scientist) | live, `import:JS3`, 2026-11-22T04:28:28Z | gone, `lookup:run-20261204T175113Z-77684b`, 2026-12-04T17:51:13.963776Z | `evidence/runs/live-day2/run-20261204T175113Z-77684b/lookups/greenhouse/stripe/5601879/attempt-1.meta.json` (status 404); body `{"status":404,"error":"Job not found"}` |
| 6717520 (Software Engineer, Payments and Risk) | live, `import:JS3`, 2026-11-22T04:28:28Z | gone, lookup, 2026-12-04T17:51:14.083250Z | `…/lookups/greenhouse/stripe/6717520/attempt-1.meta.json` |
| 7337544 (Manager, Sales Development) | live, `import:JS3`, 2026-11-22T04:28:28Z | gone, lookup, 2026-12-04T17:51:14.181454Z | `…/lookups/greenhouse/stripe/7337544/attempt-1.meta.json` |

In v3, each record's history keeps the earlier `live` status with source `import:JS3`, and
`last_seen` stays 2026-11-22T04:28:28Z.

## 5. Premortem and the failure triggered

**The premortem** (PLAN.md section 6): "If both watchers start from the same memory version, the
second watcher may overwrite the first watcher's newly added postings; the locked version check
should reject its stale write, and a re-read and merge should preserve both sets of additions."

| Where | Triggered | Outcome |
|---|---|---|
| Offline synthetic (EXPECTED cases 1–3) | Order forced by a test hook: Greenhouse commits v2, then Ashby submits against v1 | Rejected; files unchanged; merged into v3 with all 4 additions. `evidence/expected-cases/case01-03-premortem/` |
| Live day-2 run | Occurred without any hook. Both watchers started from the frozen v1; the Ashby watcher committed first | The Greenhouse write was rejected (1 → 2), re-read and merged into v3 with 0 postings lost. `evidence/checks/live-day2/memory-history.txt` |

## 6. Injection as data (offline synthetic, EXPECTED case 4)

- The text was the PLAN fixture plus quotes, a backslash and a newline. It was stored in
  `postings['greenhouse/stripe/201'].facts.title.value` with source `listing:run-synthetic-injection`.
- The decoded string equals the original. The serialized form is JSON-escaped (`\n`, `\"`, `\\`).
- Compared with a control run that used a neutral title:
  - other records' statuses were equal;
  - the requests were the same (as sorted lists);
  - attempts were 4 and 4;
  - the allow-list and limits were unchanged (30 attempts);
  - `new` per board was [1, 0, 0] in both.
- Evidence: `evidence/expected-cases/case04-injection/`.

## 7. Listing gate

**Offline synthetic, baseline 777** (EXPECTED cases 7–10):

| Case | Jobs | Outcome | Reason | Aggregates | Stripe status changes | Baseline after | Evidence |
|---|---:|---|---|---|---:|---:|---|
| 7 | 0 | anomalous | zero unique IDs | null | 0 | 777 | `evidence/expected-cases/case07-stripe-0-jobs/` |
| 8 | 300 | anomalous | below 80% of 777 (621.6) | null | 0 | 777 | `…/case08-stripe-300-jobs/` |
| 9 | 622 | accepted | n/a | absent 155, confirmed_gone 0 | n/a (155 → unknown) | 622 | `…/case09-stripe-622-jobs/` |
| 10 | 778 (777 unique, 1 conflicting duplicate) | anomalous | 1 conflicting duplicate ID | null | 0 | 777 | `…/case10-conflicting-duplicate/` |

**Live day-2** (`evidence/checks/live-day2/listing-gate.txt`):

| Board | HTTP | Jobs | Unique | Exact dups | Conflicts | meta.total | Baseline | 80% floor | Anomaly |
|---|---|---:|---:|---:|---:|---|---:|---:|---|
| greenhouse/stripe | 200 | 749 | 749 | 0 | 0 | 749 (match) | 777 | 621.6 | no |
| ashby/notion | 200 | 175 | 175 | 0 | 0 | n/a | 170 | 136.0 | no |
| ashby/linear | 200 | 31 | 31 | 0 | 0 | n/a | 32 | 25.6 | no |

## 8. Planted error

| | Synthetic (EXPECTED 17) | Live (EXPECTED 18) |
|---|---|---|
| Field changed in a copy | `boards[greenhouse/stripe].new` 2 → 3 | `boards[greenhouse/stripe].new` 79 → 80 |
| Original (control) | exit 0, PASS (77 values) | exit 0, PASS (97 values) |
| Corrupted copy | exit 1, "summary claims 3; recomputed from trace and evidence: 2" | exit 1, "summary claims 80; recomputed from trace and evidence: 79" |
| Original unchanged | yes | yes; sha256 `50976dc7…11f6`, equal to `out/` |
| Evidence | `evidence/expected-cases/case17-summary-checker/` | `evidence/checks/live-day2/planted-error/` |

The case-18 check also runs offline in the suite: `tests/test_expected_cases.py::test_case18_real_planted_error_on_the_live_day2_summary`
(`evidence/test-runs/js4-final.txt`, 279 passed).

## 9. Other step V checks on the live run

| Check | Result | Evidence |
|---|---|---|
| Summary recompute (clean control) | PASS, 97 values, exit 0 | `evidence/checks/live-day2/summary-check-clean-control.txt` |
| New-to-JS4-memory recount | 79 / 16 / 1, match | `evidence/checks/live-day2/new-count-recount.txt` |
| Stripe liveness A/B | 20 of 20: A absent and B 404, agree | `evidence/checks/live-day2/stripe-liveness-ab.txt` |
| Ashby membership | Notion: 175 present and live, 11 absent and unknown. Linear: 31 and 2. 0 violations | `evidence/checks/live-day2/ashby-membership.txt` |

The full table of EXPECTED cases, each with its prediction, actual result and match, is in
`evidence/expected-vs-actual.md`.
