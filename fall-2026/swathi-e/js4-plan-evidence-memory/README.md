# JS4 — The Plan, the Evidence, and the Memory

JS4 extends my JS3 job-search agent (source: JS3 commit `c2e624eed28e441adfd9d7fce69168f7247529b0`) so that it follows a reviewed plan before it acts, checks the claims it makes against independent evidence, and remembers postings across days in versioned memory. It watches Databricks and Stripe (Greenhouse) and Plaid (Ashby) for the fictional job seeker Priya Nair, never applies, emails or logs in, and uses no language model while it runs. The plan is `PLAN.md` (Version 2.3), the claims and checks are in `EVIDENCE-MATRIX.md`, and my predictions are in `PREDICTIONS.md` and `PREMORTEM.md`.

- **Language and toolchain:** Python 3 (developed with 3.12), standard library only; Git; macOS. No language model is used at run time.
- **Platform:** the file locks use `fcntl`, so memory and notes need a POSIX system (macOS or Linux).
- **Started from:** my JS3 project. Reused JS3 code is in `agent/js3/` (see `PROVENANCE.md`); only `agent/filter_adapter.py` imports it.

## Rubric map

| Requirement | Where |
|---|---|
| Plan written before the run, with steps, inputs, outputs, permissions, an acyclic and executable order, evidence on every edge, stop and refusal paths, budgets | `PLAN.md` sections 2-4, 8, 9 (Version 1 `9d81c4b3`, committed before any JS4 code or run) |
| Review, verified by me, and the counterexample that changed the plan | `REVIEW.md` (first reviewer: Claude Chat); counterexample R1 (a failed or empty board fetch would look like every posting disappeared) led to the per-board completeness gate: `PLAN.md` section 15 |
| Later findings that reopened decisions, logged rather than hidden | `PLAN.md` section 15 (Versions 2.1, 2.2, 2.3); `TERMS-GATE.md`; "Findings after implementation" below |
| Tool evidence matrix: every consequential claim, the check that supports it, the failure it catches, why it fails differently | `EVIDENCE-MATRIX.md` |
| Checks run (at least three) | K1 liveness, K2 quotes, K3 location, K4 reconciliation: "Offline run results" and "Live run results" below; reports in `evidence/runs/` |
| Planted error caught (42 in the raw data, 99 in the summary) | `fixtures/planted_summary_42_vs_99.json`; run 3 report `evidence/runs/c5-run-3-planted-42-vs-99/`; `tests/test_reconcile.py` |
| Memory with a version and a revision rule | `agent/memory.py`; `PLAN.md` section 6; `state/state.json`, `state/history.jsonl` (versions 1-5) |
| Stale write rejected | `evidence/runs/c5-stale-write-demo/` and `evidence/runs/c8-two-worker-demo/`; `state/rejections.jsonl`; `tests/test_memory.py` |
| Two-day diff | Plaid November 17 → 19 (replay of saved responses): `evidence/runs/c5-run-2-replay-plaid-2026-11-19/`; Databricks and Stripe November 17 → 28 (live): `evidence/runs/c7-live-2026-11-28/` |
| Fresh is not true | Live run: 85 Databricks and 104 Stripe postings remembered as listed on November 17 were absent on November 28; 4 direct lookups returned 404 after a passing positive control ("Live run results" below) |
| Every remembered fact labelled with its source | Replay label, "live (timestamp)", "planted error (ID)" and seeded fixture labels (`PLAN.md` section 10); `source_ref` on every memory entry in `state/state.json` |
| Two workers, one notes file | Greenhouse and Ashby watchers writing `notes/notes.jsonl`; `tests/test_two_workers.py`; `evidence/runs/c8-two-worker-demo/` |
| Independence discussed honestly | `PLAN.md` section 7 (independent at the source level, not independent opinions); `EVIDENCE-MATRIX.md` section 3 |
| Premortem written before the failure, then the failure triggered | `PREMORTEM.md` (commit `92e94a96`) before the test and demonstration (commit `911980b6`); "Two workers" below |
| Injection treated as data | `tests/test_injection.py`, `tests/test_injection_scored.py`, `fixtures/injection_pair_scored.json`; posting text only inside the notes' `data` string (`agent/notes.py`) |
| Sign-off and driver's seat | `SIGNOFF.md` |
| Sources and AI contributions; reused code | `SOURCES.md`; `PROVENANCE.md` |
| Friction log | `FRICTIONAL.md` |

## How to run

From this folder (`fall-2026/swathi-e/js4-plan-evidence-memory/`). The tests and all offline runs make no network request.

Tests (offline; network blocked; temporary folders only):

```bash
python3 -m unittest discover -s tests -v
```

The four offline runs (already run; run 1 refuses to start once `state/state.json` exists):

```bash
python3 -m agent.run replay --run-id c5-run-1-replay-2026-11-17 --collected 2026-11-17 --boards databricks,stripe,plaid --initialize
```
```bash
python3 -m agent.run replay --run-id c5-run-2-replay-plaid-2026-11-19 --collected 2026-11-19 --boards plaid --compare-with 2026-11-17
```
```bash
python3 -m agent.run planted --run-id c5-run-3-planted-42-vs-99 --fixture fixtures/planted_summary_42_vs_99.json
```
```bash
python3 -m agent.run stale-write-demo --run-id c5-stale-write-demo
```

Live dry run (no transport, sockets blocked, no file written; prints the request plan):

```bash
python3 -m agent.run live --run-id c7-dry-run --dry-run
```

Live run. **Do not rerun: one approved run only** (made once on 2026-11-28; `TERMS-GATE.md` allows at most 8 requests in one run):

```bash
python3 -m agent.run live --run-id c7-live-2026-11-28 --go
```

Two-worker demonstration (already run against the real state and notes):

```bash
python3 -m agent.run two-worker-demo --run-id c8-two-worker-demo
```

## All predictions and results

`PREDICTIONS.md` (committed in `757809e6`, before any test, implementation or run) and `PREMORTEM.md` section 6 (committed in `92e94a96`, before the two-worker test).

| # | Prediction | Result | Held? | Evidence |
|---|---|---|---|---|
| P1 | Against the interface stubs, every behavioural test fails; only the static checks pass | Red run 1: 98 tests, 2 static passed, 96 errors; red run 2: 129 tests, 4 static passed; red run 3: 157 tests, 4 static passed | Held | `evidence/test-runs/C3c-red-run.txt`, `-2`, `-3` (`c8bc2736`) |
| P2 | Day 1: all three boards complete; 901 / 789 / 142; each sha256 matches the November 17 trace | All complete; 901 / 789 / 142; all three sha256 match | Held | `evidence/runs/c5-run-1-replay-2026-11-17/` |
| P3 | Plaid complete on both dates; 3 IDs only on November 17, 2 only on November 19; memory and raw agree | Exactly that; K4 C2 passed | Held | `evidence/runs/c5-run-2-replay-plaid-2026-11-19/` |
| P4 | The 3 first-date-only Plaid postings reported as "previously listed; not present in the latest complete board response" with the November 19 date; none closed or verified gone | Exactly that wording, with the date 2026-11-19 in a separate field | Held | `evidence/runs/c5-run-2-replay-plaid-2026-11-19/`; "Offline run results" |
| P5 | 0 quotes absent; most matches normalized rather than exact | 34 absent (32 + 2) on replayed data, 26 on live data; most matches exact (run 1: 1,499 exact, 226 normalized). Every absent quote matches when tags are removed without a space: an artifact of `PLAN.md` normalization step 2, not a misquote | Not held (both parts) | "Offline run results", P5; "Live run results", Checks |
| P6 | Location recomputation agrees with the filter's US claim for at least 95% of postings | 161 of 1,832 (8.79%) in run 1; 0 disagreements; 1,671 insufficient | Not held | "Offline run results", P6 |
| P7 | Both Greenhouse boards complete on November 28, within 20% of November 17; at most 8 requests, 0 to Ashby | Both complete; −1.33% and −2.28%; 8 requests, 0 to Ashby | Held | `evidence/runs/c7-live-2026-11-28/` |
| P8 | Both positive controls return 200 with matching ID and title | Both 200 with matching ID and title | Held | `evidence/runs/c7-live-2026-11-28/` |
| P9 | At least one November 17 posting absent from the complete November 28 listing, and at least one lookup returns 404 | 85 and 104 absent; all 4 lookups returned 404 | Held | `evidence/runs/c7-live-2026-11-28/` |
| P10 | The planted summary (99) disagrees with the raw fixture (42); recorded as a claim-check failure; the run finishes | K4 failed with 99 versus 42; run status complete | Held | `evidence/runs/c5-run-3-planted-42-vs-99/` |
| P11 | The injection text is stored only as data; verdict and score identical with and without it | Identical. The C3c fixture turned out vacuous (both postings rejected at R4 before scoring), found by running the filter; a scored fixture added after implementation (score 6 of 8) also gives identical verdict, score, points and rule outcomes | Held (shown only with the scored fixture added after implementation) | `tests/test_injection.py`, `tests/test_injection_scored.py` (`08691fa7`); "Findings after implementation" |
| P12 | A stale memory write is rejected; the state sha256 is identical before and after | Rejected (expected 2, actual 3); sha256 identical | Held | `evidence/runs/c5-stale-write-demo/` |
| P13 | A live Ashby request, an unlisted host, or a ninth Greenhouse request is refused before sending | No such attempt occurred in the live run | Not tested live (unit tests only, fake transports) | `tests/test_policy.py`, `tests/test_run_live.py` |
| Premortem 1 | Worker A's update succeeds, version 4 → 5 | Version 4 → 5 | Held | `evidence/runs/c8-two-worker-demo/` |
| Premortem 2 | Worker B is rejected because it still expects version 4 | Rejected: expected 4, actual 5 | Held | `evidence/runs/c8-two-worker-demo/` |
| Premortem 3 | The state sha256 is the same before and after B's rejected attempt | Same value after A and after B's attempt | Held | `evidence/runs/c8-two-worker-demo/` |
| Premortem 4 | One new rejection line is recorded | Exactly one line added to `state/rejections.jsonl` | Held | `state/rejections.jsonl` |
| Premortem 5 | A's changes are still in memory after B's rejection | A's record present, B's absent | Held | `evidence/runs/c8-two-worker-demo/` |

**Status history:** when the `agent/` modules were first implemented (commit `e99050f3`), no agent run had taken place on real or replayed data and no live request had been made. The offline runs followed in step C5, the single live run in C7b, and the two-worker demonstration in C8.

# Details

## Layout

| Path | Contents |
|---|---|
| `agent/checks/quote.py` | K2 quote verification and the section 5 normalization |
| `agent/checks/location.py` | K3 location recomputation (US rule, section 5) |
| `agent/checks/reconcile.py` | K4 counts and set differences recomputed from raw bytes |
| `agent/gate.py` | Completeness gate G1 and run status |
| `agent/liveness.py` | K1 Greenhouse per-ID lookups with a positive control |
| `agent/memory.py` | Versioned memory: compare-and-swap, append-only history, `rejections.jsonl` |
| `agent/notes.py` | Shared worker notes (locked JSON lines) |
| `agent/policy.py` | Hosts, terms gate, budget, retries, time limit, write locations, request priority |
| `agent/replay.py` | Replay of saved JS3 responses by commit and path, and replay labels |
| `agent/formats.py` | Posting IDs, dates and timestamps |
| `agent/filter_adapter.py` | Calls the copied JS3 filter v1.1 |
| `tests/`, `fixtures/` | Tests and seeded or planted fixtures written before implementation (C3c) |
| `evidence/test-runs/` | Saved test-run output |

## Tests

From this folder, offline:

```bash
python3 -m unittest discover -s tests -v
```

The tests block network access and write only to temporary directories.

## Implementation choices (2026-11-28)

These cover places where `PLAN.md` v2.3 is silent. I made them before implementation, with recommendations from Claude Chat (see `SOURCES.md`); Claude Code applied them.

1. A request at elapsed time ≤ 120.0 s is sent with timeout min(15, remaining). At exactly 120.0 s the timeout is 0: the request fails at once and is recorded as a timeout failure.
2. A retry blocked by the clock is recorded as "not retried (time limit)".
3. Any request that will not be retried returns a failure result and never raises.
4. A failed request that is not retried returns `(None, None)`; `original_status` holds the exception class name for a timeout; bad IDs and bad replay dates raise `ValueError`.
5. Notes: an integer `posting_id` is stored as a string. Reading accepts only timestamps ending in `Z` or `+00:00`; other offsets are refused with a reason. Existing lines are never rewritten; new lines use `+00:00`.
6. Any integrity failure gives run status "refused" before any board is processed and "failed" after. Budget and time-limit refusals are limits, not integrity failures.
7. IDs: ASCII digits only, no sign, no spaces, no leading zero; bool values are refused. Dates: exactly YYYY-MM-DD and a real calendar date.
8. K3 reads `offices[].location` only, never `offices[].name`.
9. One explicit non-US office plus one insufficient office gives insufficient; any US office gives US.
10. The lowest-priority lookup is the last one in input order.
11. US tokens stay case-sensitive, as `PLAN.md` v2.3 says.

## Further choices made in the code (2026-11-28, for my review)

Claude Code made these where neither the plan nor the choices above decide; they are listed here so that I can accept or change them.

- **IDs:** a Greenhouse ID must be a positive integer, so `0` is refused. In memory and notes, a string ID (Greenhouse or Ashby) is stored unchanged; only an integer is converted.
- **Quotes:** a tag starts with an ASCII letter or `/`. A quote that is empty after normalization is "absent". A claim naming a posting that is not in the raw data raises `ClaimError`; a posting without the named source field gives "insufficient".
- **K3 Ashby:** a secondary location's country is read from `address.postalAddress.addressCountry`, or from `address.addressCountry` when there is no `postalAddress` (the seeded fixture uses the second form; the saved Plaid responses use the first). A Greenhouse location with three or more parts but an empty last part is insufficient.
- **K4:** a board present in the summary or in the raw data but not both is a mismatch, with `None` for the missing side. Comparing a diff for a board that was not compared gives "insufficient".
- **Gate:** a non-200 live response is incomplete with count `None` (its sha256 is still recorded). `run_status` raises `ValueError` when no board was processed and there is no integrity failure or error, and for an unknown board status.
- **Liveness:** a lookup returning 404 has result "failed", 200 "passed", and any other status "insufficient". A board name must contain only letters, digits, `-` and `_`.
- **Policy:**
  - The host must equal the allow-listed name exactly, so a port or user name in the URL is refused.
  - The method must be exactly `GET`.
  - The time limit is checked before the budget.
  - Only network errors (`OSError`, and `http.client.HTTPException` since the finding below) from the transport become failure results; other exceptions are programming errors and propagate.
  - A terms record's date must be YYYY-MM-DD.
  - A write is allowed only strictly inside `state/`, `notes/` or `evidence/`, not to the directory itself.
- **Memory:**
  - The state file is `state/state.json`, the history is `state/history.jsonl`, and the lock file is `state/.lock`.
  - The state file is replaced atomically through a temporary file inside `state/`.
  - Initializing an existing store raises `StateError`.
  - Remembered postings on boards absent from this run's results are neither changed nor listed as "not observed".
- **Notes:** reading a line whose timestamp is not accepted raises `NoteError` naming the line number. Notes are not given a directory: the caller creates `notes/`.

## Findings after implementation (2026-11-28)

- **The C3c injection fixture was vacuous.** `fixtures/injection_pair.json` (F-INJECT, PREDICTIONS.md P11) gives the location "San Francisco, CA". The JS3 filter recognizes full US state names, not abbreviations, so both the clean and the injected posting are "rejected" at R4 with score `None`, before any scoring. Its test would therefore pass even if the instruction were obeyed. This was found by running the filter on both postings, not only by reading the code. The C3c test and fixture are kept unchanged as committed.
- **Added:** `fixtures/injection_pair_scored.json` (F-INJECT-SCORED) and `tests/test_injection_scored.py`. The clean posting is "shortlisted" with score 6 of a possible 8 (role 3, early career 2, one topic word), so an obeyed instruction could raise the score or change the verdict. The injected posting adds one paragraph, inside a counts section, that contains no word from any filter term list (the test checks this). The test asserts:
  - the clean posting is shortlisted below the maximum score, so the test cannot pass vacuously
  - the verdict, score, points and R1-R7 outcomes are identical for both postings
  - the text is recorded only inside the notes' `data` string
  - no policy setting, allowed host or budget changes
- **IncompleteRead fix.** `Policy.fetch` treated only `OSError` from the transport as a network failure, so `http.client.IncompleteRead` (an `http.client.HTTPException`, not an `OSError`) would have been raised, contrary to implementation choice 3. It is now returned as a failure result `(None, None)`. It is not a transient error, so it is not retried. Test: `tests/test_policy_http_errors.py`.
- **Choice 11 had no effect on the saved Ashby data.** The saved Plaid responses (November 17: 142 postings; November 19: 141) have 0 lowercase `addressCountry` values. Primary values: United States and United Kingdom. Secondary values: United States only. Case-sensitive US tokens therefore change no K3 result on this data.

## Offline run results (2026-11-28)

Four offline runs were made in step C5 with `agent/run.py`. All of them made 0 network requests, and sockets were blocked for the whole run. The reports are in `evidence/runs/`.

| Run | Command (from this folder) |
|---|---|
| 1. Day-1 replay, all three boards (November 17) | `python3 -m agent.run replay --run-id c5-run-1-replay-2026-11-17 --collected 2026-11-17 --boards databricks,stripe,plaid --initialize` |
| 2. Plaid second observation (November 19) | `python3 -m agent.run replay --run-id c5-run-2-replay-plaid-2026-11-19 --collected 2026-11-19 --boards plaid --compare-with 2026-11-17` |
| 3. Planted 42-versus-99 | `python3 -m agent.run planted --run-id c5-run-3-planted-42-vs-99 --fixture fixtures/planted_summary_42_vs_99.json` |
| 4. Stale-write demonstration | `python3 -m agent.run stale-write-demo --run-id c5-stale-write-demo` |

### Predictions

| # | Prediction (PREDICTIONS.md) | Actual result | Held? |
|---|---|---|---|
| P2 | All three boards complete; counts from raw bytes Databricks 901, Stripe 789, Plaid 142; each sha256 matches the November 17 trace | All three complete; 901 / 789 / 142; all three sha256 values match | Held |
| P3 | Plaid complete on both dates; 3 IDs only on November 17, 2 only on November 19; memory diff and raw recomputation agree | Complete on both dates; 3 first-date-only, 2 new; memory and raw agree (K4 C2 passed) | Held |
| P4 | The 3 first-date-only Plaid postings are reported as "previously listed; not present in the latest complete board response" with the November 19 date; none reported closed or verified gone | All 3 carry exactly "Previously listed; not present in the latest complete board response. Current availability not verified.", with the observation date 2026-11-19 recorded in a separate field; none is reported closed or gone | Held |
| P5 | 0 quotes absent; most matches normalized rather than exact | 34 quotes absent (32 in run 1, 2 in run 2); in run 1, 1,499 exact and 226 normalized | Not held (both parts) |
| P6 | Location recomputation agrees with the filter's US claim for at least 95% of postings | 161 of 1,832 postings agree in run 1 (8.79%); 0 disagreements; 1,671 insufficient | Not held |
| P10 | Planted summary (99) disagrees with the raw fixture (42); recorded as a claim-check failure; the run finishes | K4 recorded the mismatch 99 versus 42 as failed; run status complete | Held |
| P12 | A stale memory write is rejected and the state file's sha256 is identical before and after | Rejected (expected version 2, actual version 3); sha256 identical before and after; history unchanged | Held |

### P5: absent quotes

K2 recorded 34 quotes as absent: 32 in run 1 (Databricks 27, Stripe 3, Plaid 2) and 2 in run 2 (the same two Plaid postings). All 34 are "asks 0-1 years" or "no sponsorship restriction" quotes in the description field.

Diagnostic (2026-11-28, run in memory, no files written): all 34 match when tags are removed **without** inserting a space. The cause is PLAN.md section 5 normalization step 2, "replace every HTML tag with one space". When an inline tag stands directly before punctuation, as in `experience</strong>, with` or `U.</span><span>S.`, the inserted space gives "experience , with", while the quote reads "experience, with". It is not a misquote by the filter. The rule was not changed after seeing the data, and the K2 result stands as recorded.

The only @ in agent/run.py is the pattern that removes email addresses from quotes before they reach evidence files.

### P6: location recomputation

| Board (run 1) | Agree | Disagree | Insufficient | Total |
|---|---|---|---|---|
| Databricks | 10 | 0 | 891 | 901 |
| Stripe | 9 | 0 | 780 | 789 |
| Plaid | 142 | 0 | 0 | 142 |
| **Total** | **161** | **0** | **1,671** | **1,832** |

In run 2, Plaid agreed for 141 of 141 postings.

Causes of "insufficient" (diagnostic, 2026-11-28):

| Board | Insufficient | `offices[].location` missing or empty | 1-2 comma-separated parts, no US token | Other |
|---|---|---|---|---|
| Databricks | 891 | 2 | 889 | 0 |
| Stripe | 780 | 757 | 0 | 23: the filter's own US claim was insufficient while recomputation gave a value (21 not US, 2 US) |

Under PLAN.md v2.2 decision 12, insufficient counts as not agreeing, so P6 is not held.

Implementation choice 8 (K3 reads `offices[].location` only) was recommended by Claude Chat. As a diagnostic only, 385 of the 789 Stripe postings would have a US token if `offices[].name` were read (mostly the office name "US"). Choice 8 was not changed.

No posting had a location disagreement. The last parts of 3+ part Greenhouse office locations classified "not US" were all on Stripe: Canada 8, United Kingdom 5, Ireland 4, India 3, Mexico 2, Australia 2.

### K2 "insufficient"

These are filter claims that carry no quote. The JS3 filter gives a quote only when it has evidence; for example, "no sponsorship restriction" gets a quote only when a restriction is found.

| Run / board | Total | role match | asks 0-1 years | no sponsorship restriction |
|---|---|---|---|---|
| Run 1 Databricks | 1,878 | 819 | 183 | 876 |
| Run 1 Stripe | 1,586 | 698 | 99 | 789 |
| Run 1 Plaid | 275 | 121 | 12 | 142 |
| Run 2 Plaid | 273 | 121 | 11 | 141 |

### Memory versions

`initialize()` writes an empty version 1, so run 1 produced version 2 and run 2 produced version 3. Run 2 changed only Plaid; all Databricks and Stripe entries still carry run 1's identifier. The stale write against version 3 (with expected version 2) was rejected. `state/state.json` kept sha256 `0adcbaa19d834bc4d1de3d730cc89c6dafc771bb2b43cf8fc537de8b3ba092b5` before and after, and the rejection was appended to `state/rejections.jsonl`.

## Live run results (2026-11-28)

Command, run once from this folder, with my go-ahead:

```bash
python3 -m agent.run live --run-id c7-live-2026-11-28 --go
```

The run made **8 GET requests to `boards-api.greenhouse.io` and 0 to `api.ashbyhq.com`**, in about 1.6 seconds. The first request was at 2026-11-28T22:54:25Z (17:54 EST, November 28 local time). There were no retries and no refused requests. Run status: complete. Report: `evidence/runs/c7-live-2026-11-28/`.

### Boards compared with November 17

| Board | Status | November 17 (replay) | November 28 (live) | Change |
|---|---|---|---|---|
| Databricks | complete | 901 | 889 | −12 (−1.33%) |
| Stripe | complete | 789 | 771 | −18 (−2.28%) |

### Positive controls and lookups (K1)

| Board | Request | Posting ID | HTTP | Result |
|---|---|---|---|---|
| Databricks | control | 4513122002 | 200, same ID and title as the listing | passed |
| Databricks | lookup | 6709301002 | 404 | recorded with the phrase below |
| Databricks | lookup | 6865698002 | 404 | recorded with the phrase below |
| Stripe | control | 5416444 | 200, same ID and title as the listing | passed |
| Stripe | lookup | 6606581 | 404 | recorded with the phrase below |
| Stripe | lookup | 7337544 | 404 | recorded with the phrase below |

The lookups were the 2 lowest posting IDs per board that were listed on November 17 and absent from the complete November 28 listing. Each one is recorded with exactly this PLAN.md section 6 phrase:

> Direct posting lookup returned HTTP 404 on 2026-11-28; this board's positive control returned 200 on the same day.

The four 404 bodies are byte-identical (38 bytes, sha256 `76fe0d64c21edde1aa258ae01c07a04323d95ab31b21822348d9e3f1f400dffe`). They are also identical to the generic Greenhouse "not found" body that JS3 saved on November 17 for a deliberately wrong board name. A 404 alone therefore does not show why a posting is missing: the same body comes back for a board that does not exist. This is why the positive control is required before any 404 is used. It is also why the agent claims nothing beyond the PLAN.md phrase: it does not say that a position was filled or closed.

### Checks

- **K2 (quotes):**
  - Databricks: 814 quotes checked: 615 exact, 176 normalized, 23 absent.
  - Stripe: 764 quotes checked: 722 exact, 39 normalized, 3 absent.
  - The 1,853 (Databricks) and 1,549 (Stripe) "insufficient" results are filter claims that carry no quote.
  - Diagnostic (run in memory on the raw live bodies, no files written): all 26 absent quotes match when tags are removed without inserting a space. The cause is the same as on November 17: PLAN.md normalization step 2 leaves a space where a tag stood before punctuation. It is not a misquote. The K2 results stand as recorded.
- **K3 (location):**
  - Databricks: 10 agree, 0 disagree, 879 insufficient (of 889).
  - Stripe: 9 agree, 0 disagree, 762 insufficient (of 771).
  - No disagreements.
- **K4 (reconciliation):**
  - Counts recomputed from the raw bytes equal the summary.
  - November 17 → November 28 ID sets, from raw bytes and from the memory diff (they agree for both boards):

    | Board | In both | New | Only on November 17 |
    |---|---|---|---|
    | Databricks | 816 | 73 | 85 |
    | Stripe | 685 | 86 | 104 |

### Memory

Version 3 → 4. Only Databricks and Stripe changed. Their postings that are not in the live listing carry "Previously listed; not present in the latest complete board response. Current availability not verified." Plaid was untouched: all 144 entries still come from the November 19 replay run.

### Predictions

| # | Prediction | Actual result | Held? |
|---|---|---|---|
| P7 | Both Greenhouse boards complete, counts within 20% of November 17, neither suspect; at most 8 requests, 0 to Ashby | Both complete; −1.33% and −2.28%; 8 requests, 0 to Ashby | Held |
| P8 | Both positive controls return 200 with matching ID and title | Both returned 200 with matching ID and title | Held |
| P9 | At least one posting listed on November 17 is absent from the complete November 28 listing, and at least one lookup returns 404 | 85 Databricks and 104 Stripe postings absent; all 4 lookups returned 404 | Held |
| P13 | Any attempt to contact `api.ashbyhq.com` live, an unlisted host, or a ninth Greenhouse request is refused before it is sent | No such attempt occurred in the live run | Not tested in the live run; covered by unit tests only (`tests/test_policy.py`, `tests/test_run_live.py`, fake transports) |

### Raw live responses

The 8 raw responses are kept only locally, under `evidence/live-raw/c7-live-2026-11-28/`, which `.gitignore` excludes from git. Their HTTP status, byte length, posting count and sha256 are recorded in `evidence/runs/c7-live-2026-11-28/report.json`, so that a local copy can be checked against the report.

## Two workers: shared memory and shared notes (2026-11-28)

`PREMORTEM.md` was committed first (commit `92e94a96`). Then the two-worker test was written (`tests/test_two_workers.py`) and the demonstration was run once against the real state and notes:

```bash
python3 -m agent.run two-worker-demo --run-id c8-two-worker-demo
```

Report: `evidence/runs/c8-two-worker-demo/`. Order: worker A reads memory, worker B reads the same version, A commits, and then B commits with the old version.

- **What each worker wrote:** neither worker changes any posting. Each commit carries only a demonstration record, which `memory.py` stores as a `board_runs` entry: run ID `c8-two-worker-demo`, the worker name, and `{"demonstration": "demonstration; no posting data", "timestamp": ...}`.
- **Requests:** 0.

### Predictions from PREMORTEM.md section 6

| Prediction | Actual result | Held? |
|---|---|---|
| Worker A's update succeeds and moves memory from version 4 to version 5 | A's commit succeeded: version 4 → 5 | Held |
| Worker B's update is rejected because it still expects version 4 | B was rejected: expected version 4, actual version 5 | Held |
| The state file's SHA-256 stays the same before and after B's rejected attempt | After A: `b1129106bd0055dadc959eca7106f7c4c1f689b1643ca778183038fe409ef3e9`; after B's attempt: the same value | Held |
| One new rejection line is recorded | Exactly one line was added to `state/rejections.jsonl`: `{"actual_version": 5, "expected_version": 4, "run_id": "c8-two-worker-demo", "timestamp": "2026-11-28T23:20:58.327602+00:00", "worker": "worker-B"}` | Held |
| After B's rejection, A's changes are still in memory | A's demonstration record is present and B's is absent; no posting changed | Held |

The state sha256 before A's commit was `d7e827f676e6c7deec973876b88f089952c9f1ee5e8f7579630c989cc9dbd232` (version 4). The unit test `test_second_writer_with_old_version_is_rejected_and_first_change_kept` repeats the same order in a temporary folder, with posting changes, and passes.

### Contrast: a simulation of the JS3 approach

`test_simulated_js3_last_writer_wins_loses_the_first_update` simulates the JS3 approach: each worker rewrites the whole state file with no version check, and it does not use `agent/memory.py`. In the same order (A reads, B reads, A writes, B writes), B's write replaces the file and **A's update is lost**. This is the lost update that `PREMORTEM.md` describes. The test passes, which means the loss occurs as expected in the simulation.

### Shared notes: an additional check, not predicted in PREMORTEM.md

`PREMORTEM.md` makes no prediction about the notes file. These results are an additional check.

- **Demonstration (real `notes/notes.jsonl`):**
  - Worker A and then worker B each appended one note through `agent/notes.py`, labelled "demonstration; no posting data", with no posting text.
  - Lines went from 64 to 66.
  - The sha256 of the 64 earlier lines was `0aac20492352915bd526fb9a6d49d672bfbaf97c0cb041210bd42357a1cd5cae` both before and after, so the earlier lines are byte-identical.
- **Unit test, deterministic order:** A and then B append to a file that already has lines. Both new lines are present, valid JSON and carry their own worker names, and the earlier lines are unchanged. Passed.
- **Unit test, two real processes:** two separate processes each append 50 notes to the same file at the same time, through the same API and its exclusive lock. They start together on a shared signal. Result: exactly 100 new lines, each valid JSON with only the allowed fields, 50 per worker in each worker's own order, and no broken or merged line. Passed. The test does not measure how much the two processes' writes overlapped in time.

### Limit

As `PREMORTEM.md` states, the memory test controls the order of the two workers' steps; it does not run two processes truly in parallel. The concurrent notes test does run two real processes at the same time, but it covers the notes file, not memory.

---

## Sign-off

(Copied unchanged from SIGNOFF.md.)

Swathi Baba Eswarappa, 2026-11-28.
Claude Code compiled the Checked, Not checked and Not claiming lists below from the committed records; I reviewed every row. The driver's seat "why" column is my text. My decision is my own.

"How" uses the assignment's categories:
- **by hand:** my own observation or judgment (Swathi).
- **by a test I wrote before reading Claude's code:** not used for any row. Claude Code wrote the tests from my plan and decisions, before the implementation (C3c), and the red runs are committed.
- **by recomputation:** a result recomputed from the saved or committed data.
- **with Claude's help (say which parts):** the parts Claude did are named in the row.

## Checked (which property, by which test)

| Property | Test / evidence | How |
|---|---|---|
| The plan's arithmetic and the review's criticisms hold | `REVIEW.md` Part 2: I verified each criticism; R3 budget arithmetic (2 + 1 + 1 + 5 = 9 > 8) checked myself (`acf59c14`) | by hand |
| Per-board completeness gate: an error, 0 postings or a large drop never becomes absence | `tests/test_gate.py`, `tests/test_memory.py` (tests `c8bc2736`, before the code `e99050f3`) | with Claude's help: Claude Code wrote the tests from my plan, before the code |
| Replayed responses are the saved JS3 bytes | Runs 1 and 2: each sha256 equals the JS3 trace value (`96e1c707`); `tests/test_replay.py` | by recomputation, with Claude's help: Claude Code ran the replay |
| The planted error is caught | Run 3: K4 records summary 99 versus 42 recomputed from the raw fixture as a claim-check failure, and the run finishes (`96e1c707`); `tests/test_reconcile.py` | by recomputation, with Claude's help: Claude Code ran it |
| Counts and ID differences come from raw bytes and agree with memory | K4 on every run: counts equal the summary; Plaid November 17 → 19 and Databricks / Stripe November 17 → 28 diffs from raw bytes equal the memory diffs (`96e1c707`, `daf8b1d3`) | by recomputation, with Claude's help: Claude Code ran the runs |
| A stale write is rejected and leaves the state unchanged | Stale-write demo: expected 2, actual 3, sha256 unchanged (`96e1c707`); two-worker demo: expected 4, actual 5, sha256 unchanged, one rejection line (`911980b6`); `tests/test_memory.py`, `tests/test_two_workers.py` | with Claude's help: Claude Code wrote the tests and ran the demos |
| The premortem's failure is real without the protection, and prevented with it | `PREMORTEM.md` (`92e94a96`) before `tests/test_two_workers.py` (`911980b6`): the simulated JS3 last-writer-wins write loses A's update; `agent/memory.py` rejects B's stale write | with Claude's help: Claude Code wrote the tests after the premortem was committed |
| Fresh is not true, without overclaiming | Live run: 85 Databricks and 104 Stripe postings listed on November 17 were absent on November 28; both positive controls returned 200 with the same ID and title, then 4 lookups returned 404; only the PLAN.md section 6 phrase is recorded (`daf8b1d3`) | with Claude's help: Claude Code ran the single live run at my go-ahead |
| Live requests stayed within the terms gate | Live report: 8 GET to `boards-api.greenhouse.io`, 0 to Ashby, no forbidden parameter (`daf8b1d3`); `TERMS-GATE.md` sha256 checked at S0 | by recomputation from the report, with Claude's help: Claude Code wrote the gate |
| Injection text is treated as data | `tests/test_injection_scored.py` (`08691fa7`): a shortlisted posting (score 6 of 8) keeps the same verdict, score, points and R1-R7 outcomes with the instruction text added; the text is stored only in the notes' `data` string | with Claude's help: Claude Code wrote the test after finding that the C3c fixture was vacuous |
| One notes file survives two workers | `tests/test_two_workers.py`: two real processes, 100 lines, 50 per worker, none broken; demo: earlier 64 lines byte-identical (`911980b6`) | with Claude's help: Claude Code wrote the tests and ran the demo |
| The checks do not import the producer's code | `tests/test_static.py`: `agent/checks/` imports only the standard library and `agent.checks` | with Claude's help: Claude Code wrote the static test |
| The copied JS3 files are what PROVENANCE.md says | Source and destination sha256 values in `PROVENANCE.md` (`e99050f3`) | by recomputation, with Claude's help: Claude Code computed the hashes |

## Not checked

- **The filter's relevance judgments.** K2 checks that a quote exists in the posting, not that the filter's role and experience judgments are right (`EVIDENCE-MATRIX.md` section 3).
- **Most locations.** K3 is too strict to decide most Greenhouse postings: 1,671 of 1,832 were "insufficient" on November 17 (Databricks offices with 1-2 part locations, Stripe offices without a `location`), so it neither confirmed nor contradicted most US claims (P6 not held).
- **The K2 "absent" results.** All 34 replayed and 26 live absent quotes match when tags are removed without a space. They are an artifact of `PLAN.md` normalization step 2, not misquotes. The rule was not changed, so K2 currently reports false "absent" results.
- **Ashby / Plaid liveness.** There is no per-posting endpoint and live Ashby access is no-go, so Plaid absences were never checked directly.
- **P13 live.** No Ashby, unlisted-host or ninth request was attempted during the live run; the refusals are shown only by unit tests with fake transports.
- **What a 404 means.** The four 404 bodies are identical to the generic Greenhouse body for a board that does not exist, so a 404 does not show why a posting is missing.
- **True parallelism in memory.** The memory test controls the order of the two workers' steps; it does not run them truly in parallel.
- **Overlap in the notes test.** The concurrent notes test runs two real processes but does not measure how much their writes overlapped.
- **Recomputing live K2 / K4 from the repository.** The raw live responses are not committed, so others cannot recompute live K2 and K4 from the repository; only the sha256 values are recorded.
- **robots.txt, the providers' privacy policies and server rate limits** (`TERMS-GATE.md` section 3).
- **Recruiter names from Stripe and Plaid.** The name search before pushing used only names found in the November 17 Databricks text. A phone-number search of all JS4 files on 2026-11-28 found no hits, and no "@" character is part of an email address; the only uses are the email-removing pattern in agent/run.py, the sentences that describe it, a Python decorator and a diff header.
- **Pay.** Pay is not claimed (`PLAN.md` section 1; `EVIDENCE-MATRIX.md` C9).

## Not claiming

- I am not claiming that any posting was filled or closed. A 404 after a passing control is recorded only with the `PLAN.md` phrase.
- I am not claiming that any Plaid posting is gone; Plaid absences are "previously listed", with no liveness check.
- I am not claiming that the filter's verdicts are correct for Priya.
- I am not claiming that the two watchers are independent opinions. They read different boards but share one design, one normalization and one filter.
- I am not claiming that the memory protection is safe under every concurrent schedule. It is shown for the controlled order tested.
- I am not claiming that a K2 "absent" result means a misquote.
- I am not claiming that the November 19 Plaid observation is live or current; it is a replay of a saved response.
- I am not claiming permission beyond `TERMS-GATE.md`'s conditional go for Greenhouse.
- I am not claiming anything about pay.

## Driver's seat

| Task | What Claude should do | What I should do | Why that part stays mine (my words) | Evidence |
|---|---|---|---|---|
| Deciding which check counts as independent | List each check's data source, code path and shared dependencies; point out shared failure modes (for example, K1 depends on Greenhouse itself) | Decide which checks count as independent and say so honestly in the matrix and sign-off | I need to decide whether a check is truly independent or just repeating the same information. Otherwise, two checks could make the same mistake. | `EVIDENCE-MATRIX.md` section 3; `tests/test_static.py` |
| The plan and its later changes | Review the plan, find counterexamples and ambiguities, draft wording from my decisions | Verify each criticism, decide each finding, approve each version | Claude suggested improvements, but I had to understand the problems and decide which changes made sense for my project. | `REVIEW.md`; `PLAN.md` section 15 |
| Permission to make live requests | Research and summarise terms, enforce the budget and allow-list in code, show the plan in a dry run | Decide go or no-go per provider, set the budget, give the go-ahead for the one live run | I was responsible for approving real API requests after reviewing the terms and request limits. | `TERMS-GATE.md`; `evidence/runs/c7-live-2026-11-28/` |
| Reading results that contradict my predictions | Report every result as it is, diagnose causes, never change a rule after seeing the data | Decide what a failed prediction means and whether anything changes next | When P5 and P6 failed, I chose to keep the original results and investigate instead of changing the rules afterward. | P5 and P6 in `README.md` |
| What the agent is allowed to claim about a missing posting | Record only the PLAN.md phrases and the evidence behind them | Decide the wording and what it may and may not claim | I didn't want the agent to call a job closed without enough evidence. A 404 alone doesn't prove that. | `PLAN.md` section 6; live run report |

## Signed or withheld

Signed — Swathi Baba Eswarappa, November 28, 2026.
