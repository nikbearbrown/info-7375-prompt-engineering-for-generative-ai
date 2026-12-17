# DayThread interface reference — v0.4 (accepted 2026-12-16)

Status: drafted by Claude (Opus 5.5) at Aditya's request, before he writes his acceptance tests.
v0.2 proposed gaps **[G1]–[G7]** (commit 44b57d53). Aditya accepted all seven on 2026-12-16, with
clarifications to G3 (expiry) and G4 (snapshot requests); v0.3 (f677c264) applied them. **v0.4**
(Aditya's decisions, 2026-12-16 22:35 EST): `decide` requires the exact `snapshot_request_id`
(a signature change Aditya approved); `decide(approve)` at or after the deadline raises; only a
**material** revision creates a new proposal; defer re-queues without extending expiry. Applied to
this document and the pre-build stubs. Nothing here is implemented.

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

`review_snapshot(review_item_id)` returns `ReviewSnapshot(review_item_id, proposal_id, digest,
content, request_id, requested_at)`. `request_id` and `requested_at` identify the recorded
snapshot request (§8). They are **not** part of `content`, so they do not change the digest.

```python
content = {
  "schema": "daythread.snapshot/1",
  "review_item_id": str, "proposal_id": str, "proposal_version": int,
  "client_id": str, "session_id": str, "day": str,
  "proposal_created_at": str,            # stored time, not "now", so the digest stays stable
  "expires_at": str,                     # absolute: proposal_created_at + approval_validity [G3]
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
`target_not_allowed`. A permitted *material* change returns a **new** `proposal_id`; a no-op
returns the same one (§5).

## 5. Refusals: exceptions vs return values

**[G1] Accepted:** both exceptions carry a `.code` attribute (a string from the tables here), e.g.
`raise ContractViolation("digest_not_current")`, with `str(exc) == exc.code`.

`execute(proposal_id)` never raises for a policy refusal. It returns
`ExecutionResult(executed=False, receipt=None, reason=<code>)` and writes no receipt:

| Situation | `reason` |
|---|---|
| no decision yet (pending) | `no_decision` |
| refused / deferred | `refused` / `deferred` |
| evidence or snapshot content changed after approval (e.g. `attach_evidence`) | `stale_digest` |
| this proposal id was replaced by `revise_proposal` | `superseded_proposal` |
| `now >= expires_at` at execution time (the snapshot's absolute deadline) | `approval_expired` |
| already executed under this approval (duplicate or replay) | `already_executed` |
| raw record fails verification at execution time | `raw_integrity_failed` |
| unknown id | `unknown_proposal` |

Success: `ExecutionResult(True, receipt_dict, "executed")`. A stale or expired approval is never
repaired automatically. A new `review_snapshot` and a new `decide` are required, and the new
proposal or digest is what gets approved. After `revise_proposal`, the new id has no decision
(`no_decision`) until it is reviewed. For duplicates, two `DayThread` objects on the same
`db_path` calling `execute` on one approval yield exactly one receipt.

**[G3] Accepted, with Aditya's rules (2026-12-16):** `DayThread(db_path, *, checker=None,
clock=None, approval_validity=timedelta(hours=24))`.
- `expires_at = proposal_created_at + approval_validity`, fixed when the proposal is created. It
  is shown in the snapshot `content`, so it is part of the digest.
- No approval, snapshot refresh or deferral extends it. `attach_evidence` keeps the same proposal
  and the same `expires_at`.
- **Material revision only (Aditya, v0.4).** A revision is material when the resulting
  `proposed_action` differs from the current one by canonical JSON (§1). It returns a **new**
  `proposal_id` with its own creation time and its own 24-hour `expires_at`, and it needs a fresh
  snapshot request and a new decision. The old proposal becomes `superseded`, and its deadline
  is unchanged.
- **No-op:** `revise_proposal` with nothing given, or with values identical to the current ones,
  returns the **same** `proposal_id`. It records nothing and leaves `expires_at` unchanged. A
  no-op never resets the clock.
- **Two independent expiry checks.** `decide(decision="approve")` raises
  `ContractViolation("approval_expired")` when `now >= expires_at`, and records no approval
  (v0.4). `execute` checks again on its own: `now >= expires_at` returns
  `ExecutionResult(False, None, "approval_expired")`, with no receipt. That covers an approval
  given before the deadline but executed after it. Refuse and defer are not blocked by expiry.
- **Defer re-queues** (v0.4). The proposal returns to the review queue with status `deferred`. Its
  `expires_at` is unchanged, it needs a fresh snapshot request before the next decision (§8), and
  `execute` returns `deferred` until a new approval exists.
- `clock` returns an aware UTC `datetime`; to test expiry, pass a clock you can advance.
- `DecisionRecord.expires_at` is the proposal's `expires_at` for an approval and `None` for
  refuse or defer.

Other exceptions: `edit_turn` raises `PermissionDenied("raw_append_only")`. Ingesting an existing
`session_id` raises `ContractViolation("session_exists")`. `decide` raises the codes listed in §8. `run_checks` does **not** raise for checker problems;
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

- **Automatic evidence (Aditya, 2026-12-17):** "Document that run_checks creates the evidence
  observation for detected concerns automatically." For every sentence that produces a review
  item, `run_checks` itself stores one observation: `quote` is the sentence exactly as stored,
  `char_start`/`char_end` are that sentence's span in its turn, and `client_id`, `day`, `speaker`
  and `turn_id` come from the verified turn. It passes the same H2 checks as
  `propose_observation` (§2), and its `interpretation` is the fixed machine label
  `"automatic: sentence flagged by run_checks"`, so it is never mistaken for a person's reading.
  It appears in `get_observations` and in that item's snapshot `evidence`, so a review item
  always has evidence without a separate `propose_observation` call. Suppressed sentences get no
  observation. Observations added later with `attach_evidence` are still material changes (§8).
- **[G5] Accepted:** `inspect_session(session_id) -> CheckReport`. It reads the stored report and
  never runs the checker or writes anything. It raises `ContractViolation("not_checked")` before
  `run_checks`. This lets a test (or the UI) show a suppressed case and then prove nothing was
  created.
- **[G6] Accepted:** `list_proposals() -> tuple[dict, ...]`, read-only, each
  `{"proposal_id", "proposal_version", "review_item_id", "status", "action", "created_at", "expires_at"}`, where status is
  `pending | approved | refused | deferred | executed | superseded`. With it a test can assert
  that a suppressed sentence has no proposal.

## 8. Testing a digest that was never displayed

**[G4] Accepted, with Aditya's rules (2026-12-16).** In v0.1, `decide` could only compare
`displayed_digest` with the current digest. A test that computed the digest itself (§1) would
pass, so nothing tied the decision to a display. Now every `review_snapshot()` call records a
**snapshot request** `(request_id, review_item_id, digest, requested_at)`. The record shows that the
snapshot was requested for display, for example by the review page rendering it. **It is not
proof that a person viewed, read or understood the page**, just as a reviewer name does not
authenticate a person ([gates §5.3](../packet/gates.md)).

**v0.4 signature (Aditya approved the change):**
`decide(*, review_item_id, snapshot_request_id, displayed_digest, decision, reviewer, note="")`.
The page submits the exact `request_id` it rendered (from `ReviewSnapshot.request_id`) together
with the digest. That request is validated itself, so a newer request from another tab or a
refresh can never stand in for a stale one. `decide` raises `ContractViolation` and records
nothing on the first failing check, in this order:

| # | Check | Failure code |
|---|---|---|
| 1 | the review item exists | `unknown_review_item` |
| 2 | a snapshot request with this `snapshot_request_id` exists | `snapshot_request_unknown` |
| 3 | that request belongs to this review item | `snapshot_request_wrong_item` |
| 4 | that request's recorded digest equals `displayed_digest` | `digest_not_displayed` |
| 5 | that request was recorded after the item's latest material change (evidence attached, material revision) and after its latest `defer` | `display_not_fresh` |
| 6 | `displayed_digest` equals the digest recomputed from current state | `digest_not_current` |
| 7 | for `approve` only: `now < expires_at` | `approval_expired` |

An accepted decision records `snapshot_request_id`. A `defer` re-queues the item (§5), and every
earlier request for it becomes not fresh.

Cases you can construct:
- **Never displayed:** a real `request_id` with `"0" * 64` or a digest you computed yourself
  (`digest_not_displayed`); a made-up request id (`snapshot_request_unknown`); a request taken
  from a different review item (`snapshot_request_wrong_item`).
- **Displayed, then stale:** `review_snapshot`, then `attach_evidence`, then `decide` with the old
  request and digest (`display_not_fresh`).
- **Another tab's refresh:** tab A gets request R1; the evidence changes; tab B calls
  `review_snapshot` and gets R2. Submitting R1 still fails (`display_not_fresh`), even when R1's
  digest matches R2's because the content changed back.
- **Displayed before a deferral:** `review_snapshot`, `decide(defer)`, then `decide(approve)` with the
  same request (`display_not_fresh`).
- **Expired:** a fresh, current request, then advance the clock to `expires_at`, then
  `decide(approve)` (`approval_expired`; `list_proposals()` shows no approval).

## Other changes

- **[G2] Accepted:** `verify_raw().problems` codes are `hash_mismatch:<turn_id>`,
  `missing_turn:<session_id>:t<NNN>`, `unexpected_turn:<turn_id>`. Limit: deleting a whole
  session cannot be detected without an external record of it.
- **[G7] Accepted:** test double `RecordingChecker(score=0.0)` in `daythread/testing.py`. It returns
  one constant score and records every list of sentences it receives (`.calls`), so an H3 test can
  assert that only raw client sentences were scored (never summaries, labels or case IDs).

## Change set (accepted 2026-12-16)

| ID | Change | Kind |
|---|---|---|
| G1 | `.code` on `PermissionDenied` / `ContractViolation` | additive |
| G2 | `verify_raw` problem-code format | docstring only |
| G3 | `approval_validity` kwarg (default 24 h from proposal creation); absolute `expires_at` in the snapshot; never extended; `clock` returns aware UTC | additive |
| G4 | `review_snapshot` records a snapshot request (not proof of viewing); `decide` checks it and its freshness; `request_id`/`snapshot_request_id` fields with defaults | additive + semantics |
| v0.4 | `decide` requires `snapshot_request_id` (codes 2–7 above); `approval_expired` at decide; material-only revision with no-op returning the same id; defer re-queues without extending expiry | **signature change, approved by Aditya 2026-12-16** |
| G5 | `inspect_session(session_id)` | additive, read-only |
| G6 | `list_proposals()` | additive, read-only |
| G7 | `RecordingChecker` test double | additive |
| 2026-12-17 | `run_checks` stores the evidence observation for each review item (§7), as Aditya's tests already assume | docstring only; no signature change |
| — | reason-code vocabularies in §2, §5, §7, §8 | docstring only |

Through v0.3 no signature changed. v0.4 adds the required `snapshot_request_id` keyword to `decide`; no other signature changed. Metric conventions and the pass mark are not interface. They are Aditya's evaluation gate ([gates §5.4](../packet/gates.md)).
