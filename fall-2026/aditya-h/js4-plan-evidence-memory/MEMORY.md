# Memory with a revision rule (Chapter 12)

**The store:** `memory/state.json`, one file, written only through `memory.write_cas`.
- **It holds:** an integer `version`, `postings`, and `notes`.
- **The revision rule:** a write must name the version it read. If the file has moved on, the write is **rejected as stale**. The writer then re-reads, re-applies *only its own boards'* changes, and tries once more (PLAN.md §4). A file lock makes "compare then write" a single step.

## Versions (this submission)

The history comes from `runs/20261207T033102Z/trace.jsonl`, also in `runs/demos/memory-versions.json`:

| version | written by | what |
|---|---|---|
| v1 | **S1 replay**, 2026-12-06 22:09 EST | 2,736 postings from the saved Nov 30 collection; every hash matched PLAN §1a; all `seeded: true` |
| v2 | **worker B**, 22:31 | Ashby + Lever: 85 new, 64 gone |
| — | **worker A's first write, rejected:** `{"expected": 1, "found": 2, "result": "stale-rejected"}` | both had read v1; the barrier before S8 makes the two writes race on purpose |
| v3 | **worker A** after merging, 22:31 | Greenhouse: 122 new, 100 gone, written on top of B's v2. **Final: 2,943 postings, both workers' changes and notes present** |

The committed `memory/state.json` is v3. v1 can be rebuilt exactly: `demos.py … versions` replays it into a scratch file and checks it has 2,736 postings.

## The two-day diff

- **Day 1:** the JS3 collection, fetched live on 2026-11-30 at 19:31 EST and **replayed from its saved, hash-checked files**. It's labeled seeded/replayed, not fetched again.
- **Day 2:** a live fetch on 2026-12-06 at 22:31 EST.

| board | remembered (day 1) | fetched (day 2) | new | gone | reappeared | unknown |
|---|---|---|---|---|---|---|
| greenhouse/stripe | 767 | 751 | 40 | 56 | 0 | 0 |
| greenhouse/anthropic | 628 | 666 | 82 | 44 | 0 | 0 |
| ashby/openai | 865 | 883 | 69 | 51 | 0 | 0 |
| ashby/notion | 177 | 177 | 7 | 7 | 0 | 0 |
| lever/palantir | 299 | 302 | 9 | 6 | 0 | 0 |
| **total** | 2,736 | 2,779 | **207** | **164** | 0 | 0 |

Source: `runs/demos/two-day-diff.json`. Every board collected, so nothing is `unknown`. The failed-board and suspect paths, which would make postings `unknown` rather than `gone`, are shown by `tests/test_memory.py::Assess`.

## Fresh is not true

**164 postings that memory v1 listed as `live` were gone on Dec 6.** Example:

- **`greenhouse/stripe:8393939`, "Product Manager, Finance Operations".**
  - **Memory v1 said:** `status: live`, source `js3/20261201T003105Z-daac8f`, `raw/greenhouse__stripe.attempt1.json`, sha256 `193d3efd…`.
  - **Dec 6 lookup:** absent from today's listing (`raw/greenhouse__stripe.json`, sha256 `846bdac8…`). Status is now `gone`, and `last_seen` stays at 2026-12-01T00:31:05Z.
  - **Why it matters:** **my JS3 shortlist kept this posting for Maya** (score 6). A summary trusting memory would still be recommending it.

More examples are in `runs/demos/fresh-is-not-true.json`.

## Every remembered fact names its source

| field | meaning |
|---|---|
| `source.run`, `source.file`, `source.sha256` | the saved raw response the status was last decided from. For a `gone` posting, this is the *day-2* listing it was missing from. |
| `first_seen`, `first_seen_label`, `seeded` | for replayed postings, "first seen by us (replayed from a saved run)", at the day-1 run's UTC time. **Not** the employer's posting date. |
| `last_seen`, `last_checked_run` | the last run in which the id was in the listing, and the last run that looked at all |
| `reappeared` | the id was `gone` and came back (none in this run; covered by a test) |
| notes: `worker`, `run`, `posting_id`, `kind`, `excerpt`, `excerpt_is: "data"` | who wrote the note, from which run, and posting text kept **as a string, labeled as data** |

The Claude extraction results (pay, sponsorship, remote) are **not** stored in memory as facts. They're in `reports.json` with model, date and check status, and only failed or unverified claims become *notes* (flags).
