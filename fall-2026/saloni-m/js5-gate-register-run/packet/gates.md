# 5. Gates

Previous: [plan](plan.md). Next: [pre-mortem](pre-mortem.md).

The full specification of the human gate is [APPROVAL.md](../APPROVAL.md) (written before its code,
commit `7e87c7f1`). JS2's gate decided which runs could overwrite saved state
([JS2 GATE.md](../../js2-loop-tools-diff/GATE.md)). JS5's gates decide what may happen to a shortlist.

| gate | bound to | decision owner | evidence it reads | effect if it passes | rollback limit | expiry | while pending |
|---|---|---|---|---|---|---|---|
| **G1 board complete** (JS4) | each board response's sha256 and count | code (rule set by me) | `meta.total`, 50% drop rule | the board's postings may be used, and absence may count as evidence | — | per run | the board is "not seen"; nothing marked gone |
| **G2 evaluation bound** (A8) | `eval_ref`: sha256 of the results file + rule versions | code | the results file; current `config/eligibility.json` and `FILTER.md` versions | the proposal can be shown as "ready" | — | until the rules change | **refuse**: the 2026-12-13 v1.0 proposal is refused because the rules moved to v1.1 |
| **G3 human decision** (A1–A7) | the proposal's **fingerprint**, typed back by the reviewer as its first 12 characters | **me** (`approvers`) | the review sheet: items, flags, known blind spots | an approval record | I can revoke it (`js5.gate revoke`) at any time before export | `expires_utc` (24 h after the board fetch) | the proposal stays pending; nothing is exported |
| **G4 still true at use** (A9) | every approved item's title, location, description sha256 (Greenhouse and Ashby; APPROVAL §10 G5) | code, by a different path ([CONTROLLED-FAILURE §0](../CONTROLLED-FAILURE.md)) | fresh GETs | the tracker CSV is written | **none after I apply**: the tracker is local and can be deleted, an application cannot be withdrawn by the agent | at each use | no export; the whole approval stops counting |
| **G5 pause** (A5) | `config/PAUSED` | me (`pausers`) | the file's presence | — | delete the file | — | nothing proposes, nothing counts |

**Outcomes G3 can give without a person:** refuse (changed, expired, unbound evaluation, paused),
defer (over the attention budget, unknown liveness, skip rate under half; the last is a tripwire for a broken filter that has not fired on live data, APPROVAL §11), escalate (authorization
wording that needs someone else). All three are tested (`TestGate`). On 2026-12-13 the live proposal's
own outcome was **escalate** ([REGISTER §5](../REGISTER.md)).

**Skip rate and the attempt to fool the agent:** [APPROVAL §11](../APPROVAL.md).
