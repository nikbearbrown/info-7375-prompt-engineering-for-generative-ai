# JS4 — The Plan, the Evidence, and the Memory

JS4 extends my JS3 job-search agent (source: JS3 commit `c2e624eed28e441adfd9d7fce69168f7247529b0`) so that it follows a reviewed plan, checks claims against independent evidence, and keeps versioned memory. The plan is `PLAN.md` (Version 2.3); the claims and checks are in `EVIDENCE-MATRIX.md`; my predictions are in `PREDICTIONS.md`.

**Status (2026-11-28):** the `agent/` modules are implemented against the tests written in step C3c. No agent run has taken place on real or replayed data, and no live request has been made.

- **Language:** Python 3 (developed with 3.12), standard library only. No language model is used at run time.
- **Platform:** the file locks use `fcntl`, so memory and notes need a POSIX system (macOS or Linux).
- **Reused JS3 code:** `agent/js3/` (see `PROVENANCE.md`); only `agent/filter_adapter.py` imports it.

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

These cover places where `PLAN.md` v2.3 is silent. I made them before implementation; Claude Code applied them.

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
  - Only network errors (`OSError`) from the transport become failure results; other exceptions are programming errors and propagate.
  - A terms record's date must be YYYY-MM-DD.
  - A write is allowed only strictly inside `state/`, `notes/` or `evidence/`, not to the directory itself.
- **Memory:**
  - The state file is `state/state.json`, the history is `state/history.jsonl`, and the lock file is `state/.lock`.
  - The state file is replaced atomically through a temporary file inside `state/`.
  - Initializing an existing store raises `StateError`.
  - Remembered postings on boards absent from this run's results are neither changed nor listed as "not observed".
- **Notes:** reading a line whose timestamp is not accepted raises `NoteError` naming the line number. Notes are not given a directory: the caller creates `notes/`.
