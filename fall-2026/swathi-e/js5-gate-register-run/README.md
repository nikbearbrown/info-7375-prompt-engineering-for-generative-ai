# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

Work in progress. The full README (language, toolchain, exact commands, what ran, sign-off) is written at the end of JS5.

## Implementation choices (2026-12-03)

APPROVAL.md (commit `9bbce585`) was silent or ambiguous on the fourteen points below, which surfaced while the gate tests were written (step C3b). Claude Chat suggested defaults 1-13, which I approved. Decision 14 is my own.

1. **Owner:** the only approver is `Swathi (project owner)`.
2. **Oldest relevant source:** both board listings of the run count as relevant sources for the 48-hour data-age limit.
3. **Boundaries:** an approval is expired at exactly 24 hours; data exactly 48 hours old is still valid.
4. **Outcome names:** use after 24 hours -> `EXPIRED`; a non-owner approver or missing information -> `REFUSE`; new 404 evidence -> `REFUSE`; after revocation -> `REVOKED`; data over 48 hours old at use -> `DEFER`.
5. **Phrase evidence:** section 5.5 phrase evidence is saved into the run record before the raw files are deleted; a proposed posting with no phrase evidence -> `DEFER`.
6. **Phrase matching:** case-insensitive, on the description's plain text, with whitespace collapsed and curly quotes normalised.
7. **Employer:** taken from the board name (`databricks` -> Databricks, `stripe` -> Stripe).
8. **Offer phrase only:** neither refused nor escalated; the phrase is recorded as evidence.
9. **Order:** by board name, then numeric posting ID, ascending.
10. **Revocation:** only the owner can revoke; anyone else -> `REFUSE`.
11. **Escalation response:** records the reviewer's role, the date, a summary and the decision.
12. **PAUSED file:** in the JS5 folder root; status `started` when not paused.
13. **Audit log:** JSON lines; `expiry` is null on non-approval events.
14. **Independent field check:** the gate independently checks posting ID, board, title, location, score and R1-R7 against the saved run record; any mismatch -> `REFUSE`. The fingerprint separately protects the exact proposal after approval.

## Test changes after the red run

One test written before the gate code was changed after the C4 red run. Only its setup changed.

- **Test:** `tests/test_approval_lifecycle.py`, `PendingTests.test_approving_another_proposal_leaves_this_one_pending` (APPROVAL.md 3.3: approving another proposal does not approve the pending one).
- **Reason:** the original setup (C3b) made the "other" proposal by appending " (other run)" to the recorded title of posting 8128744. Decision 14, made after C3b, correctly refuses any proposal whose title differs from the saved run record, so that setup could no longer produce an approval.
- **Change:** the other proposal is now built, unaltered, from a different valid SEEDED run record (`no_phrase_control` from `fixtures/authorization_seeded.json`, a different run_id) and approved at its own fixture time plus one hour. The import line gained the SEEDED helpers it needs. The test's purpose and both assertions are unchanged, and no other existing test was changed.

Decision 11 had no test in C4's first pass. Its tests were added afterwards, before its gate code, in a new file `tests/test_decision11.py`; they failed (missing functions) and then passed after the implementation.

### Dec 5, 2026 (C9b, review finding 1)

**Reason:** check_use and proposal_status now require the run record (review finding 1, expected value 7); assertions unchanged.

**Change:** each call below gained only the argument `run_record=self.record` (or `run_record=record` where the test builds its own record in a local variable). No assertion, expected result or setup changed. Line numbers are in the changed files.

- `tests/test_approval_lifecycle.py`: `check_use` at lines 123, 127, 148, 149, 162, 177, 186, 195, 202, 266; `proposal_status` at lines 85, 115, 172, 216, 223, 254, 272.
- `tests/test_decisions.py`: `check_use` at lines 65, 74 and 75 (`run_record=record`), 85, 105, 111, 116, 222.
- `tests/test_decision11.py`: `proposal_status` at lines 67, 79.

**Committed run scripts:** `evidence/runs/c5-controlled-failure/run.py` and `evidence/runs/c7-gate-demonstration/run.py` reflect the gate at their own commits (`044593d8` and `72f6000a`) and are not re-run. They call `proposal_status` or `check_use` without a run record, so they would not run unchanged against the current gate.
