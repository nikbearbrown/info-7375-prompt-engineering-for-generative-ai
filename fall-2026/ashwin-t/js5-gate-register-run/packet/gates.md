# 5. Gates

- **The rules (my words):** [APPROVAL.md](../APPROVAL.md) A1–A7: the proposal and scope (Dec 13, two boards,
  Supriya), a 30-minute expiry from when it is shown (G1), only I approve (A2), the fingerprint over title,
  location, pay, sponsorship wording, description and availability (A3), no / not yet / escalate (A4, G3), the
  evaluation set (A5), the attention budget of five (A6).
- **The code:** [agent5/gate.py](../agent5/gate.py) (`show`, `approve`, `release`); every rule cites its ID.
- **The tests:** [tests/test_gate.py](../tests/test_gate.py) (10), [tests/test_failure.py](../tests/test_failure.py) (3).
- **The log:** [approvals/gate-log.jsonl](../approvals/gate-log.jsonl), append-only: every show, approval,
  refusal and release.
- **What happens when one posting changes:** [the PLANTED change demo](../evidence/fingerprint-change-8041054003-2026-12-13T19-25-20Z/change-result.json):
  one pay figure changed in a copy of the real run; the fingerprint changed (fields `pay`, `description_sha256`);
  my real yes was refused at approve and at release (claim C13).
- **No / not yet / someone else:** closed or contradicted postings are refused; unchecked availability or a failed
  audit is "not yet"; sponsorship questions are escalated to "employer or recruiter" and recorded, never sent (G3).
  The live runs exercised "not yet" for a missing run (`7ef88450`) and the escalation on the real posting; "no"
  was exercised by the simulated 404 and the tests.
- **Skip rate:** 11 of 14 (78.6%) on the evaluation set ([eval/RESULT.md](../eval/RESULT.md)); the filter kept
  1 of 177 in the first live run (C5).
- **Earlier gates:** JS2's [GATE.md](../../js2-loop-tools-diff/GATE.md); JS4's S7 approval in
  [agent5/approve.py](../agent5/approve.py) (kept, not used in JS5).
