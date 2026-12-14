# MEMORY — versioned memory, the two-day diff, and "fresh is not true"

*Drafted by Claude Code from `state/`, `runs/2026-12-06T230929Z/diff.json` and the summary. The stale-write test T1m is reported in [WORKERS.md](WORKERS.md), with the premortem.*

## Two real days, 26 days apart

| | Day 1 | Day 2 |
|---|---|---|
| Date | 2026-11-10 | 2026-12-06 |
| What it is | **historical**: the saved responses of my JS2 live run `2026-11-10T215306Z`, copied into `data/day1/` and checked against JS2's hashes. Never fetched again. | **live**: one fetch today, run `2026-12-06T230929Z` (23:09:29 UTC), through JS2's loop copied into this folder; exit `incomplete` because the deliberately missing board answered 404 |
| Source label in the memory | `historical: JS2 live run 2026-11-10T215306Z` | `live: JS4 run 2026-12-06T230929Z` |

## The diff (S4), by unique id, for boards usable on both days

| Board | Day 1 | Day 2 | New | Gone | Still there |
|---|---:|---:|---:|---:|---:|
| greenhouse/anthropic | 677 | 666 | 152 | 163 | 514 |
| lever/palantir | 304 | 302 | 22 | 24 | 280 |
| ashby/linear | 33 | 30 | 1 | 4 | 29 |

- For each board, new + still there = Day 2, and gone + still there = Day 1 (the S4 edge; checked by the code and recomputed by S11).
- **Excluded, with its reason:** `greenhouse/js2-deliberately-missing-board`: "Day 1: no usable saved response; Day 2: failed (not_found), HTTP 404". It is never counted as "0 postings" or "all gone". This is counterexample #2 from the review, now handled (PLAN.md section 10).
- JS2's own loop printed "0 new" for each board. That number comes from JS2's per-board state, which started empty in this folder. JS4 does not use it (PLAN.md section 3).

## The versioned memory (S5)

`state/memory.json`, written only through the versioned writer (`js4/store.py`):

| Version | Written by | What | Read version |
|---|---|---|---|
| v1 | S5, 23:16:23.593 UTC | the Day 1 observations, labeled historical | v0 (no file) |
| v2 | S5, 23:16:23.597 UTC | the Day 2 observations, labeled live | v1 |

- Every version is kept in `state/history/` (`memory.v1.json`, `memory.v2.json`), and every write is logged in `state/memory.log.jsonl`.
- Each board entry keeps:
  - `seen`: every id ever seen;
  - `live`: the ids of its **last usable** list;
  - `live_as_of`: that list's date;
  - `source`: the label, run id, body hash and raw file;
  - `first_seen`: for each id, the run that first saw it;
  - `observations`: one per day, each with its own source.
- After v2: Anthropic has seen 829 ids, Palantir 326, Linear 34.
- **A stale write is refused** by the writer: it is never stored over a newer version, and never resent unchanged. The writer re-reads, merges its own change, writes once more, and stops if it is stale again. In the main run, no write was stale (the log shows two accepted writes). The refusal is shown by the planned test T1m (see [WORKERS.md](WORKERS.md)).

## Remembered live, now gone

The memory's Day 1 observation says these postings were in the list on 2026-11-10. They are not in the 2026-12-06 list. Five examples (the summary lists up to five per board):

| Board | Id | Day 1 title |
|---|---|---|
| lever/palantir | `2aa14e4f-d406-486e-9aa8-6ff3358d70a0` | Forward Deployed Software Engineer, New Grad - Commercial |
| greenhouse/anthropic | `4595463008` | Security Software Engineer, Detection & Response Platform |
| greenhouse/anthropic | `4720576008` | TPU Performance Engineer |
| ashby/linear | `f272fc4a-91a7-4dcf-9cb5-3600ebaf14e1` | Analytics Engineer |
| ashby/linear | `493579ff-3198-420f-ab6a-b8bb971cb513` | Senior / Staff Security Engineer |

The memory keeps them as **seen**. The board's **live** set is now the Day 2 list, labeled with today's source.

## Fresh is not true

- **"In today's list" is all a live claim says.** A list can still show a closed job, and a job that is gone from the list might have been filled, paused or moved. Nothing here can tell which.
- **"Remembered" is not "live".** The Day 1 facts are historical. A New Grad role remembered from 2026-11-10 is not in today's list. An agent that answered from memory without re-checking would recommend a posting that is no longer listed.
- **A fresh fetch is not a true fetch.** If a board fails today, its memory keeps the Day 1 live set, with the Day 1 label and date, and is never shown as live today. The missing board shows the rule. The test `test_memory_keeps_the_day1_live_set_of_a_board_that_failed_on_day2` shows it with constructed ids.
- **A broken writer can make memory say something false, by itself.** In T1m's labeled wrong version, a stale snapshot written over the file makes an id that one watcher had just found gone show as live again ([WORKERS.md](WORKERS.md)).

## Details that differ from the plan's wording

- On an empty memory, S5 makes **two** writes (v0 → v1 for Day 1, v1 → v2 for Day 2), each naming the version it read. PLAN.md describes S5 as one step "to the next version". The S5 edge was checked on the last write: v2 = v1 + 1.
