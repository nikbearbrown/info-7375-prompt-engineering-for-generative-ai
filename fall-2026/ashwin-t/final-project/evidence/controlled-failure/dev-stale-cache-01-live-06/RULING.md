# Ruling: restoring the evidence does not restore the authorization

**Run:** `dev-stale-cache-01-live-06` · **Approval:** `ap-0001` · **Ruled by:** Ashwin Thankachan,
2026-12-18, after running the recovery sequence himself.

This file is the human decision attached to the controlled failure. The machine record is
`history.jsonl` beside it (append-only, written by `tracecase change-demo`) and
`evidence/approvals/gate-log.jsonl` (append-only, written by the gate). Neither is edited here.

---

## The requirement

> Restoring the original evidence and restoring authorization are two separate things. Once the
> system detects a change after approval, I want that approval to remain invalid even if the
> original evidence is restored. Otherwise, the requirement for fresh human review could be
> bypassed.
>
> — Ashwin Thankachan, 2026-12-18

This is the rule C-015 already implements. What is new is that it has now been **stated as a
requirement by the person it protects, after watching it hold**, rather than inferred from the
code. It is recorded because the opposite behaviour is the natural-looking "fix": someone meeting
a refusal whose stated reason is no longer true would reasonably reach for making the approval
recoverable. That change must not be made, and now there is a reason on file.

## What was done, and in what order

| at | what | recorded in |
|---|---|---|
| 2026-12-17T17:10:24Z | `ap-0001` approved at a terminal | gate log, entry 21 |
| 2026-12-17T17:11:30Z | change planted in `ev-0055` (`traces/531f17a640ff5bbe.json`) | `history.jsonl`, `event: planted` |
| 2026-12-17T17:11:38Z | release **refused**, `fingerprint_changed` | gate log, entry 22 |
| 2026-12-18T01:37:57Z | all four files restored | `history.jsonl`, `event: restored` |
| 2026-12-18T01:38:11Z | release **refused again**, `approval_spent` | gate log, entry 23 |

## The restoration was complete

From `history.jsonl`, `event: restored`:

- `back_to_approved: true`
- `mismatched: []`
- four files, each `matches: true`:
  `logs/api.log`, `logs/worker.log`, `traces/531f17a640ff5bbe.json`, `deploys/deploys.json`
- `fingerprint_after_restore: 1840cf232a7c3086…` — identical to `approved_fingerprint`

Independently confirmed by `change-demo --status`: `planted: no`, `match: yes`, and both cited
records — `ev-0055` (trace_span) and `ev-0052` (deploy_event) — `verified`.

**So the evidence is not merely similar to what was approved. It is the same bytes.**

## The refusal held, on a different ground

The two refusals have different reasons, and that difference is the finding:

```
entry 22  "reason": "fingerprint_changed"
entry 23  "reason": "approval_spent", "spent_by": ["2026-12-17T17:11:38Z"]
```

At entry 23 the fingerprint matched, so `fingerprint_changed` was no longer available as a reason.
The gate refused on the approval's own history instead, naming the moment it was spent. `spent` is
derived from the append-only log (C-015), never stored, so it cannot be undone by changing files
on disk — which is exactly the bypass the requirement above is about.

Current standing, read from `/api/approvals`:

```
ap-0001   standing: spent   permanent: true
          spent: true       fingerprint_matches: TRUE   changed: []
```

**`spent: true` together with `fingerprint_matches: true` is a state that had never occurred
before tonight**, and it is the one that proves the property. Every earlier spent approval also
had a mismatched fingerprint, so nothing distinguished "dead because the evidence moved" from
"dead because it was already refused once". Now something does. See C-018 for the console changes
this forced.

## What this does not establish

- One approval, one run, one planted change. The property is argued from the gate's derivation
  rule and demonstrated once; it is not measured across cases.
- Nothing here tests a concurrent approval, a second approver, or a window that expires mid-review.
- The fresh-review cycle that follows this ruling is performed in the **sandbox**, not against
  this preserved run. This run folder stays in the state the table above describes: approved,
  planted, refused, restored, refused. It is the evidence and it does not get a happy ending.

## Preservation

- `history.jsonl` — append-only; plant and restore both present, neither edited.
- `evidence/approvals/gate-log.jsonl` — append-only; **both** refusal events present. Entry 22 is
  not superseded by entry 23 and must never be removed as redundant: the pair is the finding.
- `before/` — the pre-plant copies, untouched.
- `docs/screenshots/2026-12-17-planted/` — the console as it appeared while the fingerprint was
  mismatched. Kept as historical evidence; the current screenshots show the restored state.

---

*Addendum, 2026-12-20: this file is unedited above this line. `history.jsonl` now holds four
entries rather than the two the Preservation list describes — a second plant/restore pair written
by `change-demo`, timestamped inside the recording session of that day, kept because the file is
append-only. The file records no actor, so the session is inferred from the clock and not
attributed to anyone. The account
is in [../../../docs/EVIDENCE-APPEND-2026-12-20.md](../../../docs/EVIDENCE-APPEND-2026-12-20.md)
and the gap it exposes is G8 in [../../../packet/audit-note.md](../../../packet/audit-note.md).
The evidence itself is byte-identical to the approved state.*
