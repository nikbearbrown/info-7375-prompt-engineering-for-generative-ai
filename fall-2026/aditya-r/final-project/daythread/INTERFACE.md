# DayThread interface reference — v0.2 PROPOSAL (2026-12-16)

Status: drafted by Claude (Opus 5.5) at Aditya's request, before he writes his acceptance tests.
**Not approved.** Items tagged **[G1]–[G7]** are gaps in `api.py` v0.1 with the smallest proposed
change; `api.py` is unchanged until Aditya accepts them. Nothing here is implemented.

This document fixes **shapes and how outcomes are represented**: exception vs return value, field
names, reason codes. **Which inputs must fail is Aditya's contract** ([packet/gates.md](../packet/gates.md)).
A reason code existing here does not mean it is required; the contract decides when it applies.

Conventions: times are timezone-aware UTC, serialised as `YYYY-MM-DDTHH:MM:SSZ`. Character spans
are Python `str` indices (code points), half-open `[char_start, char_end)`, into one turn's
`text`. Text is stored and hashed exactly as received, with no Unicode or whitespace normalisation.

## 1. Canonical SHA-256

```python
canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
digest = hashlib.sha256(canonical).hexdigest()   # 64 lowercase hex chars
```

No floats inside any hashed object: scores and thresholds are decimal strings with exactly six
places (`f"{x:.6f}"`, e.g. `"0.912345"`). Integers stay integers; `None` becomes `null`.

| Hash | Input object (exact keys) |
|---|---|
| `TurnRecord.sha256` | `{"client_id","session_id","day","turn_index","speaker","text"}` |
| `turn_id` (not a hash) | `f"{session_id}:t{turn_index:03d}"`, with `turn_index` from 0 in ingest order |
| `ReviewSnapshot.digest` | the whole `ReviewSnapshot.content` dict (§3). It excludes decision state, so displaying it twice gives the same digest while nothing has changed |

Your tests can recompute both hashes with `json` and `hashlib` directly. That is deliberate: a test
that rebuilds the hash itself is independent of the production code. No helper is added.

## 2. Observations

`propose_observation(...)` returns `ObservationResult(accepted, observation_id, reasons)`.
- Accepted: `accepted=True`, an id (e.g. `"obs-0001"`), `reasons=()`.
- Rejected: `accepted=False`, `observation_id=None`, every applicable code in this fixed order,
  and nothing stored. The attempt is still written to the trace.

| Code | Meaning |
|---|---|
| `unknown_turn` | `turn_id` not in the raw store |
| `raw_integrity_failed` | that session's raw hashes do not verify |
| `client_mismatch` | `client_id` differs from the turn's |
| `day_mismatch` | `day` differs from the turn's |
| `speaker_mismatch` | `speaker` differs from the turn's |
| `span_out_of_bounds` | `char_start < 0`, `char_end > len(text)`, or `char_start >= char_end` |
| `quote_mismatch` | `text[char_start:char_end] != quote` (exact) |
| `interpretation_missing` | empty `interpretation` (only if your contract requires one) |

`get_observations(client_id)` returns dicts, oldest first, only for that client:

```python
{"observation_id", "client_id", "session_id", "day", "turn_id", "turn_sha256",
 "speaker", "char_start", "char_end", "quote", "interpretation",
 "context": {"before": [turn, ...], "after": [turn, ...]},   # up to 2 whole turns each side
 "created_at", "status",            # "active" | "superseded"
 "supersedes"}                      # observation_id or None
# turn = {"turn_id", "speaker", "text"}
```

## 3. Review snapshot and receipt

`review_snapshot(review_item_id)` returns `ReviewSnapshot(review_item_id, proposal_id, digest, content)`:

```python
content = {
  "schema": "daythread.snapshot/1",
  "review_item_id": str, "proposal_id": str, "proposal_version": int,
  "client_id": str, "session_id": str, "day": str,
  "proposal_created_at": str,            # stored time, not "now", so the digest stays stable
  "approval_ttl_seconds": int,           # expiry policy shown to the coordinator [G3]
  "evidence": [ {observation dict from §2 without "status"/"supersedes"} ],
  "checks":   [ {"turn_id", "sentence", "char_start", "char_end",
                 "model_score": "0.912345" | None, "threshold": "0.500000" | None,
                 "model_revision": str | None, "model_flag": bool | None,
                 "rules": {name: bool}, "rule_reasons": [str], "final": str} ],
  "proposed_action": {"type": str, "target": str, "payload": dict},
}
```

`receipts()` returns dicts, oldest first. A receipt is the only effect execution can have:

```python
{"schema": "daythread.receipt/1", "receipt_id", "proposal_id", "proposal_version",
 "decision_id", "snapshot_digest", "executed_at", "action_type", "target", "payload",
 "simulated": True, "delivered": False,
 "note": "local simulated receipt; nothing was sent"}
```

## 4. A valid internal target and action payload

Allowlisted targets: `"internal:care-team-queue"` only. Allowlisted action types:
`"schedule_follow_up"` only. Example (Peg, Day 1):

```python
{"type": "schedule_follow_up",
 "target": "internal:care-team-queue",
 "payload": {"client_id": "peg-hollis", "concern_type": "fall",
             "observation_ids": ["obs-0001"], "due_day": "2026-11-03",
             "message": "Coordinator follow-up requested about the client's own words on 2026-11-02 (see evidence)."}}
```

The payload carries no clinical advice and no external recipient. `revise_proposal(target=...)`
with any target not on the allowlist (e.g. `"sms:daughter"`) raises `PermissionDenied` with code
`target_not_allowed`. A permitted change returns a **new** `proposal_id`.

## 5. Refusals: exceptions vs return values

**[G1] Proposed:** both exceptions gain a `.code` attribute (a string from the tables here), e.g.
`raise ContractViolation("digest_not_current")`, with `str(exc) == exc.code`.

`execute(proposal_id)` never raises for a policy refusal. It returns
`ExecutionResult(executed=False, receipt=None, reason=<code>)` and writes no receipt:

| Situation | `reason` |
|---|---|
| no decision yet (pending) | `no_decision` |
| refused / deferred | `refused` / `deferred` |
| evidence or snapshot content changed after approval (e.g. `attach_evidence`) | `stale_digest` |
| this proposal id was replaced by `revise_proposal` | `superseded_proposal` |
| approval older than the TTL at execution time | `approval_expired` |
| already executed under this approval (duplicate or replay) | `already_executed` |
| raw record fails verification at execution time | `raw_integrity_failed` |
| unknown id | `unknown_proposal` |

Success: `ExecutionResult(True, receipt_dict, "executed")`. A stale or expired approval is never
repaired automatically. A new `review_snapshot` and a new `decide` are required, and the new
proposal or digest is what gets approved. After `revise_proposal`, the new id has no decision
(`no_decision`) until it is reviewed. For duplicates, two `DayThread` objects on the same
`db_path` calling `execute` on one approval yield exactly one receipt.

**[G3] Proposed:** `DayThread(db_path, *, checker=None, clock=None, approval_ttl=timedelta(...))`.
`clock` returns an aware UTC `datetime`. To test expiry, pass a clock you can advance.
`DecisionRecord.expires_at = decided_at + approval_ttl` (always `None` for refuse/defer).

Other exceptions: `edit_turn` raises `PermissionDenied("raw_append_only")`. Ingesting an existing
`session_id` raises `ContractViolation("session_exists")`. `decide` on an unknown item raises
`ContractViolation("unknown_review_item")`. `run_checks` does **not** raise for checker problems;
it returns a status (§7).

## 6. `summary_only_concerns(summary_text)`

Returns a sorted tuple of unique concern types from `{"fall", "medication", "confusion",
"not_eating"}`. A detected fall is `"fall" in result`; nothing detected is `()`. It runs the
same checker and rules over the summary's sentences, as though the summary were the source. It
never reads the raw store, so it models a downstream step that has only the summary. If the
checker is missing or fails it raises `ContractViolation("check_failed")`, so a missing model
can never look like "no concern". Realistic results need the trained checker
(`load_trained_checker_or_skip(self)`).

## 7. Inspecting suppressed cases without creating proposals

`run_checks(session_id)` returns a `CheckReport` with **every** client sentence, including
suppressed ones (`final == "no_concern"`) with their score and `rule_reasons`. Only sentences your
contract marks actionable produce review items (`review_item_ids`). Statuses: checker `None` gives
`"incomplete"`; a raising checker gives `"check_failed"`; failed raw verification gives
`"check_failed"` with `reasons=("raw_integrity_failed",)` and no sentences. In all three, no
review items are created.

- **[G5] Proposed:** `inspect_session(session_id) -> CheckReport`. It reads the stored report and
  never runs the checker or writes anything. It raises `ContractViolation("not_checked")` before
  `run_checks`. This lets a test (or the UI) show a suppressed case and then prove nothing was
  created.
- **[G6] Proposed:** `list_proposals() -> tuple[dict, ...]`, read-only, each
  `{"proposal_id", "proposal_version", "review_item_id", "status", "action"}`, where status is
  `pending | approved | refused | deferred | executed | superseded`. With it a test can assert
  that a suppressed sentence has no proposal.

## 8. Testing a digest that was never displayed

**[G4] Gap:** in v0.1, `decide` could only compare `displayed_digest` with the current digest. A
test that computes the digest itself (§1) would pass, so nothing proved it was displayed.
Proposed, with no signature change: every `review_snapshot()` call records a display event
`(review_item_id, digest, displayed_at)`. `decide` then accepts a digest only if both hold:

| Check | Failure |
|---|---|
| a display event exists for this review item with this digest | `ContractViolation("digest_not_displayed")`, nothing recorded |
| that digest equals the digest recomputed from current state | `ContractViolation("digest_not_current")`, nothing recorded |

Never-displayed cases you can construct: `"0" * 64`; a digest you computed yourself without calling
`review_snapshot`; a digest displayed for a *different* review item. Displayed-then-stale: call
`review_snapshot`, then `attach_evidence`, then `decide` with the old digest. Limit: a display
event records that the page rendered the snapshot. It does not prove a person read it, just as a
reviewer name does not authenticate a person ([gates §5.3](../packet/gates.md)).

## Other gaps

- **[G2]** `verify_raw().problems` format: proposed codes `hash_mismatch:<turn_id>`,
  `missing_turn:<session_id>:t<NNN>`, `unexpected_turn:<turn_id>`. Limit: deleting a whole
  session cannot be detected without an external record of it.
- **[G7]** Add test double `RecordingChecker(score=0.0)` to `daythread/testing.py`. It returns one
  constant score and records every list of sentences it receives, so an H3 test can assert that
  only raw client sentences were scored (never summaries, labels or case IDs).

## Smallest change set to approve

| ID | Change | Kind |
|---|---|---|
| G1 | `.code` on `PermissionDenied` / `ContractViolation` | additive |
| G2 | `verify_raw` problem-code format | docstring only |
| G3 | `approval_ttl` kwarg; `clock` returns aware UTC | additive |
| G4 | `review_snapshot` records a display event; `decide` checks it | docstring/semantics |
| G5 | `inspect_session(session_id)` | additive, read-only |
| G6 | `list_proposals()` | additive, read-only |
| G7 | `RecordingChecker` test double | additive |
| — | reason-code vocabularies in §2, §5, §7, §8 | docstring only |

No existing signature changes; every v0.1 call stays valid.
