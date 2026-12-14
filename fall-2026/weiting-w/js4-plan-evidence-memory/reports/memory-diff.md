# Two days of memory

Version 1 is day 1: F-v1's buckets, **replayed** from `reports/f-v1-as-frozen.txt`, because F-v1 is not runnable code
any more (PLAN.md 2.2). Version 2 is day 2: F-v2, run in this process by step F1.

## Did the bytes move?

**No.** `bytes_moved: False`. The four capture hashes are
identical across both versions:

```
20261111T001811Z-greenhouse-reddit.json      f9e53e5f788db378...
20261111T001812Z-ashby-linear.json           ac2e34215a8b41df...
20261111T001812Z-ashby-ramp.json             f35232d7d376223a...
20261111T001812Z-lever-spotify.json          8303a53fde8c3ec9...
js1-greenhouse-reddit-20261031.json          8871e1bb5de49c07...
```

So every change below is a change in my rules. That is not a finding.
Premortem P6 predicted this would read like one:

> with one capture in this repository the bytes cannot move, so every label is rules-changed by construction, not by discovery

The computation stays because the day a second capture exists, the
label stops being free. Today it is free and the report says so.

## What changed

8 keys changed, 56 appeared, 12 are identical.

| key | day 1 | day 2 | label |
|---|---|---|---|
| `bucket/below_threshold` | 0 | 20 | rules-changed |
| `bucket/cannot_score` | 9 | 11 | rules-changed |
| `bucket/gated` | 443 | 417 | rules-changed |
| `bucket/shortlisted` | 0 | 4 | rules-changed |
| `gate/G3_job_family` | 26 | None | rules-changed |
| `rule/filter_version` | F-v1 | F-v2 | rules-changed |
| `rule/scorer_version` | S-v1 | S-v5 | rules-changed |
| `scored/count` | 0 | 24 | rules-changed |

### Keys day 1 did not have (56)

Day 1's record is a text file. It carries buckets, gates and totals
and nothing per-posting or per-board, so these keys have no day-1
value to compare against — an absence in the record, not a change
in the world.

- `board/…` — 8
- `posting/…` — 48

## Keys day 2 retracted

A key that a later day stops producing does not disappear by
itself: `latest()` would carry its last value forward forever and
report it as current. Day 2 writes an explicit retraction instead,
with `value: None` -- not a zero, because a gate that does not
exist did not stop nobody.

| key | day 1 said | why it is gone |
|---|---|---|
| `gate/G3_job_family` | 26 | retracted: F-v2 does not produce this key. Not a zero -- see PLAN.md 15, A6. |

This was found by a test asserting a number I expected to see, not
by the premortem and not by an edge condition. PLAN.md 15, A6.

## Fresh is not true

67 of the 76 facts in day 2 are **stale by
their own declaration**: written today, about a world observed on
2026-11-11. `store.current()` returns `Stale` for every one of them,
and there is no accessor that would hand a caller the bare value
instead (PLAN.md 10.4, wrong version P-W4).

| key | value | observed | written | age | max |
|---|---|---|---|---|---|
| `board/ashby:linear/postings` | 33 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `board/ashby:linear/with_body` | 33 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `board/ashby:ramp/postings` | 177 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `board/ashby:ramp/with_body` | 177 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `board/greenhouse:reddit/postings` | 157 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `board/greenhouse:reddit/with_body` | 0 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `board/lever:spotify/postings` | 85 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `board/lever:spotify/with_body` | 85 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `bucket/below_threshold` | 20 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `bucket/cannot_score` | 11 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `bucket/gated` | 417 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `bucket/shortlisted` | 4 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `corpus/total` | 452 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| `corpus/with_body` | 295 | 2026-11-11 | 2026-12-07 | 26d | 7d |
| … | | | | | (53 more in `evidence/memory-diff.json`) |

The freshest fact in the store is as old as the oldest: they were
all written in the same second, and they all describe bytes saved
26 days earlier. `board/ashby:linear/postings` is not wrong about the file. It would be wrong
about the board.

## What a diff cannot tell you

Nothing here distinguishes "the job market changed" from "I changed
my mind", except the capture hash. If I had not recorded the hashes,
this page would be a plausible-looking account of a changing market,
assembled entirely out of my own amendments.

