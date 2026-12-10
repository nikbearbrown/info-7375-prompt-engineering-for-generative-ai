# BUILD-NOTES.md: JS4 step B (build) and step I (import)

Written by Claude (Opus 5.5, Claude Code) on 2026-12-04 while building against PLAN.md v0.2
(commit `8ed5038e`, sha256 `aa8fbb8d…07ca7`, verified before building) and EXPECTED.md
(commit `99f768b7`, Tushar's predictions, committed before any code). Neither file was edited.
These notes record what was copied, every choice made where the plan is silent, and every
ambiguity. They are build notes, not a sign-off. No network call (other than git) and no
Anthropic API call was made.

## Starting point and local differences

- `agent/` copied from `../js3-filter-tool-score/agent/` at commit `6cb67093`. Before copying,
  `git diff --quiet 6cb67093 -- js3-filter-tool-score/agent` confirmed that the working tree
  matched that commit. The copy was byte-identical (`diff -r`) before any change.
- Changed inherited files:
  - `agent/policy.py`: appended `lookup_url()` and `check_lookup()`. `check_request()` is unchanged.
  - `agent/transport.py`: appended `send_lookup()`.
  - `agent/__main__.py`: replaced. The JS3 CLI wrote `<out>/state.json` without the root lock,
    so `python -m agent` now prints the supervisor commands and exits 2 (choice C2).
- Unchanged inherited files: `approval, budget, claims, config, errors, filter, fixture, fsio,
  limits, loop, postings, providers, sheets, state, text, trace, __init__`.
- New modules: `js4limits, listing_gate, memory, js4io, sharedbudget, js4trace, watchers,
  report, controller, supervisor, importer, offline`.
- Tests copied unchanged from JS3: `conftest.py`, `support.py`, `fixtures/`, `test_budget_retry`,
  `test_content_query`, `test_filter`, `test_permissions`, `test_providers`, `test_state`
  (204 tests, all pass). Not copied: `test_filter_v02`, `test_seed_demo` and `test_loop_exits`.
  They read JS3's own project data (`config/boards.json`, `evidence/runs/…`,
  `checks/independent_count.py`). In the copy they gave 3 failures and 25 errors before any
  change. The test files that need JS3's `tools/`, `checks/` and `audit/` were also left out.
- `config/boards.json` is byte-identical to JS3's `config/js3-boards.json` (Stripe with
  `content: true`, Notion, Linear).
- The JS1 sibling path still works: `agent/filter.py` reads
  `../js1-contract-and-watch/persona/cole-palmer.example.json`. It was used offline for the
  location check.

### `.venv`

`python3.12 -m venv --without-pip .venv` (Python 3.12.10 from
`/Library/Frameworks/Python.framework/Versions/3.12`). The 21 installed distributions were
then copied from JS3's `.venv/lib/python3.12/site-packages`. These include the
`requirements.txt` pins `anthropic==2.3.0` and `pytest==9.2.0` plus their dependencies at the
same versions. **Reason:** `pip install -r requirements.txt` would contact PyPI, and this
build allowed no network calls except git. The result is the same package set, not a fresh
resolver install. pip is not installed in the JS4 venv. If you want a normal install later,
run `.venv/bin/python -m ensurepip && .venv/bin/python -m pip install -r requirements.txt`
yourself; that uses the network.

### `.gitignore`

JS3's `out*/` pattern was changed to `/out/` and `/out-*/`, anchored at the JS4 root. The
unanchored pattern would have hidden every `out/` folder saved under `evidence/`.

## Choices where PLAN.md v0.2 is silent

| # | Choice | Why it is consistent with the plan |
|---|---|---|
| C1 | JS4 limits live in `agent/js4limits.py` (30 attempts, 20 lookups, 120 s, 115 s network stop, 10 s attempt cap, 1 retry after 1 s, 1 conflict re-run, 80% as integer `unique*5 < baseline*4`). JS3's `limits.py`, `budget.py` and `loop.py` are unchanged; nothing in JS4 calls `loop`. `SharedBudget` refuses any caller-supplied higher limit. | "replacing JS3's limits for this assignment only"; no config can raise them |
| C2 | `python -m agent` is disabled (exit 2 with instructions). | "No direct unsupervised … entry point may write shared memory" |
| C3 | Exit codes: inherited 0 finished, 2 error, 3 incomplete, 4 budget-exhausted. New: **5** = root lock held by another supervisor, **6** = child killed or ended without its normal result (incomplete-run record written). A supervisor stop request (`stop-requested`) counts as a budget limit (exit 4, `budget_limit_hit: "stop-requested"`). | PLAN's stop table names outcomes but no numbers |
| C4 | Timing: the supervisor sends SIGTERM at 115 s and SIGKILL at 120 s, both measured from supervisor start. The controller's network window is 115 s from its own start. Its main thread waits up to 118 s (115 + 5 − 2 s margin) for the watchers, then finalizes without them (daemon threads). | "request a stop at 115 seconds … enforce termination by the 120-second deadline without waiting indefinitely" |
| C5 | Root lock: nonblocking exclusive `fcntl.flock` on `out/.js4-root.lock`, opened close-on-exec. The supervisor writes a random token into the lock file and passes it to the child (`JS4_SUPERVISOR_TOKEN`). The controller and importer refuse to start unless the lock is held and the token matches, and every memory commit checks this again. | Supervisor owns the lock; killing the child cannot release it |
| C6 | "Retained Stripe evidence" for the lookup policy = the Stripe IDs in the frozen pre-run memory. Only the exact canonical URL passes: no port, no trailing slash, and an ID matching `[1-9][0-9]*`. | §3 route rule |
| C7 | Lookup candidates = pre-run Stripe IDs absent from a parsed listing (accepted or anomalous) whose status is not already `gone`, sorted numerically, first 20 selected. A **failed** listing yields no lookups, because no "missing" set exists. | §3 "missing Stripe IDs, sorted numerically"; anomalous listings may still resolve individual IDs |
| C8 | After a lookup ends with its retry pending (budget or deadline), the lookup loop stops and the remaining selected IDs are recorded as `unchecked`. | "Unchecked candidates remain unknown" |
| C9 | Duplicate records are compared as canonical JSON with sorted object keys. Key order is not a difference; `1`, `1.0` and `true` all differ, and a missing field differs from `null`. | "Compare parsed JSON values without text normalization" |
| C10 | With no accepted baseline (the import), only the zero-ID rule applies. | 80% needs a previous accepted count |
| C11 | Anomalous or failed listing: **no** listing-based memory change at all. I did not use the plan's optional retention of individual positive observations. Lookup `live`/`gone` still apply to single IDs; a lookup `unknown` changes nothing. | "avoid bulk status changes"; retention is "can be", so omitting it is the simpler option |
| C12 | Accepted listing: an absent ID becomes `unknown` (listing source) unless a lookup said `live`/`gone`. A lookup `unknown` gives `unknown` with the lookup source. An ID that is already `gone` stays `gone`. | "absence alone does not prove gone" |
| C13 | Posting facts = exactly the conflict-comparison fields (Greenhouse `title, location, absolute_url, offices`; Ashby `title, location, secondaryLocations, address, isRemote, workplaceType, jobUrl, applyUrl`), stored as raw JSON values. "Changed" means any of these differs, including present vs missing. | "posting facts used by the agent"; one field set for both rules |
| C14 | `status` and `last_seen` are replaced on every new observation, and the old fact moves to `history`. A posting fact is replaced only when its value changes. | "old observation remains traceable" |
| C15 | Diff categories: `new`, `still_present` (pre-run live), `reappeared` (pre-run gone/unknown), `absent`, `confirmed_gone`, `lookup_live`, `unresolved`, `previously_gone_absent`, `changed`. | §2 list plus "reappeared, not new" |
| C16 | Both watchers start from the same frozen pre-run memory, so in a normal run with two successful watchers the second commit is **always** rejected once and then re-read and merged. Each run's trace will show one `memory-reject` and one `memory-reread`. | §6 premortem; one re-read allowed |
| C17 | A watcher with no observation at all (every listing not attempted, no lookups) submits nothing. | Nothing to record |
| C18 | Import observation time = the UTC run start encoded in the run ID (`2026-11-22T04:28:28Z`). JS3's trace stores elapsed seconds only; each board's fetch offset is kept in the manifest (`fetch_elapsed_s`). The import time is stored separately and is never used as an observation time. | "preserve that timestamp and record the import time separately" |
| C19 | Import scope = the `live-text-1` run only (postings and board counts). JS3 claims are **not** imported into memory, because step I names only that run. The sponsorship checker reads `claims-v1.jsonl` directly. That file has **no claim-ID field**, so a claim is located by line number and index. | User step 6; PLAN §5 "Imported claims will retain their JS3 claim IDs" has nothing to retain |
| C20 | Imported facts point to `../js3-filter-tool-score/evidence/runs/live-text-1/…`. The manifest records each file's SHA-256, and step I copies the source files under `evidence/import/`. | Sibling path plus hashes; the copy survives extraction |
| C21 | Source label `import:JS3` is reserved for `run-20261122T042828Z-07c6f0`. Any other imported run is labeled `import:synthetic-fixture`. | A fixture must never look like JS3 evidence |
| C22 | `memory.json` is JSON with `indent=1` and sorted keys. Snapshots are created exclusively (temp file, then hard link, which fails if the file exists) and are made read-only (0444). | "immutable snapshot" |
| C23 | The startup check also refuses a leftover `.memory.json.*.tmp`, unexpected files in `memory/`, and non-contiguous snapshots. Older snapshots are not re-parsed. | "inconsistent version history stops writes" |
| C24 | The output root must not be inside JS3. It is not restricted to JS4, so offline tests can use temporary roots. The CLI default is `js4-plan-evidence-memory/out/`, and each supervisor record names the root. | §1; step S "paths stay inside JS4" is met by the default and recorded |
| C25 | The summary reports `new` per board and no total. | Keeps the planted-error field unambiguous |
| C26 | `--offline-fixtures` (supervisor and controller) answers from a manifest and labels the run mode `offline-fixture (SYNTHETIC)`. A `hang` answer simulates a DNS lookup that never returns. | Needed to test the kill path offline |
| C27 | Ashby "US" for the location check = `addressCountry` exactly `"United States"`, the only US spelling in the saved data. | No normalization rule in the plan |
| C28 | The location check takes G3 from `python -m agent.filter --rules v0.2`. The filter only reads **JS3-format** run folders, so running it on a JS4 run at step V will need a small adapter. **Open item.** | Plan does not say how G3 reaches a JS4 run |
| C29 | The summary checker compares `elapsed_s` with the trace's `finalize` event, compares `limits.*` with PLAN's constants, recomputes `exit` and `exit_code`, and treats any numeric field it cannot recompute as UNVERIFIED (exit 1). | "Recompute every reported numeric result" |
| C30 | Trace: one JSON line per event, appended and fsynced under one lock. | Killed runs keep their trace |

## Ambiguities in EXPECTED.md (implemented the plan; not reinterpreted)

- **A1, case 11.** The prediction does not say whether `1234567` is in the retained Stripe
  evidence. PLAN §3 requires it to be. The case test passes `1234567` as retained and gets
  *allowed*. A Claude-written test shows the same URL is *denied* when the ID is not retained.
- **A2, case 16.** "The exact grace period and numeric exit codes must follow PLAN.md's stop
  table". The stop table contains no numbers. Codes 5 and 6 and the 118 s controller wait are
  my choices (C3, C4), not plan values.
- **A3, case 6.** "Refused … before network requests or memory updates" is shown by refusal
  before any child process starts (no run folder created, memory hashes equal). In the extra
  *during-import* demonstration, the memory hashes differ before and after the competitor.
  That change is the holder's own importer writing v1 at the same time, not the competitor.
- **A4, case 18** belongs to step V, so it is skipped in the suite and marked pending.

## Plan conflicts

None blocked any part of the build. Two documentary notes, not edited:
PLAN.md still says "v0.2 commit and timestamp: **pending**" although v0.2 is commit
`8ed5038e`. PLAN's opening section ("What I am building") says Python and test versions go in `README.md`; I recorded them here
and left README for step H.

## Findings from the offline checks on saved JS3 evidence (not EXPECTED cases)

- **Sponsorship quotes:** all 17 sponsorship claims in `claims-v1.jsonl` have **empty quotes**,
  so there was nothing to check. The checker says "NOTHING TO CHECK" and does not report PASS.
- **Location (G3 v0.2 vs structured fields), JS3 baseline:** Notion: 170 of 170 agree. Linear:
  15 agree, 17 have G3 unknown. Stripe: 333 agree, **3 disagree**, 25 have G3 unknown with a
  US office, and 416 are unresolved (no `US` office). The 3 disagreements have `location.name`
  values `Toronto, Canada` (7943804), `San Francsico` [sic] (8317306) and `Toronto` (8112043),
  each with office `US`. Whether these are G3 errors is your call; I did not change G3.
