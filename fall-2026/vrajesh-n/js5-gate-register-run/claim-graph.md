# Claim-to-evidence graph

Recomputed by `python scripts/claim_graph.py claim-graph.md`. A claim is SUPPORTED only if a record exists and its recomputed value matches.

| Claim | Says | Records | Result |
|---|---|---|---|
| C1 | 97.4% skip rate on the live-day listings (2,860 of 2,936) | `proposals/proposal-2026-12-05.json (report)`<br>`results/run-1-propose-console.txt` | SUPPORTED |
| C2 | 76 kept, 10 reviewed, 66 not reviewed | `proposals/proposal-2026-12-05.json (report)` | SUPPORTED |
| C3 | trap skip rate 34 of 44 (77.3%), rule alone | `results/eval-results.json`<br>`results/eval-results.md`<br>`eval/predictions.md (written first)` | SUPPORTED |
| C4 | 6 of 6 controls kept | `results/eval-results.json` | SUPPORTED |
| C5 | 6 of 6 group-E postings kept (agent fooled) | `results/eval-results.json`<br>`eval/skip-set.json (evidence quotes)` | SUPPORTED |
| C6 | gate REFUSED the stale shortlist, the old approval did not cover the recovery, a new approval and recheck gave APPROVED (stand-in approvals) | `controlled-failure/failure-record.txt`<br>`controlled-failure/trigger.py` | SUPPORTED |
| C7 | 8 of 10 real shortlist items live on 2026-12-13, 2 not rechecked | `results/live-recheck-real-shortlist.txt` | SUPPORTED |
| C8 | 48 gate tests pass | `review/8-green-after-audit.txt`<br>`tests/test_gate.py` | SUPPORTED |
| C9 | 24 of 24 mutations caught | `review/5-mutation-checks.txt`<br>`scripts/mutation_check.py` | SUPPORTED |
| C11 | the predicted 2 to 4 dead postings was wrong: 1 found | `controlled-failure/PREDICTION.md`<br>`controlled-failure/failure-record.txt` | SUPPORTED |
| C12 | one changed posting changes the fingerprint and voids the approval | `review/8-green-after-audit.txt`<br>`tests/test_gate.py` | SUPPORTED |
| C13 | after the review, the gate refuses listings older than 14 days, a scope.day that does not match its sources, and an expiry beyond 24 hours | `review/8-green-after-audit.txt`<br>`gate/limits.json` | SUPPORTED |
| C14 | 10 of 44 traps fooled the rule (B-06, group E, three fictional phrasings), not only the 6 in group E | `results/eval-results.json` | SUPPORTED |
| O1 | REMOVED: 'every shortlisted job is live' | (none) | UNSUPPORTED (no record; removed from REPORT.md, see claims/removed-orphan.md) |

Claims in REPORT.md: 13. Unsupported among them: 0. In REPORT.md but not in the graph: none. In the graph but not in REPORT.md: none.
`O1` is shown on purpose: it is the claim with no record that was removed.
