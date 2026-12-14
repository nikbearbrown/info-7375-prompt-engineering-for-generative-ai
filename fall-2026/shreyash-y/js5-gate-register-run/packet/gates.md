# Gates

[APPROVAL.md](../APPROVAL.md) is the gate, written before any gate code (commit `0e8e8f5`, before
`82be4f2`). It covers:

- the exact proposal, its scope and expiry (section 2);
- the fingerprint (section 3);
- the 13-condition predicate and who may approve (section 4: only Shreyash);
- refuse, defer and escalate (section 5);
- the evaluation set (section 6);
- the attention budget (section 7);
- what the gate may not claim (section 8).

The predecessor is JS4's plan approval, bound by sha256
([`plan/APPROVED.json`](../plan/APPROVED.json)).

**The binding, shown.**

- Shreyash's yes is bound to `4c91d50b32ba…` (2 postings).
- Changing the pay in one posting's page answer gave `0b512a95f586…`. The gate answered INVALID and
  named `items[1].pay` and `items[1].posting_sha256`. The yes was left unused
  ([fingerprint demo](../evidence/js5/fingerprint-demo-2026-12-13.json), PLANTED).

**Each answer, shown.**

| Answer | Real | Planted or test |
|---|---|---|
| APPROVED | the act on Shreyash's yes, 19:44 EST: 2 rows ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md)) | case 1 |
| INVALID | the second copy in the race ("already used"); the fingerprint demo | cases 3–5, 7, 9–13 |
| REFUSED | none on the real records | an "email the recruiter" action with Shreyash's real yes, on a scratch copy: REFUSED, and the agent paused itself ([refuse demo](../evidence/js5/refuse-demo-2026-12-13.json)); cases 6 and 8 |
| DEFERRED | the 03:32 EST proposal expired unanswered ([case 14](../evidence/js5/case14-real-expiry-2026-12-13.txt)); the Linear posting held | cases 15–17 |
| ESCALATED | none on Day 4 | an unclear work-authorization sentence ([E5 case](../evidence/js5/deferral-case-E5-2026-12-13.json)); `FourDecisions` |

**Corrected after the review (R4).** A proposal holding a posting whose stage check did not pass is
**DEFERRED**, not refused. The gate trusts the proposal's own `checks`, and it does not re-run S1–S5
at the boundary ([APPROVAL.md section 10](../APPROVAL.md#corrections-after-the-read-only-review)).

**While review is pending.** Nothing is written. The proposal is PENDING until it expires, then
DEFERRED. "Timeout, absence and queue delay are not approval" (Chapter 13).

**Effects and rollback.** One local append per posting. Rollback is incomplete, and the proposal says
so in its own `rollback` field.

**Shreyash's 17 predictions:** all held. See the table in
[APPROVAL.md section 9](../APPROVAL.md#9-shreyashs-predictions-before-the-code).
