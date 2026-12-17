# gates — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The gate of
record is [APPROVAL.md](../APPROVAL.md#approval--job-search-agent-5-nishant-u), written by Nishant U
before any gate code.

## What is bound to what
- **The consequential proposal:** the reviewed batch of at most 8 entries
  ([APPROVAL: "an approval covers only the batch of at most 8 entries I reviewed"](../APPROVAL.md#amendments)).
- **Exact content:** APPROVAL's Fingerprint section defines SHA-256 over the *whole* proposal
  ([APPROVAL: "Not a subset of fields."](../APPROVAL.md#fingerprint)). The amendment narrowed approval to the
  batch but did not amend that section. The code fingerprints the batch: `run_id`, `run_date`, `scope`,
  `created_at`, `expires_at` (`agent5/attention.py` `BATCH_FIELDS`), the batch order, budget and size, and
  the shown entries. Decisions also record the whole-proposal fingerprint (`proposal_fingerprint`). The
  approver types the first 12 characters of the batch fingerprint.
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
- **Expiry:** 48 hours after the proposal is created, or earlier if a later run changes the memory record
  of any posting on it ([APPROVAL: The proposal](../APPROVAL.md#the-proposal)). The code enforces the "or
  earlier" part only at `apply`, through the fingerprint.
- **Rollback limits:** `revoke` stops future use of a decision, but it cannot unread a file, and it cannot
  undo what someone did after reading the shortlist.
- **While review is pending:** nothing is written. A proposal or decision without apply authorizes
  nothing ([APPROVAL: "Absence, silence, a timeout, a model's confidence or a passing test authorize nothing."](../APPROVAL.md#the-approval-predicate)).

## Other outcomes
Refuse, defer and escalate are recorded with who decided and both fingerprints
([APPROVAL: Outcomes](../APPROVAL.md#outcomes)). Refused keys are left out of every later proposal. Since
2026-12-12, every apply outcome is logged ([CLAIMS](../CLAIMS.md#the-graph), row C11).

## The gate tested by a controlled failure
The gate refused a real, recorded approval after memory changed. It has no separate check for new
entries; the fingerprint mismatch refused the whole batch. The reviewed recovery then passed
([CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)). The refusal
was over-determined by `last_seen`, so the refusal alone did not prove that a posting had left
([CONTROLLED-FAILURE: "A refusal alone therefore does not confirm my prediction."](../CONTROLLED-FAILURE.md)).

## Lineage
JS1's validator rejects anything off schema ([CONTRACT](../CONTRACT.md#claudes-output-schema-validator-rejects-anything-else)).
JS2's approval is a boolean, never "yes" ([GATE](../GATE.md#permission-policy-enforced-in-code-not-in-a-prompt)).
JS4's version check rejects a stale write ([PLAN: Stop conditions](../PLAN.md#stop-conditions-and-refusal-paths)).

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **B2.** Before: the batch fingerprint over run id, scope and times was attributed to APPROVAL's Fingerprint and Amendments sections, which say something else. The code and APPROVAL now appear separately.
- **B1.** Before: "Expiry: 48 hours after the proposal is created." APPROVAL's "or earlier" clause was missing.
- **A8.** Added that the gate has no check for new entries.
