# Link check

| Document | Link text | Target | The target must contain | Result |
|---|---|---|---|---|
| 01-brief.md | Where the agent came from: JS4 README | `../../js4-plan-evidence-memory/README.md` | "Early Bird" | ok |
| 01-brief.md | The rule it applies (JS3 filter) | `../../js3-filter-tool-score/FILTER.md` | "R4" | ok |
| 01-brief.md | What this assignment added: the gate | `../APPROVAL.md` | "fingerprint" | ok |
| 02-data-boundary.md | The register, section 1 | `../REGISTER.md` | "Data: every source and file" | ok |
| 02-data-boundary.md | The allow-list the code enforces | `../earlybird/policy.py` | "api.lever.co" | ok |
| 02-data-boundary.md | Who may approve | `../config/approvers.json` | "Vrajesh Mathurbhai Nasit" | ok |
| 03-action-surface-map.md | The approval gate | `../APPROVAL.md` | "What the gate will never do" | ok |
| 03-action-surface-map.md | Redirect refusal, tested in JS4 | `../../js4-plan-evidence-memory/tests/test_redirects.py` | "refuses_a_redirect" | ok |
| 03-action-surface-map.md | Terminal-only approval, tested here | `../tests/test_gate.py` | "null_device" | ok |
| 04-plan.md | JS4 plan, v2 with its machine-readable plan block | `../../js4-plan-evidence-memory/PLAN.md` | "json plan" | ok |
| 04-plan.md | JS5 APPROVAL.md, written first | `../APPROVAL.md` | "written 2026-12-06, before any gate code" | ok |
| 04-plan.md | Red before code | `../review/1-red-before-code.txt` | "No module named 'gate'" | ok |
| 05-gates.md | Approval predicate | `../APPROVAL.md` | "The approval predicate: when a yes counts" | ok |
| 05-gates.md | The verifier, JS4 | `../../js4-plan-evidence-memory/earlybird/verify.py` | "imports nothing" | ok |
| 05-gates.md | Gate tests | `../tests/test_gate.py` | "test_an_escalation_beats_a_deferral" | ok |
| 06-premortem.md | JS4 premortem as written | `../../js4-plan-evidence-memory/PLAN.md` | "the two workers will lose each other's notes" | ok |
| 06-premortem.md | JS4 premortem triggered | `../../js4-plan-evidence-memory/results/premortem-triggered.txt` | "LOST UPDATE" | ok |
| 06-premortem.md | JS5 prediction, committed before the trigger | `../controlled-failure/PREDICTION.md` | "I expect 2 to 4 of the 10 to answer 404" | ok |
| 06-premortem.md | JS5 result | `../controlled-failure/failure-record.txt` | "dead postings found: 1 of 10" | ok |
| 07-evidence.md | JS4 evidence matrix | `../../js4-plan-evidence-memory/evidence-matrix.md` | "Tool evidence matrix" | ok |
| 07-evidence.md | Evaluation results | `../results/eval-results.md` | "Items the agent kept but should have skipped" | ok |
| 07-evidence.md | Claim graph | `../claim-graph.md` | "UNSUPPORTED" | ok |
| 07-evidence.md | Mutation checks | `../review/5-mutation-checks.txt` | "24 of 24 mutations caught" | ok |
| 08-artifact.md | The proposal and its report | `../proposals/proposal-2026-12-05.json` | "not_reviewed" | ok |
| 08-artifact.md | Live recheck of the real shortlist | `../results/live-recheck-real-shortlist.txt` | "'live': 8" | ok |
| 09-audit-note.md | Predictions, written first | `../audit/predictions.md` | "What I predict a reviewer will find" | ok |
| 09-audit-note.md | Reviewer findings and judgments | `../audit/reviewer-findings.md` | "Reviewer findings" | ok |

27 links checked, 0 broken or wrong.
