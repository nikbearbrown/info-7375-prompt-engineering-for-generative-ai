# 05 · Gates: each human approval, tied to what the approver saw
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

- **My rules for a yes (my words, from JS5):** [APPROVAL.md](../APPROVAL.md), which says: "Only I should be allowed to approve the shortlist".
- **The gate code:** [js5/gate.py](../js5/gate.py), which says: "decide() returns APPROVE / REFUSE / DEFER / ESCALATE". **What the approver saw is bound by a fingerprint** of each posting's id, title, location and full text, the run date and the board scope, which says: "§3: id, title, location, text (description, requirements, pay), run date and board scope".
- **Who may approve:** the typed name must match the macOS login, in [js5/approve.py](../js5/approve.py), which says: "APPROVAL REFUSED: approver".

| # | When (IST, 2026-12-21) | What I saw (printed by `js5.approve`, saved) | My action | Gate | Record |
|---|---|---|---|---|---|
| 1 | 06:26:48 | 4 postings, each live-checked at approval | approved all 4 | **REFUSE**: 3 on my must-skip list | [out/dec21/proposal.json](../out/dec21/proposal.json), which says: "FP&A Analyst, Cloud Finance"; [out/dec21/gate_decision.json](../out/dec21/gate_decision.json), which says: "is on my must-skip list" |
| 2 | 06:27:34 | 1 posting (Stripe Data Analyst, Intern), live 06:27:33 | approved, narrowed | **APPROVE** | git commit `7f396f4`; [state/approvals.jsonl](../state/approvals.jsonl), which says: "2026-12-21T06:27:34+05:30" |
| 3 | 06:27:34 approval, judged on the constructed copy | a copy with one closed job added (controlled failure) | none | **REFUSE**: fingerprint changed, job closed | [out/failure/gate_on_constructed.json](../out/failure/gate_on_constructed.json), which says: "the shortlist changed: fingerprint does not match the approved one" |
| 4 | after recovery | the recovered 1-posting shortlist | none: the old approval is **not reused** | fresh approval required | [out/failure/recovered_gate.json](../out/failure/recovered_gate.json), which says: "\"fresh_approval_required\": true" |
| 5 | 06:31:30 | 1 posting, live 06:31:29 | **fresh** approval | **APPROVE** | [out/dec21/gate_decision_narrowed.json](../out/dec21/gate_decision_narrowed.json), which says: "2026-12-21T06:31:30+05:30" and "\"decision\": \"APPROVE\"" |

- **The tests use my answers:** [tests/test_gate.py](../tests/test_gate.py) (JS5, 14 scenarios), which says: "tested against MY expected answers", and my 5 failure cases, [tests/test_failure_cases.py](../tests/test_failure_cases.py), which says: "my 5 deliberate failure cases". Results in [logs/final_tests.txt](../logs/final_tests.txt), which says: "OK" and "10 of 10 wrong versions caught".
