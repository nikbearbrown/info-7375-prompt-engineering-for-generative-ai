# STATE.md: the shared memory. Versions, the stale write, the two-day diff, fresh-is-not-true

The memory is `state/memory.json`. Every version is kept in `state/versions/memory.vNNNN.json`, and the revision rule is in PLAN.md §4. Code: `src/js4/store.py` (the versioned file, expected-version writes, lock) and `src/js4/memory.py` (the facts and the merge rule).

## 1. The versions

Each row comes from the version file itself (`version`, `parent_version`, `written_by`, `run`, `written_at`, the first 12 characters of `sha256_of_parent`).

| v | parent | written by | run | written at (UTC) | boards it holds | sha256 of parent |
|---|---|---|---|---|---|---|
| 0 | — | `init-state` | — | 2026-11-30T10:26:40Z | none | — |
| 1 | 0 | W-AS | day 1 (REPLAY) | 10:27:26Z | notion | e6958ecd723f |
| 2 | 1 | W-GH | day 1 (REPLAY) | 10:27:45Z | notion, anthropic, hubspotjobs | 1c1131fce245 |
| 3 | 2 | W-GH | day 2 (live) | 10:30:02.19Z | all three | 3790f422a052 |
| 4 | 3 | W-AS | day 2 (live) | 10:30:02.43Z | all three | 20727875f1c5 |

The notes (`state/notes.json`) follow the same rule: v1 W-AS, v2 W-GH, v3 W-GH, v4 W-AS. They now hold 259 entries and 0 conflicts.

## 2. Stale writes rejected (`state/rejections.jsonl`)

| at (UTC) | writer | run | expected | found | what happened next |
|---|---|---|---|---|---|
| 10:27:45.33Z | W-GH | day 1 | v0 | v1 | **Not triggered on purpose.** W-AS simply finished first. W-GH reread v1, confirmed W-AS had touched only Notion, re-applied its updates to v1, and wrote v2 |
| 10:30:02.39Z | W-AS | day 2 | v2 | v3 | **Triggered on purpose (premortem P1).** W-AS held its write after reading v2 (`--hold W-AS`) until W-GH wrote v3. It was then rejected, reread v3, re-merged, and wrote v4 (WORKERS.md) |

Not an identical retry: the second attempt uses a **different expected version and a different base**. The fact-time rule is re-applied against the newer facts. If another writer had touched the same boards in between, the watcher would have refused and written `proposed-memory.json` instead (`memory.same_boards`).

## 3. The two-day diff (memory v2 → v4)

From `python3 -I js4.py memory-diff 2 4`, saved in `runs/diffs/memory-v0002-to-v0004.json`.

| Board | Day 1 (REPLAY of 2026-11-25) | Day 2 (live 2026-11-30) | New to memory | Listed → gone (source) |
|---|---|---|---|---|
| greenhouse/anthropic | 635 | 632 | 0 | 5397751008, 5415822008, 5446414008 (`detail-get`, HTTP 404) |
| greenhouse/hubspotjobs | 141 | 140 | 1: `8043166` | 5990448, 6649361 (`detail-get`, HTTP 404) |
| ashby/notion | 174 | 173 | 0 | 2b587e66-… (`list-recheck`, **not independent**) |
| greenhouse/mayank-js2-no-such-board | error (404) | error (404) | — | — (an error is never 0 postings and marks nothing missing) |

**"New" is new to my memory, not newly posted.** `8043166`, "Business Development Representative - Growth regions", has `first_published` 2026-07-02. It wasn't in the 2026-11-25 response, and it is four months old.

**What day 1 is.** The day-1 numbers are a REPLAY: the response JS3 fetched at 2026-11-26T02:20:27Z (21:20 on 2026-11-25 ET), with each file's SHA-256 checked against JS3's trace. Nothing was fetched on day 1. Day 2 is the only live day so far. ★ A day 3 live run on 2026-12-01 is optional (decision E3).

## 4. Fresh is not true

Memory never stores "is live". It stores "was listed at T, per source S". Here is `greenhouse/anthropic/5397751008` in `state/memory.json`, abridged:

```json
"first_seen": {"value": "2026-11-26T02:20:27Z",
               "source": {"kind": "board-list-REPLAYED", "sha256": "190b4a41…", "observed_at_source": "the JS3 run id …"}},
"status":     {"value": "gone", "observed_at": "2026-11-30T10:29:09Z",
               "source": {"kind": "detail-get", "http_status": 404,
                          "url": "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/5397751008?pay_transparency=true"}}
```

At v2, memory listed this posting from the Nov 25 response. If the agent had trusted that fact on Nov 30, it would have called a closed posting live. On day 2 it was missing from the list, and the per-posting GET returned 404. All 5 Greenhouse postings missing on day 2 were confirmed gone this way. The 5 still-listed controls all returned 200.

## 5. Every remembered fact says where it came from

Counted over `state/memory.json` (v4):

| source kind | facts | meaning |
|---|---|---|
| `board-list` | 2836 | in a live list response (raw file + SHA-256) |
| `board-list-REPLAYED` | 962 | in the saved 2026-11-25 response, replayed |
| `claude-claim-checked` | 165 | a Haiku 5.5 claim that S7 marked `supported` (claim file + check) |
| `detail-get` | 5 | per-posting GET, with HTTP status |
| `list-recheck` | 1 | Notion's second list fetch |

`memory.fact()` refuses a fact with any other source kind (`tests/test_memory_store.py::test_unlabelled_fact_refused`).

## 6. The revision rule, and what tests it

| Rule (PLAN §4) | Shown by |
|---|---|
| A write needs the expected version; otherwise it is rejected and logged | §2 above (real); `test_stale_write_rejected_and_logged`; `test_two_processes_exactly_one_wins` (two OS processes) |
| An older observation never overwrites a newer one | `test_older_observation_cannot_overwrite_newer`; `test_replaying_an_older_list_cannot_overwrite_newer_facts`. It never fired in the real runs: 0 refusals |
| Gone postings are retired, not re-counted | `test_gone_is_retired_not_missing_again` |
| A broken parent chain refuses the write | `test_broken_parent_chain_refuses` |
| Baseline per board | `test_baseline_is_per_board` |
