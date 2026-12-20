# 05 · Gates

From fetch to action, a posting passes six gates. Any one of them can stop it.

1. **Permission policy:** what may be fetched and written at all ([JS2 GATE](../../js2-loop-tools-diff/GATE.md#permission-policy) <!-- says: "The agent must never send a POST request" -->).
2. **Relevance filter v1.2:** hard gates for level, internship and location, then a score ([JS3 FILTER](../../js3-filter-tool-score/FILTER.md#hard-gates-reject)).
3. **Edge checks:** every step's output is checked before the next step reads it ([JS4 PLAN, Evidence on the edges](../../js4-plan-evidence-memory/PLAN.md#4-evidence-on-the-edges)).
4. **Claim verification:** every claim is re-derived from raw files. One failure withholds the run ([JS4 EVIDENCE_MATRIX](../../js4-plan-evidence-memory/EVIDENCE_MATRIX.md#generator-vs-verifier) <!-- says: "validates every claim by going back to the raw HTTP response files" -->). It did withhold Dec 7 ([CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md#an-unplanned-failure-on-the-way-and-how-it-was-caught) <!-- says: "The live run itself was **WITHHELD**." -->).
5. **The screen for who may hold the job:** escalates citizenship and no-sponsorship restrictions ([screen.py](../agent/screen.py) <!-- says: "restricted to (?:U" -->, [REGISTER.md section 5](../REGISTER.md#5-deferral-stop-and-ask-a-person)).
6. **The human gate:** P1–P10, a fingerprint, an expiry, and REFUSED > ESCALATED > DEFERRED > APPROVED ([APPROVAL.md](../APPROVAL.md#2-the-approval-predicate) <!-- says: "An approval is a line in" -->; 31 tests written first, in [test_gate.py](../tests/test_gate.py) <!-- says: "committed before agent/gate.py" -->).

**Who cleared which gate on this run:** gates 1–5 were cleared by code. Gate 4 was cleared only after the v1.4 fix, which I have not yet reviewed. Gate 6 was cleared for batch 1 by me on 2026-12-07: I opened all 8 postings, approved, and the gate decided `APPROVED` ([APPROVAL.md, approvals given](../APPROVAL.md#approvals-given) <!-- says: "One real approval." -->). Batches 2 and 3 are not cleared.
