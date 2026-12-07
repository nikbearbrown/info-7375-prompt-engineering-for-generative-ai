# Job-Search Agent 4: plan, evidence, memory

Tushar Patel · INFO 7375 · Fall 2026

JS4 extends my JS3 job-search agent so that it:

- remembers postings across days in a versioned shared memory;
- checks the claims it reports against saved evidence with separate checkers;
- lets two watchers (Greenhouse for Stripe, Ashby for Notion and Linear) update that memory
  without silently overwriting each other.

The persona is still Cole Palmer, the fictional job seeker from JS1. JS3's frozen v0.2 filter
is unchanged.

**Starting point:** `../js3-filter-tool-score/agent/` at commit `6cb67093`, copied
byte-identical and then extended. The local differences are listed in
[BUILD-NOTES.md](BUILD-NOTES.md#starting-point-and-local-differences).

**Plan and predictions:**
- [PLAN.md](PLAN.md): v0.1 is commit `20836137`, v0.2 is commit `8ed5038e`.
- [EXPECTED.md](EXPECTED.md): my predictions, commit `99f768b7`, made before any code.

**Note on PLAN.md:** its review record still says "v0.2 commit and timestamp: **pending**". The
v0.2 commit is `8ed5038e` (2026-11-30T16:18:22−05:00). The plan has not been edited since that
commit; the PLAN.md sha256 at that commit is `aa8fbb8d5499d1767b9b3718dfccacce172b23d671b6b28f7d00e70ff2b07ca7`.

## Language and toolchain

| Item | Version |
|---|---|
| Language | Python 3.12.10 (runtime code uses the standard library only) |
| Test runner | pytest 9.2.0 |
| Pinned packages | 21, all listed in [requirements.txt](requirements.txt). `anthropic==2.3.0` is inherited from JS1/JS3; JS4 makes no API call. |
| OS | macOS 26.6.2 (build 25G83) |
| git | 2.52.0 |
| Claude Code | 2.1.336 (version at write-up); commits name Claude Opus 5.5 |

The build's own `.venv` was created offline, without pip (see
[BUILD-NOTES.md](BUILD-NOTES.md#venv)). A normal install uses the network.

## Commands

Run all commands from this folder.

```bash
# install (network: PyPI)
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt

# offline test suite (sockets blocked in-process; no keys needed)
.venv/bin/python -m pytest -v

# offline synthetic demonstrations of EXPECTED cases 1-17
# Warning: this REWRITES evidence/expected-cases/ and evidence/checks/{location-js3-live-text-1,sponsorship-quotes-js3-claims-v1.txt}
.venv/bin/python -m demos.run_expected_cases /tmp/js4-demo-scratch

# step I: import JS3's saved live run as memory v1 (offline; only into an empty out/)
.venv/bin/python -m agent.supervisor import --source ../js3-filter-tool-score/evidence/runs/live-text-1
.venv/bin/python checks/import_recount.py ../js3-filter-tool-score/evidence/runs/live-text-1 out --expect 777,170,32

# steps S, G, A: one live run (network: the three boards and up to 20 Stripe lookups)
.venv/bin/python -m agent.supervisor live --config config/boards.json
#   exits: 0 finished, 2 error, 3 incomplete, 4 budget-exhausted, 5 output root locked, 6 killed or did not finish
#   outputs: out/runs/<run-id>/, out/memory.json, out/memory/v{n}.json, out/supervisor/<run-id>.json
```

### Step V checks

These are offline. Each one is shown on the preserved live copy; for a fresh run, use
`out/runs/<run-id>` instead.

```bash
R=evidence/runs/live-day2/run-20261204T175113Z-77684b
M=evidence/runs/live-day2
.venv/bin/python checks/summary_check.py $R                                # summary recompute, clean control
.venv/bin/python checks/new_count.py $R                                    # new-to-JS4-memory recount
.venv/bin/python checks/stripe_liveness.py $R                              # Stripe liveness A (listing) / B (lookup)
.venv/bin/python checks/ashby_membership.py $R $M/memory/v3.json           # Ashby membership
.venv/bin/python checks/gate_report.py $R                                  # listing gate per board
.venv/bin/python checks/memory_history.py $R $M/memory $M/memory.json      # rejected write, merge, versions
.venv/bin/python evidence/checks/live-day2/two-day-recount.py evidence/import/source-js3-live-text-1 $R $M/memory/v3.json
# planted error (EXPECTED case 18): corrupt a COPY, then check the copy and the original
.venv/bin/python checks/summary_check.py $R --summary evidence/checks/live-day2/planted-error/summary-CORRUPTED-stripe-new-79-to-80.json
.venv/bin/python checks/summary_check.py $R --summary $R/summary.json
```

### Checks on saved JS3 evidence

```bash
.venv/bin/python checks/sponsorship_quotes.py ../js3-filter-tool-score/evidence/claims/claims-v1.jsonl ../js3-filter-tool-score/evidence/claims/raw
.venv/bin/python checks/location_check.py --listing ../js3-filter-tool-score/evidence/runs/live-text-1/raw/greenhouse/stripe/attempt-1.raw \
    --provider greenhouse --board greenhouse/stripe --g3 evidence/checks/location-js3-live-text-1/g3-results.jsonl
```

For Notion and Linear, run the same location command with `--provider ashby`, the matching
board and the matching raw file.

## What ran, and when

| When (UTC) | What | Kind | Evidence |
|---|---|---|---|
| 2026-11-22T04:28:28Z | JS3 live fetch `run-20261122T042828Z-07c6f0` (Stripe 777, Notion 170, Linear 32) | **live (JS3)**, reused as the day-1 baseline | [evidence/import/source-js3-live-text-1/](evidence/import/source-js3-live-text-1/) |
| 2026-11-30 | PLAN v0.1, Claude chat review R1–R5, Claude Code check, PLAN v0.2 | documents | [evidence/review/](evidence/review/) |
| 2026-12-04, by 17:41:00Z | Step B: EXPECTED cases 1–17 and the offline suite (275 passed, 1 skipped) | **synthetic / offline** | [evidence/expected-cases/](evidence/expected-cases/), [evidence/test-runs/js4-step-b-full-suite.txt](evidence/test-runs/js4-step-b-full-suite.txt) |
| 2026-12-04 (step B) | Location and sponsorship checkers on saved JS3 evidence | **offline**, reads live JS3 data | [evidence/checks/location-js3-live-text-1/](evidence/checks/location-js3-live-text-1/), [sponsorship](evidence/checks/sponsorship-quotes-js3-claims-v1.txt) |
| 2026-12-04T17:43:44Z | Step I: supervised import as memory v1 | **offline** import of the saved live data | [evidence/import/](evidence/import/) |
| 2026-12-04T17:51:13Z | Day-2 run `run-20261204T175113Z-77684b`, run by me in Terminal (exit 0, 23 attempts, 2.73 s, memory v3) | **live** | [evidence/runs/live-day2/](evidence/runs/live-day2/) |
| 2026-12-04, 17:52–17:54Z | Step V checks, two-day diff, planted error (case 18), suite (275 passed, 1 skipped) | **offline**, on the live evidence | [evidence/checks/live-day2/](evidence/checks/live-day2/), [evidence/diff-day1-day2.md](evidence/diff-day1-day2.md) |
| 2026-12-04T18:21:24Z | Final suite: 279 passed, 0 skipped (case 18 now runs offline on the committed live copy) | **offline** | [evidence/test-runs/js4-final.txt](evidence/test-runs/js4-final.txt) |

No JS4 step made a Claude API call.

## What JS4 improves over JS3

JS3's state ([agent/state.py](agent/state.py), unchanged from JS3) was `out/state.json`:

- a map from board to a sorted list of seen IDs;
- append-only ("IDs are only ever added");
- written with one plain replace and no version check, so if two writers ever overlapped, the last one would win;
- no dates, no status and no source.

JS3 could say an ID was seen before. It could not say when, from what evidence, or whether
the posting was still open.

Under JS3's rules, the day-2 run would have left 777 + 79 = 856 Stripe IDs, 186 Notion IDs
and 33 Linear IDs (1,075 in total), with nothing marking any of them as gone or unconfirmed.
Here is what JS4 recorded for the same two days:

| | JS3 state | JS4 memory (v3, after the live day-2 run) |
|---|---|---|
| Records | 1,075 bare IDs (by JS3's rules) | 1,075 posting records with `first_seen`, `last_seen`, `status` and facts |
| Status | none | 955 `live` (listing), 100 `unknown` (absent from an accepted listing, not confirmed), 20 `gone` (HTTP 404 from the Stripe single-job lookup) |
| Dates and sources | none | Every fact carries a value, source (`import:JS3`, `listing:<run>` or `lookup:<run>`), observation time and evidence path. 979 `first_seen` facts come from `import:JS3` (2026-11-22) and 96 from the 2026-12-04 listing. |
| History | none; IDs only ever added | 1,867 history entries keep every replaced observation with its original source |
| Concurrent writes | last writer wins | Versioned commits under a lock. In the live run the Greenhouse write based on v1 was **rejected** (current version 2), re-read and merged into v3, with 0 postings lost |
| Versions | one file, overwritten | `memory/v1.json` → `v2.json` → `v3.json`, immutable, with sha256 `1947f37a…`, `41044c3d…`, `3df99478…` |
| Changed posting fields | not tracked | 24 Stripe and 3 Notion postings with changed title, location, offices or address |
| Bad listings | a 0-job response would have counted as "0 new" | Listing gate: anomalous listings give no aggregate diff and no bulk status change (offline cases 7, 8 and 10) |
| Removal | not observable | 20 Stripe postings that were live in v1 are confirmed gone by 404 on 2026-12-04, with the lookup file as evidence |

## Deliverables

| File | What it is |
|---|---|
| [PLAN.md](PLAN.md) | Plan v0.2 (commit `8ed5038e`) |
| [EXPECTED.md](EXPECTED.md) | My predictions before code (commit `99f768b7`) |
| [RESULTS.md](RESULTS.md) | Results: memory versions, stale writes, diff, removals, premortem, injection, gate, planted error |
| [EVIDENCE-MATRIX.md](EVIDENCE-MATRIX.md) | Claims, checks, failures caught, results and limits |
| [SOURCES.md](SOURCES.md) | Provenance (DRAFT) |
| [BUILD-NOTES.md](BUILD-NOTES.md) | Build choices C1–C30 and ambiguities A1–A4 |
| [evidence/expected-vs-actual.md](evidence/expected-vs-actual.md) | Every EXPECTED case: prediction, actual result, match |
| [evidence/diff-day1-day2.md](evidence/diff-day1-day2.md) | Two-day diff, each count traced to a file |
| [evidence/runs/live-day2/](evidence/runs/live-day2/) | The preserved live run, memory v1–v3, supervisor record and [MANIFEST.json](evidence/runs/live-day2/MANIFEST.json) |
| [evidence/checks/live-day2/](evidence/checks/live-day2/) | Step V checker outputs, [fresh-is-not-true.json](evidence/checks/live-day2/fresh-is-not-true.json), [planted-error/](evidence/checks/live-day2/planted-error/) |
| [evidence/import/](evidence/import/) | Import manifest, recount, hashes and a copy of the JS3 source |
| [evidence/expected-cases/](evidence/expected-cases/) | Synthetic/offline outputs for EXPECTED cases 1–17 |
| [evidence/checks/location-js3-live-text-1/](evidence/checks/location-js3-live-text-1/) and [sponsorship-quotes-js3-claims-v1.txt](evidence/checks/sponsorship-quotes-js3-claims-v1.txt) | Checks on saved JS3 evidence |
| [evidence/review/](evidence/review/) | Claude chat review of v0.1 and the Claude Code check of v0.2 |
| [evidence/test-runs/](evidence/test-runs/) | Suite outputs (step B, step V, final) |
| [agent/](agent/), [checks/](checks/), [demos/](demos/), [tests/](tests/), [config/boards.json](config/boards.json), [requirements.txt](requirements.txt) | Code, independent checkers, synthetic demonstrations, tests, board config, pins |
