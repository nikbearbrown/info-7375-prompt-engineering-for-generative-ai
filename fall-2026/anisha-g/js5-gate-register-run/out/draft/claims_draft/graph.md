# Claim-to-evidence graph (`out/report/report.json`)

| Claim | Verdict | Record | Recomputed from the record |
|---|---|---|---|
| **C1** On my 20 blind candidates the agent skipped 17 of 20. | **SUPPORTED** | `out/eval/result.json` | agent_skip = 17 |
| **C2** I marked 18 of 20 as must-skip, blind, before seeing the agent's decisions. | **SUPPORTED** | `eval/candidates.md` | 18 rows marked yes; file hash matches the frozen one |
| **C3** The agent and I agreed on 17 of 20. | **SUPPORTED** | `out/eval/result.json` | agree = 17 |
| **C4** The agent kept 2 postings I said it must skip (the two 'FP&A Analyst' jobs). | **SUPPORTED** | `out/eval/result.json` | 2 kept-but-must-skip |
| **C5** The gate refused the agent's 3-posting shortlist. | **SUPPORTED** | `out/dec13/gate_decision.json` | decision REFUSE, approver Anisha |
| **C6** The narrowed 1-posting shortlist was approved by Anisha, and the gate said APPROVE. | **SUPPORTED** | `out/dec13/gate_decision_narrowed.json` | decision APPROVE, approver Anisha |
| **C7** Every shortlisted job is live (1 of 1, checked by direct GET at approval). | **SUPPORTED** | `out/dec13/live_at_approval_narrowed.json` | every shortlisted id has a live record |
| **C8** The approval expires 24 hours after it was given. | **SUPPORTED** | `out/dec13/gate_decision_narrowed.json` | expires_at - approved_at = 24 h |
| **C9** Changing one posting's location after approval cancels the approval; adding only spaces does not. | **SUPPORTED** | `out/dec13/change_one_posting.json` | location -> REFUSE, spaces -> APPROVE |
| **C10** All 14 gate tests pass, and the test files are unchanged since frozen. | **SUPPORTED** | `logs/05_after_fix.txt` | all expected lines present |
| **C11** 10 of 10 deliberate wrong versions of the gate were caught by the tests. | **SUPPORTED** | `logs/05_after_fix.txt` | all expected lines present |
| **C12** The live run on 2026-12-13 collected 1,717 postings from 5 boards, all 5 ok. | **SUPPORTED** | `data/dec13/corpus_*.jsonl.gz, summary_*.json` | 1717 postings, 5/5 boards ok |
| **C13** The approved job is a good fit for Nadia's skills. | **UNSUPPORTED** | — | no record names this claim |

```mermaid
graph LR
  C1["C1: On my 20 blind candidates the agent skip…"] -->|SUPPORTED| RC1["out/eval/result.json"]
  C2["C2: I marked 18 of 20 as must-skip, blind, b…"] -->|SUPPORTED| RC2["eval/candidates.md"]
  C3["C3: The agent and I agreed on 17 of 20.…"] -->|SUPPORTED| RC3["out/eval/result.json"]
  C4["C4: The agent kept 2 postings I said it must…"] -->|SUPPORTED| RC4["out/eval/result.json"]
  C5["C5: The gate refused the agent's 3-posting s…"] -->|SUPPORTED| RC5["out/dec13/gate_decision.json"]
  C6["C6: The narrowed 1-posting shortlist was app…"] -->|SUPPORTED| RC6["out/dec13/gate_decision_narrowed.json"]
  C7["C7: Every shortlisted job is live (1 of 1, c…"] -->|SUPPORTED| RC7["out/dec13/live_at_approval_narrowed.json"]
  C8["C8: The approval expires 24 hours after it w…"] -->|SUPPORTED| RC8["out/dec13/gate_decision_narrowed.json"]
  C9["C9: Changing one posting's location after ap…"] -->|SUPPORTED| RC9["out/dec13/change_one_posting.json"]
  C10["C10: All 14 gate tests pass, and the test fil…"] -->|SUPPORTED| RC10["logs/05_after_fix.txt"]
  C11["C11: 10 of 10 deliberate wrong versions of th…"] -->|SUPPORTED| RC11["logs/05_after_fix.txt"]
  C12["C12: The live run on 2026-12-13 collected 1,7…"] -->|SUPPORTED| RC12["data/dec13/corpus_*.jsonl.gz, summary_*.json"]
  C13["C13: The approved job is a good fit for Nadia…"] -->|UNSUPPORTED| RC13["NO RECORD"]
```
