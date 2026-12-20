# 05 · Gates
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

- **The rules (mine):** [APPROVAL.md](../APPROVAL.md), which says: "Only I should be allowed to approve the shortlist".
- **The code:** [js5/gate.py](../js5/gate.py), which says: "decide() returns APPROVE / REFUSE / DEFER / ESCALATE".
- **The tests use my answers:** [tests/test_gate.py](../tests/test_gate.py), which says: "tested against MY expected answers". Results:
  - 14/14 pass, in [logs/05_after_fix.txt](../logs/05_after_fix.txt), which says: "Ran 14 tests";
  - 10 of 10 deliberate wrong versions caught, which says: "10 of 10 wrong versions caught".
- **The gate on the agent's proposal** (filter v1.2's keeps over all 1,717 postings listed on 2026-12-13; the run's own shortlist of *new* postings was empty): **REFUSE**, in [out/dec13/gate_decision.json](../out/dec13/gate_decision.json), which says: "\"decision\": \"REFUSE\"".
- **On my narrowed proposal:** **APPROVE**, in [out/dec13/gate_decision_narrowed.json](../out/dec13/gate_decision_narrowed.json), which says: "\"decision\": \"APPROVE\"".
- **When one posting changes:** [out/dec13/change_one_posting.json](../out/dec13/change_one_posting.json), which says: "location changed to 'Remote' (constructed)".
- **A false alarm my first run exposed, fixed tests-first:** [tests/test_gate_regression.py](../tests/test_gate_regression.py), which says: "equal-opportunity sentence".
- **Who cleared which gate:** [state/approvals.jsonl](../state/approvals.jsonl), which says: "\"approver\": \"Anisha\"".
