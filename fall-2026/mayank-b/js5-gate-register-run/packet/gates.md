# gates

Packet document 5 of 10 (Ch15 L122). [plan.md](plan.md) invokes this gate at P3/P4 and P6/P7. The authoritative text is [APPROVAL.md](../APPROVAL.md), written before the gate code. This page lists each gate with what binds it.

## G-shortlist: the one consequential effect

| Element | Value | Where |
|---|---|---|
| Proposal | the exact 10 postings + 61 queued + 1 held, scope, six action fields | `proposals/<id>.json`; the person sees `<id>.review.md` |
| Content binding | SHA-256 of the canonical JSON of the **whole** proposal; the timestamp is not bound (§12 change 2) | `src/js5/canon.py` |
| Fresh fingerprint at the effect boundary | re-derived from live per-posting requests by separate code | `src/js5/fresh.py`, `src/js5/execute.py` |
| Approver | the approver field must read exactly "Mayank Bhadrasen" (the code checks the name, not the person; Mayank typed both approve commands himself, [f1-chat](../notes/f1-chat-2026-12-10.txt)); typed confirm = first 12 hex of the fingerprint | `gate.predicate` conditions 2–3 |
| Expiry | 24 h after the decision, UTC; the check is given `now` | condition 5 |
| Revocation | `decisions/<id>.revoked.json` | condition 6 |
| Single use | O_CREAT\|O_EXCL marker before the write | condition 7, `gate.consume` |
| Evidence | the evidence block of the proposal; `runs/<id>/evaluated.jsonl` | APPROVAL §1 |
| Effects | one local file; nothing external | APPROVAL §1 |
| Rollback | delete the file: complete for the file, partial for what was read | APPROVAL §1 |
| While review is pending | nothing is written; queued items stay unapproved; silence approves nothing | APPROVAL §6 |
| Refuse / defer / escalate | `js5.py decide --outcome refuse\|defer\|escalate --reason … [--to OGS\|TA]` | APPROVAL §4 |

## G-posting: per-posting holds by the agent
- Rules 5–7 (defer, escalate) keep a posting off the list until a person reads it ([APPROVAL.md §5](../APPROVAL.md)).
- Exercised in the live run: 1 escalation (5445806008, export control).
- Exercised by eval E8: 1 deferral of the planted lie.

## What the gates were seen to do
- **Refused a stale approval:** the F1 run, [CONTROLLED-FAILURE.md §5](../CONTROLLED-FAILURE.md).
- **Allowed one write:** the recovery run, [CONTROLLED-FAILURE.md §9](../CONTROLLED-FAILURE.md).
- **Refused a second use:** the replay attempt.
- **Tests:** 40 tests, including the three Ch13 wrong versions planted and caught.
