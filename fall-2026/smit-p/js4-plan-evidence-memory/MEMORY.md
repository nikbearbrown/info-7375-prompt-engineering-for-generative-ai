# Memory: versions, a rejected stale write, the two-day diff, and where facts came from

> **Authorship.** Claude drafted this report and wrote `src/memory.py`. All numbers are from the files
> named; nothing here is constructed except where labeled SEEDED.

## Executive summary

The agent's memory of which postings it has seen is one shared file, `memory/state.json`, with a
version number. Every accepted write is kept as its own numbered copy, and every write, accepted
or rejected, is logged. A writer that read an old version is turned away instead of overwriting
newer work. The run of 2026-11-14 and the run of 2026-11-28 differ by 79 new postings and 36 that
are proven gone. One of those gone postings was "live" in memory right up to the second run:
fresh, but not true. And "new" only means new to this memory: one "new" posting had been on the
board a month before.

## The rule

`src/memory.py`: a writer passes the version it read. Under an exclusive lock, the store re-reads the
file. If the version changed, the write is **rejected** and logged. Otherwise it writes version + 1
atomically (temporary file, then rename), keeps a copy as `state.v<N>.json`, and logs it. On a
rejection, `update()` re-reads the **new** version and re-applies its change to it, once. A second
rejection stops that worker (PLAN section 4, rule M1). This is not an identical retry: the second
attempt is built on different data.

## The versions

`memory/state.json.log.jsonl` (all writes) and `memory/state.v1.json` … `state.v4.json`:

| Version | Written by | Run | What changed |
|---|---|---|---|
| v1 | worker LA | `replay-20261114` | Spotify and Linear from the saved 2026-11-14 live responses |
| v2 | worker GH | `replay-20261114` | Airbnb and Figma, same; v1's boards copied unchanged |
| v3 | worker GH | `live-20261128` | Airbnb and Figma, live |
| v4 | worker LA | `live-20261128` | Spotify and Linear, live |

`memory/notes.json` follows the same rule (v1–v4); every note records the memory version it belongs to.

**Day 1 is a replay, labeled.** Memory for 2026-11-14 was built on 2026-11-28 by running the agent
on the **real responses saved by Job-Search Agent 3's live run of 2026-11-14** (copied unchanged:
every raw file's SHA-256 still matches that run's manifest). No request was made during the replay.
Its provenance fields carry the 2026-11-14 fetch times.

## The stale write, rejected

In the live run both workers **did** read the same version: at step S1 (22:10:00 UTC) both read v2.
No write was rejected, because S7 does not write from that early read. `memory.update()` re-reads the
file under the lock just before writing, so GH re-read v2 and wrote v3 at 22:10:13, and LA re-read v3
and wrote v4 at 22:10:22. The compare-and-swap only guards the milliseconds between that re-read and
the write. That is a design choice: it makes the race the premortem predicted rare, not impossible,
and it is the reason the rejection had to be forced to be seen (PREMORTEM.md, WORKERS.md), on a copy of v4:

```text
GH ACCEPTED  read 4 -> 5
LA REJECTED  read 4, file at 5
LA ACCEPTED  read 5 -> 6        (re-read, re-applied its own boards)
```

`runs/trigger-20261128/result.json`. The same rejection is tested with two real processes
(`tests/test_memory.py`, `test_two_processes_same_version_one_wins`).

## The two-day diff

`python3 src/diff_days.py` → `evidence/two-day-diff.md` (memory v2 against v4):

| board | listed 11-14 | listed 11-28 | new | gone (404 + board 200) | missing, not checked (budget) | missing, cannot verify |
|---|---|---|---|---|---|---|
| airbnb | 214 | 200 | 37 | 20 | 31 | 0 |
| figma | 139 | 140 | 15 | 0 | 14 | 0 |
| linear | 33 | 30 | 0 | 0 | 3 | 0 |
| spotify | 87 | 98 | 27 | 16 | 0 | 0 |

The 3 Linear postings should read "missing, cannot verify". That is a defect fixed after the run;
see EVIDENCE.md, "What no check caught".

## Fresh is not true

**Airbnb 7417293, "Support Specialist, Safety".** In memory v2 its status was **listed**, from the
board list fetched 2026-11-14 23:59:05 UTC (response SHA-256 `ea98a81070f52d7f…`). Nothing in memory
said otherwise for 14 days; it was the newest thing the agent knew. On 2026-11-28 it was absent from
the board list, and the single-posting lookup
`https://boards-api.greenhouse.io/v1/boards/airbnb/jobs/7417293` returned **HTTP 404** at 22:10:01 UTC,
while the same board's list returned 200 in the same run. Status in v4: **gone**. Fresh means recently
written. It does not mean true.

The opposite case is kept honest too. 31 Airbnb and 14 Figma postings left their board lists, but the
lookup budget ran out, so they are `missing_not_checked`, **not** `gone`.

## New is not new

**Airbnb 8274152, "Software Engineer, Payments"** is one of the 79 "new" postings, with
`first_seen` = 2026-11-28. It was on the Airbnb board on **2026-10-28** (Job-Search Agent 1's live
run), absent on 2026-11-14, and back on 2026-11-28 (`evidence/new-is-not-new-8274152.txt`).
Memory's horizon is the one earlier day it has seen, so "new" means "new to this memory". The
filter kept this posting, so it is exactly the kind a person would be told about as new.

## Where every remembered fact came from

Each posting in `memory/state.json` carries:

| Field | Holds |
|---|---|
| `first_seen`, `last_seen` | run id, `source: "board list"`, the endpoint URL, fetch time, SHA-256 of the raw response |
| `status` | `listed` / `gone` / `missing_unverified` / `missing_not_checked` / `missing_but_live` |
| `status_evidence` | how the status was decided: "on the board list" with its source, or "absent from the board list" with the run, the list's source and the lookup (URL, HTTP status, time) or `not checked` |
| `liveness` | the single-posting lookup, when one was made |

Every claim in `memory/notes.json` (live, new, location, sponsorship, pay) carries the same `source`
block, plus a quote or the literal `not stated`.
