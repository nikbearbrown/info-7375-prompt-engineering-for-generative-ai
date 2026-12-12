# gates — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The gate of
record is [APPROVAL.md](../APPROVAL.md#approval--job-search-agent-5-nishant-u), written by Nishant U
before any gate code.

## What is bound to what
- **The consequential proposal:** the reviewed batch of 8 entries, plus run id, scope, creation and expiry
  times ([APPROVAL: Amendments](../APPROVAL.md#amendments)).
- **Exact content:** a SHA-256 fingerprint of the canonical JSON of that batch
  ([APPROVAL: Fingerprint](../APPROVAL.md#fingerprint)). The approver types its first 12 characters.
- **Responsible decision:** Nishant U, and only that name
  ([APPROVAL: "the only person allowed; Claude, Claude Code and automation may never approve"](../APPROVAL.md#the-approval-predicate)).
- **Checked at the effect boundary, not at review:**
  [APPROVAL: "the recorded fingerprint equals a fresh fingerprint of the proposal taken at the effect boundary"](../APPROVAL.md#the-approval-predicate).

## The predicate, checked at apply
Seven conditions, plus `paused` and `decision_id`. Every failed condition is reported as a reason code
([APPROVAL: The approval predicate](../APPROVAL.md#the-approval-predicate)). The code and its tests:
`agent5/gate.py`, `tests/test_js5_gate.py`, `tests/test_js5_cli.py`, and the six wrong versions in
`tests/js5_mutants.py` ([APPROVAL: Wrong versions](../APPROVAL.md#wrong-versions-the-tests-must-catch)).

## Effects, expiry, rollback
- **Effect:** `approved/<id>.md`, exclusive create, single use.
- **Expiry:** 48 hours after the proposal is created.
- **Rollback limits:** `revoke` stops future use of a decision, but it cannot unread a file, and it cannot
  undo what someone did after reading the shortlist.
- **While review is pending:** nothing is written. A proposal or decision without apply authorizes
  nothing ([APPROVAL: "Absence, silence, a timeout, a model's confidence or a passing test authorize nothing."](../APPROVAL.md#the-approval-predicate)).

## Other outcomes
Refuse, defer and escalate are recorded with who decided and both fingerprints
([APPROVAL: Outcomes](../APPROVAL.md#outcomes)). Refused keys are left out of every later proposal. Since
2026-12-12, every apply outcome is logged ([CLAIMS](../CLAIMS.md#the-graph), row C11).

## The gate tested by a controlled failure
The gate refused a real, recorded approval after memory changed, and the reviewed recovery then passed
([CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)). The refusal
was over-determined by `last_seen`, so the refusal alone did not prove that a posting had left
([CONTROLLED-FAILURE: "A refusal alone therefore does not confirm my prediction."](../CONTROLLED-FAILURE.md)).

## Lineage
JS1's validator rejects anything off schema ([CONTRACT](../CONTRACT.md#claudes-output-schema-validator-rejects-anything-else)).
JS2's approval is a boolean, never "yes" ([GATE](../GATE.md#permission-policy-enforced-in-code-not-in-a-prompt)).
JS4's version check rejects a stale write ([PLAN: Stop conditions](../PLAN.md#stop-conditions-and-refusal-paths)).
