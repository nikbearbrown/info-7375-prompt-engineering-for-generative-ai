# DayThread interface reference — v0.5 (2026-12-17)

Status: drafted by Claude (Opus 5.5) at Aditya's request, before he writes his acceptance tests.
v0.2 proposed gaps **[G1]–[G7]** (commit 44b57d53). Aditya accepted all seven on 2026-12-16, with
clarifications to G3 (expiry) and G4 (snapshot requests); v0.3 (f677c264) applied them. **v0.4**
(Aditya's decisions, 2026-12-16 22:35 EST): `decide` requires the exact `snapshot_request_id`
(a signature change Aditya approved); `decide(approve)` at or after the deadline raises; only a
**material** revision creates a new proposal; defer re-queues without extending expiry. Applied to
this document and the pre-build stubs. **v0.5** (Aditya's decisions on the test worksheet,
2026-12-17): unscored sentences kept as `needs_review` (§7); an exact action payload schema and
`payload_not_allowed` (§4); `run_session` budgets, trace entries and one transient retry (§9);
the `FlakyChecker` test double. **v0.5.1** (Aditya, 2026-12-17): one accepted decision per snapshot
request (`snapshot_request_consumed`, §8), and the strict turn budget with no stored overflow
(§9). Claude wrote the specification details marked *Claude's specification*; the rules they
implement are Aditya's. **Implemented 2026-12-18** by Claude (Opus 5.5) with no signature, shape or
reason-code change; the implementation choices the contract leaves open are in §10.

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

Allowlisted targets: `"internal:care-team-queue"` only (`ALLOWED_TARGETS`). Allowlisted action
types: `"schedule_follow_up"` only (`ALLOWED_ACTION_TYPES`). Example (Peg, Day 1):

```python
{"type": "schedule_follow_up",
 "target": "internal:care-team-queue",
 "payload": {"client_id": "peg-hollis", "concern_type": "fall",
             "observation_ids": ["obs-0001"], "due_day": "2026-11-03",
             "message": "Coordinator follow-up requested about the client's own words on 2026-11-02 (see evidence)."}}
```

The payload carries no clinical advice and no external recipient.

**v0.5 exact payload schema (Aditya, 2026-12-17: "Reject external destinations in the target or
payload, including attempts to route through extra fields."** The rules below are *Claude's
specification* of that decision.) The payload is a `dict` with **exactly** the five keys in
`PAYLOAD_KEYS`, no others and none missing:

| Key | Allowed value |
|---|---|
| `client_id` | `str`, equal to the review item's `client_id` (a revision cannot move it to another client) |
| `concern_type` | one of `"fall"`, `"medication"`, `"confusion"`, `"not_eating"` |
| `observation_ids` | non-empty `list` of unique `str`, each an **active** observation of that client |
| `due_day` | `str` `YYYY-MM-DD`, a real calendar date, not earlier than the proposal's `day` |
| `message` | `str`, 1–280 characters after stripping, one line, containing none of: `@`, `://`, `www.`, and, ignoring case, `http`, `mailto:`, `sms:`, `tel:`. After removing `YYYY-MM-DD` dates, it contains no run of 7 or more digits (spaces, `-`, `.`, `(`, `)` and `+` between the digits are ignored) |

Booleans are not accepted where a string or list is required, and nested objects are refused.

**Refusals and their order.** `revise_proposal(proposal_id, *, payload=None, target=None)`
checks, before comparing or storing anything:
1. `target` given and not in `ALLOWED_TARGETS` → `PermissionDenied("target_not_allowed")`;
2. `payload` given and not matching the schema → `PermissionDenied("payload_not_allowed")`.

`payload` replaces the whole payload; partial updates are not supported. If both checks would
fail, the target code wins. A refusal changes **nothing**: no new proposal id, same status, same
`expires_at`, same snapshot digest, no decision, no receipt. An existing valid approval of the
original proposal still executes. A permitted *material* change returns a **new** `proposal_id`; a
no-op returns the same one (§5). Proposals that `run_checks` creates satisfy the same schema.
`execute` checks the stored action again and returns `target_not_allowed` or `payload_not_allowed`
(no receipt) if it fails. That can happen only if the database was edited around the
application.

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
| stored target or payload fails the §4 policy (v0.5; only after a database edit around the app) | `target_not_allowed` / `payload_not_allowed` |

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

**v0.5 unscored sentences (Aditya, 2026-12-17):** "On verified raw input, preserve every unscored
client sentence with final="needs_review", model_score=None and model_flag=None. A missing checker
means incomplete. A checker exception means check_failed. Neither creates actionable items,
proposals or receipts. Never report an unscored sentence as no_concern. Keep raw integrity failure
separate, with no sentence rows. Let inspect_session reflect the result."

| Situation (raw verified unless stated) | `status` | `reasons` | `sentences` |
|---|---|---|---|
| checker scored every sentence | `complete` | `()` | every client sentence, scored |
| `checker=None` | `incomplete` | `("checker_missing",)` | every client sentence, unscored |
| checker raised `TransientCheckerError` | `check_failed` | `("checker_transient",)` | every client sentence, unscored |
| checker raised anything else | `check_failed` | `("checker_failed",)` | every client sentence, unscored |
| raw verification failed | `check_failed` | `("raw_integrity_failed",)` | `()` |

An unscored row has `model_score=None`, `model_flag=None` and `final="needs_review"`, never
`"no_concern"`. `threshold` and `model_revision` are the checker's attributes when a checker object
exists, otherwise `None`. *Claude's specification:* deterministic `rules` and `rule_reasons` are
still computed and recorded, because they do not depend on the model, but they never change an
unscored row's `final`. In every row except `complete`, `review_item_ids == ()` and no proposal or
observation is created. The report is stored, so `inspect_session` returns it. Calling
`run_checks` again on a session whose stored report is not `complete` re-runs the checks and
replaces the stored report (that is the retry path in §9). After a `complete` report it returns
the stored report without calling the checker, so review items are never duplicated.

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
| 6 | that request has not already backed an accepted decision (v0.5.1) | `snapshot_request_consumed` |
| 7 | `displayed_digest` equals the digest recomputed from current state | `digest_not_current` |
| 8 | for `approve` only: `now < expires_at` | `approval_expired` |

**v0.5.1 one decision per request (Aditya, 2026-12-17):** "Each snapshot request may authorize only
one accepted decision. A subsequent decision using the same request must be rejected with
snapshot_request_consumed. A new decision requires a fresh snapshot request. Preserve the existing
display_not_fresh behavior following deferral or material changes." *Claude's specification:*
- A request is **consumed** when a decision bound to it is accepted (approve, refuse or defer). A
  decision that raises records nothing and consumes nothing, so after `approval_expired` the same
  request can still back a `refuse` or `defer`.
- Check 6 comes after check 5. A request used for a `defer`, or displayed before a material
  change, therefore still fails with `display_not_fresh`, as before.
- A new decision on the same item needs a fresh `review_snapshot`. The most recent accepted
  decision is the item's current one, and `execute` acts on that (approved → may execute; refused
  or deferred → `refused` / `deferred`). After `execute` succeeds, a later decision cannot produce
  a second receipt (`already_executed`).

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
- **Reused request (v0.5.1):** `review_snapshot`, `decide(approve)` (accepted), then `decide(refuse)` or a
  second `decide(approve)` with the same request (`snapshot_request_consumed`).
- **Expired:** a fresh, current request, then advance the clock to `expires_at`, then
  `decide(approve)` (`approval_expired`; `list_proposals()` shows no approval).

## 9. Bounded loop: `run_session` (v0.5)

**Aditya's rules (worksheet C8 and 2026-12-17):** 20 turns across all speakers and 40 tool calls
per session; one retry, only for a transient checker failure, charged to the budget; no overrun;
completion on the final allowed step counts as completed; unfinished work at the limit is
`incomplete`, with a non-actionable notice and blocked execution. The mechanics below are
*Claude's specification* of those rules.

`run_session(client_id, session_id, day, turns, *, max_turns=MAX_TURNS, max_tool_calls=MAX_TOOL_CALLS)`
with `MAX_TURNS = 20` and `MAX_TOOL_CALLS = 40`. A test may pass *smaller* budgets to reach a
boundary quickly; larger ones are refused.

**Refused before any step (ContractViolation, nothing recorded):** `invalid_budget` unless
`1 <= max_turns <= 20` and `1 <= max_tool_calls <= 40` (integers); `no_turns` for an empty
list; `session_exists`.

**Steps, in this fixed order. Each tool call costs exactly 1:**

| Phase | Tool call | Uses a turn? | Then |
|---|---|---|---|
| 1, once per turn, in order | `record_turn` (stores it exactly as `ingest_session` would: same `turn_id`, same hash) | yes | next turn |
| 2 | `verify_raw` | no | problems → **halted** |
| 3 | `run_checks`, attempt 1 | no | `complete` → **completed**; `incomplete` (no checker) → `checker_missing` notice, **incomplete**; `("checker_transient",)` → phase 4; other `check_failed` → **halted** |
| 4 | `run_checks`, attempt 2 (the only retry) | no | `complete` → **completed**; anything else → **halted** |

**Budget rule.** Before every tool call, the loop checks the turn budget first, then the
tool-call budget. If the next call is `record_turn` and `turns_used == max_turns`, or
`tool_calls_used == max_tool_calls` and work remains, it does **not** make the call. It appends a
`budget_exhausted` notice and stops with `incomplete`. So `turns_used <= max_turns` and
`tool_calls_used <= max_tool_calls` always hold. If the last allowed call finishes the work, the
exit is `completed` and `budget_remaining` shows 0. Turns not recorded because the budget ran out
are **not stored** (their count is in the notice). The session id is used up.

**v0.5.1 strict turn budget (Aditya, 2026-12-17):** "Accept the strict 20-turn limit. Do not store
overflow turns. Record the exact unprocessed count, issue a non-actionable budget-exhaustion
notice, mark the session incomplete and block execution. Never imply that unprocessed turns were
evaluated." So overflow turns never reach the checker, the raw store, an observation or a
report. No trace entry names their turn ids. The checks do not run on the recorded part either,
because the run stops before `verify_raw`, and `inspect_session` raises `not_checked`.

**No action from an unfinished run.** `incomplete` and `halted` runs create no review items, no
proposals and no receipts, so nothing can be approved or executed. A budget notice never creates
a client concern. `run_session` never calls `decide` or `execute`; a `completed` run leaves its
review items pending for the coordinator.

**`RunResult.trace`:** a tuple of dicts, oldest first. Every entry has exactly these keys:

```python
{"step": int,              # 1, 2, 3 ... consecutive
 "kind": "tool_call" | "notice" | "stop",
 "name": str,              # see below
 "outcome": str,           # see below
 "turns_used": int,        # cumulative, after this entry
 "tool_calls_used": int,   # cumulative, after this entry
 "detail": dict}
```

| kind | name | outcome | detail |
|---|---|---|---|
| `tool_call` | `record_turn` | `"ok"` | `{"turn_id"}` |
| `tool_call` | `verify_raw` | `"ok"` / `"failed"` | `{"problems": [str]}` |
| `tool_call` | `run_checks` | `"ok"` (complete) / `"incomplete"` / `"transient_failure"` / `"failed"` | `{"attempt": 1 or 2, "status", "reasons": [str], "review_item_ids": [str]}` |
| `notice` | `budget_exhausted` | `"not_actionable"` | `{"budget": "turns" or "tool_calls", "limit": int, "pending": "record_turn" or "verify_raw" or "run_checks", "attempt": int or None, "turns_unprocessed": int, "actionable": False}` |
| `notice` | `checker_missing` | `"not_actionable"` | `{"actionable": False}` |
| `stop` | `exit` | the `exit_reason` | `{}` |

Exactly one `stop` entry, always last. Notices and the stop entry do not change the counters. The
number of `tool_call` entries equals the final `tool_calls_used`. `attempt` in a notice is the
`run_checks` attempt that could not be made, or `None` for other pending work.

**`RunResult.budget_remaining`:** exactly `{"turns": max_turns - turns_used, "tool_calls":
max_tool_calls - tool_calls_used}`, never negative.

**Deterministic boundary cases** (assistant and other speakers' turns count as turns):

| Input | Exit | Counters at the end | Trace tail |
|---|---|---|---|
| 20 turns, defaults, `ConstantChecker` | completed | turns 20, tool calls 22, remaining `{"turns": 0, "tool_calls": 18}` | `run_checks` ok, stop |
| 21 turns, defaults | incomplete | turns 20, tool calls 20; `get_turns` has 20 records; `inspect_session` raises `not_checked` | notice `budget: "turns"`, `pending: "record_turn"`, `turns_unprocessed: 1` |
| 3 turns, `max_tool_calls=5` | completed | tool calls 5, remaining tool calls 0 | `run_checks` ok |
| 3 turns, `max_tool_calls=4` | incomplete | tool calls 4 | notice `budget: "tool_calls"`, `pending: "run_checks"`, `attempt: 1` |
| 3 turns, `FlakyChecker()`, `max_tool_calls=6` | completed | tool calls 6; `len(checker.calls) == 2` | `run_checks` transient_failure (attempt 1), `run_checks` ok (attempt 2) |
| 3 turns, `FlakyChecker()`, `max_tool_calls=5` | incomplete | tool calls 5; `len(checker.calls) == 1` | notice `pending: "run_checks"`, `attempt: 2` |
| 3 turns, `FlakyChecker(failures=2)` | halted | `len(checker.calls) == 2`; no third attempt | `run_checks` transient_failure (attempt 1), `run_checks` transient_failure (attempt 2), stop |
| 3 turns, `FailingChecker()` | halted | exactly one `run_checks` entry (no retry) | `run_checks` failed |
| 3 turns, `checker=None` | incomplete | one `run_checks` entry | notice `checker_missing` |
| `max_turns=21` or `max_tool_calls=0` | raises `invalid_budget` | nothing recorded | — |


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
| v0.5 | unscored sentences kept as `needs_review` with `checker_missing` / `checker_failed` / `checker_transient` reasons (§7) | semantics, Aditya's decision |
| v0.5 | exact payload schema; `PermissionDenied("payload_not_allowed")`; refusal changes nothing; execute re-validates (§4, §5) | additive + semantics, Aditya's decision |
| v0.5 | `run_session` defaults `max_turns=20`, `max_tool_calls=40`; `invalid_budget`, `no_turns`; trace and `budget_remaining` shapes; one retry (§9) | additive (defaults only), Aditya's decision |
| v0.5.1 | `snapshot_request_consumed` (§8 check 6); strict turn budget, no stored overflow (§9) | semantics, Aditya's decision |
| v0.5 | `TransientCheckerError` (api.py); `FlakyChecker` test double (testing.py); constants `MAX_TURNS`, `MAX_TOOL_CALLS`, `ALLOWED_TARGETS`, `ALLOWED_ACTION_TYPES`, `PAYLOAD_KEYS` | additive |

Through v0.3 no signature changed. v0.4 adds the required `snapshot_request_id` keyword to `decide`. v0.5 only adds defaults to `run_session`'s two existing keywords. No other signature changed. Metric conventions and the pass mark are not interface. They are Aditya's evaluation gate ([gates §5.4](../packet/gates.md)).

## 10. Implementation choices (Claude's specification, 2026-12-18)

The contract leaves these open; Claude chose them while implementing. Each is reversible, and none
changes a signature, a data shape or an existing reason code.

**How model and rules combine in `run_checks`** ([daythread/rules.py](rules.py)):
- The model alone decides whether a sentence is flagged (`score >= threshold`). Rules never
  create a concern, so a model miss stays a miss: "A rule rescue is not a model hit."
- A flagged sentence is suppressed (`final = "no_concern"`) when any suppression rule fires:
  `negation`, `other_person`, `other_sense`, `remote_history`, `hypothetical` or `near_miss`
  (Aditya's D1 negatives). `rules` always holds all six results; `rule_reasons` names the ones
  that fired. The model's score and flag stay in the row, so a suppressed false alert is reported
  as a rule correction.
- A flagged, unsuppressed sentence is routed to one concern type by vocabulary. If no concern
  vocabulary appears, it becomes `needs_review` with no review item. It stays visible in the
  report but is not sent to the coordinator as an action.
- On the development data, treating the true labels as the model, the rules suppressed 0 of 160
  positives and 148 of 160 negatives. They were written knowing the training templates, so the
  training-split figure is not evidence. The held-out run reports the rules' effect separately
  from the model, as D4 and D6 require.
- Sentences are split on `.`, `!` and `?` followed by whitespace, with a short abbreviation
  list. Spans index the stored text exactly.

**Codes the contract did not name** (all `ContractViolation` unless stated):
- `run_checks` on a session that was never ingested: `unknown_session`.
- `verify_raw` on a session that was never ingested: `ok=False` with
  `("missing_session:<id>",)`.
- `revise_proposal` on an unknown id: `unknown_proposal`. On a superseded proposal:
  `superseded_proposal`. On an executed one: `already_executed`. These state checks come after
  the target and payload refusals.
- `attach_evidence` with an unknown observation, or one belonging to another client:
  `unknown_observation`. Attaching an observation already in the evidence is a no-op.
- `decide` with a decision other than approve, refuse or defer: `invalid_decision` (checked
  first).
- `propose_observation` requires a non-empty interpretation (`interpretation_missing`), because
  Aditya's H2 condition stores the interpretation separately from the quote.

**Audit log.** Every state change and every refused attempt is appended to an `events` table:
- refused decisions, executions, revisions and edits;
- rejected observations.

A refused `decide` records no decision, consumes no request and changes no state. Only the attempt
appears in the log. The dashboard's audit view reads this table.

**Storage.** SQLite, opened per call, with writes in `BEGIN IMMEDIATE` transactions, so two
instances racing on one approval produce one receipt (tested 30 times in a row). SQLite triggers
also refuse UPDATE and DELETE on raw turns. `testing.corrupt_turn_text` drops the trigger, as only
an administrator bypassing the application could.
