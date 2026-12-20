# Memory with a revision rule (Step 2.2, Chapter 12)

The seen-postings state is shared memory: `data/js4/memory/v<NNNN>.json`, one immutable file per
version, and `writes.jsonl`, a log of every write attempt. The rules are PLAN.md §1 M1–M7; the code
is `src/job_search_agent/js4/memory.py`.

## Versions

| Version | Writer | Based on | What it is |
|---|---|---|---|
| v0001 | `seed` (S0) | — | the four saved 2026-11-11 lists (JS2 live run), 1,132 postings, every fact `seeded_from_saved` |
| v0002 | `ashby` | v0001 | day 1 (live, 2026-11-30 00:51 UTC): Ramp and Linear |
| — | `gh` | v0001 | **rejected as stale** at 00:51:56: v0002 already existed. Kept as `memory/rejected/v0002.gh.2026-11-30T00-51-50Z.json` |
| v0003 | `gh` | v0002 | the same records re-applied on top of v0002 (M2), 00:51:56 |
| v0004 | `ashby` | v0003 | day 2 (live, 2026-11-30 21:33 UTC): Ramp and Linear |
| — | `gh` | v0003 | **rejected as stale** at 21:33:45: v0004 already existed. Kept as `memory/rejected/v0004.gh.2026-11-30T21-33-15Z.json` |
| v0005 | `gh` | v0004 | the same records re-applied on top of v0004 (M2), 21:33:45 |

`writes.jsonl` lines for day 1, as written:

```text
{"base_version": 0, "result": "accepted", "target": "v0001.json", "writer": "seed", ...}
{"base_version": 1, "result": "accepted", "target": "v0002.json", "writer": "ashby", ...}
{"base_version": 1, "kept_as": "rejected/v0002.gh.2026-11-30T00-51-50Z.json", "result": "stale_write_rejected", "target": "v0002.json", "writer": "gh", ...}
{"base_version": 2, "result": "accepted", "target": "v0003.json", "writer": "gh", ...}
```

This stale write was not staged: on the first live day both watchers read v0001, Ashby (two
requests) finished first, and gh (seventeen requests) lost the race. The forced version is in
`docs/js4/PREMORTEM.md`.

**Why the rejection is atomic.** The check "is v0002 still free?" and the write are one operation:
`os.link(tmp, "v0002.json")` fails with `FileExistsError` if the name exists. There is no
check-then-write gap for another process to fall into. `tests/js4/test_memory.py::
test_two_processes_interleaved_exactly_one_wins` runs two real processes that both read the same
version behind a barrier and then write; in all ten rounds exactly one is accepted.

## Every remembered fact names its source

A posting record, from v0003 (`greenhouse/stripe/6606581`, shortened):

```json
"title":      {"value": "Full Stack Engineer, Money as a Service", "source": "seed:ba35c1f96d598942", "as_of": "2026-11-11T01:26:35.327008+00:00"},
"last_listed":{"value": "2026-11-11T01:26:35.327008+00:00",        "source": "seed:ba35c1f96d598942", "as_of": "2026-11-11T01:26:35.327008+00:00"},
"status":     {"value": "gone",                                     "source": "gh:c29c7100e75dce32",   "as_of": "2026-11-30T00:51:51+00:00"},
"gone_signals":{"value": "list+per-job",                            "source": "gh:c29c7100e75dce32",   "as_of": "2026-11-30T00:51:51+00:00"}
```

and the two sources it names, from the same file's `sources` table:

```json
"seed:ba35c1f96d598942": {"kind": "seeded_from_saved", "path": "data/watch/boards/greenhouse-stripe/live/runs/2026-11-11T01-26-35Z/raw/greenhouse-stripe.json",
                          "sha256": "485560b8…", "status": 200, "fetched_at": "2026-11-11T01:26:35.327008+00:00", "complete": true, ...}
"gh:c29c7100e75dce32":   {"kind": "check", "check": "K1 per-job", "url": "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/6606581",
                          "status": 404, "at": "2026-11-30T00:51:51+00:00"}
```

Source kinds: `seeded_from_saved` (S0), `live_fetch` (a day's list), `check` (a K1 lookup),
`derived` (the filter and claims, naming the fetch they came from), and `seeded_replay` (the
premortem copy only). `memory.validate` refuses any version in which a fact names a source that is
not in the table.

## Fresh is not true

`greenhouse/stripe/6606581`, "Full Stack Engineer, Money as a Service": v0001 says `listed`, as of
2026-11-11 01:26 UTC, from the saved list. On day 1 it was not on Stripe's list, and the per-job
lookup returned **404**, so v0003 says `gone`, citing that request. Day 1's diff lists **208**
postings that the memory remembered as listed and that were missing or gone (15 Greenhouse
confirmed gone by 404, 170 Greenhouse missing and not yet checked because of the budget, 23 Ashby
missing). All 208 had an `as_of` older than 24 hours. The report lists each with "memory said listed
as of <time>" next to what was found and counts how many were older than 24 hours; it never calls
them live. (It does not print the exact M5 wording "not re-checked"; see PLAN.md §6.)

## The diffs

- **Seeded → day 1** (v0001 → v0003; the first is a saved earlier response, labelled seeded):
  `data/js4/days/2026-11-30/2026-11-30T00-51-50Z/diff.json`. Stripe: 154 new, 15 now gone, 147 now
  missing. Figma: 19 new, 23 now missing. Ramp: 27 new, 20 now missing. Linear: 3 now missing.
- **Day 1 → day 2** (live, 2026-11-30 21:33 UTC, about 20 h 41 min after day 1; v0003 → v0005):
  `data/js4/days/2026-11-30/2026-11-30T21-33-15Z/diff.json`. Stripe: 9 new, 2 relisted, 15 now gone
  (per-job 404), 16 now missing. Figma: 6 now missing. Ramp: 20 now gone, 1 now missing. Linear: 3 now
  gone. The report lists 23 postings that memory said were listed (as of 2026-11-30 00:51 UTC) and
  that day 2 found missing; 0 of those `as_of` values were older than 24 hours.
- **Fresh is not true, day 2.** *Ashby:* `ashby/ramp/13fe8467-b624-4f30-8aad-af441dfb1797`,
  "Technical Consultant, Strategic, Oracle Cloud": v0001 said listed (as of 2026-11-11 01:26 UTC);
  day 1 did not find it on Ramp's list (`missing`, as of 2026-11-30 00:51 UTC); day 2 did not find it
  either, so v0005 says `gone`, as of 21:33 UTC, `gone_signals` = `single_source`, citing Ramp's
  list fetch (`live_fetch`, status 200). Ashby has no per-job endpoint on the allowed host, so this
  rests on two absences from one source. *Greenhouse:* `greenhouse/stripe/7955056`, "Technical Account
  Manager - GCN": v0001 said listed (as of 2026-11-11 01:26 UTC); day 1 had it `missing` (not
  checked, per-job budget); day 2 checked it: `GET .../boards/stripe/jobs/7955056` returned **404**,
  so v0005 says `gone`, as of 21:33 UTC, `gone_signals` = `list+per-job`, citing that request.
