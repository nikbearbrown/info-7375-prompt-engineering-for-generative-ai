# JS4 memory

## Versioned files and sources

| File | Contents |
|---|---|
| `seen.json` | Posting records keyed by `<ats>:<board>:<id>`. Each has title, location, status, first and last seen times, and source labels. The file also keeps the latest accepted capture per board. |
| `notes.json` | Posting text for kept jobs and check observations for posting claims, including sampled IDs. Each observation has a claim ID, status, and source. |

Each file has its own version. The snapshots and write log show the same version sequence for both files in these runs. [Snapshots](state/js4/versions/) · [Write log](state/js4/writes.jsonl)

| Version | `seen.json` | `notes.json` |
|---|---|---|
| v0 | Empty baseline before the day 1 writers | Empty baseline before the day 1 writers |
| v1 | Day 1 SEEDED, OpenAI commit | Day 1 SEEDED, OpenAI commit |
| v2 | Day 1 SEEDED, Stripe merged commit | Day 1 SEEDED, Stripe merged commit |
| v3 | Day 2 LIVE, OpenAI commit | Day 2 LIVE, OpenAI commit |
| v4 | Day 2 LIVE, Stripe merged commit | Day 2 LIVE, Stripe merged commit |

Excerpt from `greenhouse:stripe:5601879` in the real [seen file](state/js4/seen.json). This table shows selected fields from the record.

| Fields | Saved value |
|---|---|
| `title`, `status` | `Data Scientist`, `missing` |
| `first_seen`, `last_seen` | Both `2026-11-08T234257Z` |
| `source.mode`, `source.fetched_at` | `LIVE`, `2026-12-06T183700Z` |
| `source.raw_file` | [LIVE Stripe list](runs/js4-2026-12-06T183700Z/raw/stripe.json) |
| `first_seen_source`, `listed_source` | Both refer to the day 1 `SEEDED` replay and its [Stripe seed pointer](runs/js4-2026-12-06T183647Z/raw/stripe.seed.json). |

Every source label includes `run`, `mode`, `fetched_at`, `raw_file`, and `url`. In seen memory, `source` backs the current status. For a missing record, `listed_source` backs the carried title, location, and last sighting. `first_seen_source` backs the first sighting. In notes, `source` marks the latest update, `posting_text_source` backs the stored text, and `observations[].source` labels each check observation. The claim ID leads back to the check and its evidence.

## Stale-write rejection

Both watchers prepare their updates from the same starting versions. When both boards commit with the gate on, the second writer's first attempt for each file is stale. Under the lock, it rereads the file and merges only its board's update. This is the designed path. The premortem failure is the lost update when the gate is off. [Writer code](job_agent/js4/watchers.py)

| Run | Writer | Files | Expected | Actual | Result | Reason |
|---|---|---|---:|---:|---|---|
| Day 1 SEEDED | OpenAI | `seen.json`, `notes.json` | 0 | 0 | committed | `version_match` |
| Day 1 SEEDED | Stripe | `seen.json`, `notes.json` | 0 | 1 | rejected | `stale_write` |
| Day 1 SEEDED | Stripe | `seen.json`, `notes.json` | 1 | 1 | committed | `merged` |
| Day 2 LIVE | OpenAI | `seen.json`, `notes.json` | 2 | 2 | committed | `version_match` |
| Day 2 LIVE | Stripe | `seen.json`, `notes.json` | 2 | 3 | rejected | `stale_write` |
| Day 2 LIVE | Stripe | `seen.json`, `notes.json` | 3 | 3 | committed | `merged` |

Each table row represents one write log row per file. [Real-state write log](state/js4/writes.jsonl) · [Recomputed facts](evidence/js4/facts.txt)

## Two-day diff

Day 1 was a **SEEDED replay** of the saved 2026-11-08 board responses. Day 2 fetched the boards **LIVE** on 2026-12-06. The seen diff compares the listed IDs in v2 and v4. [Day 1 capture](evidence/raw/2026-11-08T234257Z/) · [Day 2 diff](runs/js4-2026-12-06T183700Z/diff.json)

| Board | Added to list | Missing from list |
|---|---:|---:|
| Stripe | +198 | −214 |
| OpenAI | +266 | −198 |

## Fresh is not true

`listed` means “in the list at `fetched_at`.” The SEEDED v2 snapshot listed these Stripe jobs from the 2026-11-08 capture. The 2026-12-06 live Stripe list lacked all three, and each detail GET returned HTTP 404. The two listed controls returned HTTP 200 with their own IDs. These responses show what the API returned at capture time. Whether a job accepts applications is a separate question. [Day 1 snapshot](state/js4/versions/seen.v2.json) · [Live detail responses](runs/js4-2026-12-06T183700Z/detail/)

| Stripe ID | Saved title | Live detail |
|---|---|---|
| `5601879` | Data Scientist | [404](runs/js4-2026-12-06T183700Z/detail/stripe-5601879.json) |
| `6606581` | Full Stack Engineer, Money as a Service | [404](runs/js4-2026-12-06T183700Z/detail/stripe-6606581.json) |
| `6717520` | Software Engineer, Payments and Risk | [404](runs/js4-2026-12-06T183700Z/detail/stripe-6717520.json) |
| `5416444`, `5601881` | Listed controls | [200](runs/js4-2026-12-06T183700Z/detail/stripe-5416444.json), [200](runs/js4-2026-12-06T183700Z/detail/stripe-5601881.json) |

## Old capture refused even with matching versions

The SEEDED scratch run replayed the 2026-11-08 capture over a **copy** of real state. The version gate alone would have accepted the writes. The capture-time gate refused them because each board already had a newer capture. The seen diff stayed at v4 with no changes. [Review counterexample](PLAN.md#counterexample-that-changed-the-plan) · [Scratch log](state/js4-scratch/old-over-new/writes.jsonl) · [Run diff](runs/js4-2026-12-06T183729Z/diff.json)

| Board | File | Expected | Actual | Result |
|---|---|---:|---:|---|
| Stripe | `seen.json` | 4 | 4 | rejected, `stale_data` |
| Stripe | `notes.json` | 4 | 4 | rejected, `stale_data` |
| OpenAI | `seen.json` | 4 | 4 | rejected, `stale_data` |
| OpenAI | `notes.json` | 4 | 4 | rejected, `stale_data` |

## Two workers, one notes file

Stripe uses Greenhouse and OpenAI uses Ashby. These are different companies and different applicant tracking systems, so the watchers get different data. The watcher threads share the same code, the same rule, and the same notes file. They use no model. They give no second opinion on any posting, and agreement would say nothing about correctness. This setup tests concurrency, which is how two workers update the same files when their work overlaps.

## Premortem trigger

The [premortem](PREMORTEM.md) was committed in `1ec566c` at 13:23 ET on 2026-12-06, before the code commit `ad0c202` and the run commit `bfb937d`. Where the prediction came from: the plan review's point 13 said the premortem must name a failure and suggested a lost update with the version check turned off by a test-only flag; I chose that one. The trigger made both watchers prepare from v0 and let Stripe commit before OpenAI. Both runs used SEEDED data in scratch state (folders `premortem-off` / `premortem-on`; PREMORTEM.md said `premortem`, one folder per gate was needed).

| Run | What the log showed | What survived |
|---|---|---|
| Gate off | Each file had two `committed` rows with expected 0. Stripe saw actual 0, and OpenAI saw actual 1. | Stripe's notes keys disappeared as predicted. Stripe's seen records also disappeared. My prediction only named `notes.json`, but the test-only flag turns the gate off for both files, so losing `seen.json` too should have been predicted: my prediction was incomplete, not the design surprising. The Stripe diff showed 0 added. [Log](state/js4-scratch/premortem-off/writes.jsonl) · [Trigger output](evidence/js4/premortem_gate_off.txt) · [Diff](runs/js4-2026-12-06T183714Z/diff.json) |
| Gate on | For each file, OpenAI's expected 0 / actual 1 write was rejected as `stale_write`. The expected 1 / actual 1 retry committed as `merged`. | Both boards were present in both files. The lock let the writer reread and merge its own updates before saving. [Log](state/js4-scratch/premortem-on/writes.jsonl) · [Trigger output](evidence/js4/premortem_gate_on.txt) · [Diff](runs/js4-2026-12-06T183715Z/diff.json) |

The crash between the two file commits was **not triggered** in a run. The closest evidence is the test `test_snapshot_written_before_failed_rename_is_reported`: it makes the rename fail after the snapshot is written and checks that the run reports the snapshot as not confirmed. That covers one file, not a crash between `seen.json` and `notes.json`.

## Injection demo

The **SIMULATED scratch run used a fake fetcher with made-up responses** (no network). A first version of this demo also planted `fetched=99` and labeled its memory sources `LIVE`; a blind grading pass caught that the label was wrong, so the code now labels any fake-fetcher capture `SIMULATED`, the demo no longer plants a count, and the demo was run again. The notes stored the instruction from the posting only as a `posting_text` JSON string. The summary displayed it inside a fence that the embedded backticks could not close. The fake fetcher recorded only the expected board and detail calls. JS4 never sends notes to a model. [Demo output](evidence/js4/injection_demo.txt) · [Scratch notes](state/js4-scratch/injection/notes.json) · [Summary](runs/js4-2026-12-06T193800Z/summary.md)
