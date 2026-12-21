# Packet link check

87 links, 0 failing.

| Document | Link | Phrase the target must contain | Result |
|---|---|---|---|
| 01-brief.md | [03-action-surface-map.md](03-action-surface-map.md) | the agent never applies | OK: says it |
| 01-brief.md | [../persona/resume.json](../persona/resume.json) | Nadia Okafor | OK: says it |
| 01-brief.md | [../APPROVAL.md](../APPROVAL.md) | Only I should be allowed to approve the shortlist | OK: says it |
| 02-data-boundary.md | [../.gitignore](../.gitignore) | data/*/raw/ | OK: says it |
| 02-data-boundary.md | [03-action-surface-map.md](03-action-surface-map.md) | known bypasses | OK: says it |
| 02-data-boundary.md | [../state/approvals.jsonl](../state/approvals.jsonl) | "approver": "Anisha" | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.lever.co"} | OK: says it |
| 03-action-surface-map.md | [budgets.json](../budgets.json) | liveness_gets_per_run | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | only GET (read-only) is allowed; the agent never applies, messages, emails or logs in | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | WRITE_DIRS = ("data", "out", "state", "logs") | OK: says it |
| 03-action-surface-map.md | [js5/io.py](../js5/io.py) | Every JS5 write goes through the same policy | OK: says it |
| 03-action-surface-map.md | [js4/memory.py](../js4/memory.py) | StaleWrite | OK: says it |
| 03-action-surface-map.md | [budgets.json](../budgets.json) | claude_max_cost_usd_per_run | OK: says it |
| 03-action-surface-map.md | [js5/approve.py](../js5/approve.py) | the typed name must match the; first 8 characters of the shown fingerprint | OK: says it |
| 03-action-surface-map.md | [js5/gate.py](../js5/gate.py) | APPROVERS = {"Anisha"} | OK: says it |
| 03-action-surface-map.md | [js5/gate.py](../js5/gate.py) | EXPIRY = timedelta(hours=24); LIVE_MAX_AGE = timedelta(hours=2); BUDGET = 5 | OK: says it |
| 03-action-surface-map.md | [js5/gate.py](../js5/gate.py) | was revoked at | OK: says it |
| 03-action-surface-map.md | [tools/final_trigger.py](../tools/final_trigger.py) | it can never be reused | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | path {u.path} refused: the agent never applies | OK: says it |
| 04-plan.md | [../js4/run.py](../js4/run.py) | no board ok: STOP, memory not written | OK: says it |
| 04-plan.md | [../js5/gate.py](../js5/gate.py) | decide() returns APPROVE / REFUSE / DEFER / ESCALATE | OK: says it |
| 04-plan.md | [../js5/approve.py](../js5/approve.py) | first 8 characters of the shown fingerprint | OK: says it |
| 04-plan.md | [07-evidence.md](07-evidence.md) | exact commands and observed results | OK: says it |
| 05-gates.md | [APPROVAL.md](../APPROVAL.md) | Only I should be allowed to approve the shortlist | OK: says it |
| 05-gates.md | [js5/gate.py](../js5/gate.py) | decide() returns APPROVE / REFUSE / DEFER / ESCALATE; §3: id, title, location, text (description, requirements, pay), run date and board scope | OK: says it |
| 05-gates.md | [js5/approve.py](../js5/approve.py) | first 8 characters of the shown fingerprint | OK: says it |
| 05-gates.md | [tests/test_review_fixes.py](../tests/test_review_fixes.py) | Written BEFORE the fix | OK: says it |
| 05-gates.md | [logs/review_fixes_before.txt](../logs/review_fixes_before.txt) | FAILED (errors=7) | OK: says it |
| 05-gates.md | [logs/review_fixes_after.txt](../logs/review_fixes_after.txt) | Ran 7 tests | OK: says it |
| 05-gates.md | [js5/approve.py](../js5/approve.py) | APPROVAL REFUSED: approver | OK: says it |
| 05-gates.md | [out/dec21/gate_decision.json](../out/dec21/gate_decision.json) | is on my must-skip list | OK: says it |
| 05-gates.md | [state/approvals.jsonl](../state/approvals.jsonl) | 2026-12-21T06:27:34+05:30; 2026-12-21T06:31:30+05:30 | OK: says it |
| 05-gates.md | [state/approvals.jsonl](../state/approvals.jsonl) | 2026-12-21T06:43:08+05:30 | OK: says it |
| 05-gates.md | [out/failure/gate_on_constructed.json](../out/failure/gate_on_constructed.json) | the shortlist changed: fingerprint does not match the approved one | OK: says it |
| 05-gates.md | [state/revoked.jsonl](../state/revoked.jsonl) | 2026-12-21T06:43:08+05:30 | OK: says it |
| 05-gates.md | [out/failure/recovered_gate.json](../out/failure/recovered_gate.json) | was revoked at | OK: says it |
| 05-gates.md | [state/approvals.jsonl](../state/approvals.jsonl) | 2026-12-21T06:44:47+05:30 | OK: says it |
| 05-gates.md | [state/human_decisions.jsonl](../state/human_decisions.jsonl) | "decision": "REFUSE" | OK: says it |
| 05-gates.md | [state/revoked.jsonl](../state/revoked.jsonl) | 2026-12-21T06:44:47+05:30 | OK: says it |
| 05-gates.md | [state/revoked.jsonl](../state/revoked.jsonl) | 2026-12-21T08:10:15+05:30 | OK: says it |
| 05-gates.md | [out/dec21/gate_decision_narrowed.json](../out/dec21/gate_decision_narrowed.json) | 2026-12-21T08:11:35+05:30; "decision": "APPROVE" | OK: says it |
| 05-gates.md | [tests/test_gate.py](../tests/test_gate.py) | tested against MY expected answers | OK: says it |
| 05-gates.md | [tests/test_failure_cases.py](../tests/test_failure_cases.py) | my 5 deliberate failure cases | OK: says it |
| 05-gates.md | [logs/final_tests_after_fixes.txt](../logs/final_tests_after_fixes.txt) | Ran 30 tests; 10 of 10 wrong versions caught | OK: says it |
| 06-premortem.md | [../FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md) | The failure I expect | OK: says it |
| 06-premortem.md | [../out/failure/claims/graph.md](../out/failure/claims/graph.md) | CONTRADICTED | OK: says it |
| 06-premortem.md | [../out/failure/recovered_gate.json](../out/failure/recovered_gate.json) | was revoked at | OK: says it |
| 07-evidence.md | [logs/BUG_logs_dir_dec21.txt](../logs/BUG_logs_dir_dec21.txt) | Fresh-copy bug found | OK: says it |
| 07-evidence.md | [out/dec21/digest.json](../out/dec21/digest.json) | "gone_confirmed": 35 | OK: says it |
| 07-evidence.md | [logs/BUG_logs_dir_dec21.txt](../logs/BUG_logs_dir_dec21.txt) | Second fresh-copy bug | OK: says it |
| 07-evidence.md | [out/dec21/digest_check_v13.json](../out/dec21/digest_check_v13.json) | mismatches | OK: says it |
| 07-evidence.md | [out/dec21/gate_decision.json](../out/dec21/gate_decision.json) | "decision": "REFUSE" | OK: says it |
| 07-evidence.md | [out/dec21/gate_decision_narrowed.json](../out/dec21/gate_decision_narrowed.json) | "decision": "APPROVE" | OK: says it |
| 07-evidence.md | [../demo/DEMO.md](../demo/DEMO.md) | take 2 | OK: says it |
| 07-evidence.md | [state/revoked.jsonl](../state/revoked.jsonl) | 2026-12-21T08:10:15+05:30 | OK: says it |
| 07-evidence.md | [out/eval/dev/result.md](../out/eval/dev/result.md) | **Agreement:** 17/20 | OK: says it |
| 07-evidence.md | [out/eval/heldout/result.md](../out/eval/heldout/result.md) | **Agreement:** 10/12 | OK: says it |
| 07-evidence.md | [logs/final_tests_after_fixes.txt](../logs/final_tests_after_fixes.txt) | Ran 30 tests; 10 of 10 wrong versions caught; must-skip list ignored | OK: says it |
| 07-evidence.md | [logs/review_fixes_before.txt](../logs/review_fixes_before.txt) | FAILED (errors=7) | OK: says it |
| 07-evidence.md | [out/failure/claims/graph.md](../out/failure/claims/graph.md) | CONTRADICTED | OK: says it |
| 07-evidence.md | [out/failure/gate_on_constructed.json](../out/failure/gate_on_constructed.json) | "decision": "REFUSE" | OK: says it |
| 07-evidence.md | [out/failure/recovered_claims/graph.md](../out/failure/recovered_claims/graph.md) | SUPPORTED | OK: says it |
| 07-evidence.md | [out/failure/recovered_gate.json](../out/failure/recovered_gate.json) | was revoked at | OK: says it |
| 07-evidence.md | [js4/policy.py](../js4/policy.py) | only GET (read-only) is allowed | OK: says it |
| 07-evidence.md | [js5/claimcheck.py](../js5/claimcheck.py) | separate code from js5/report.py | OK: says it |
| 07-evidence.md | [logs/clean_clone_0703_IST.txt](../logs/clean_clone_0703_IST.txt) | Ran 30 tests in 0.025s; GATE on the recovered shortlist: REFUSE | OK: says it |
| 07-evidence.md | [eval/heldout/candidates.md](../eval/heldout/candidates.md) | Customer Success Operations Analyst | OK: says it |
| 07-evidence.md | [eval/heldout/candidates.frozen.sha256](../eval/heldout/candidates.frozen.sha256) | candidates.md | OK: says it |
| 08-artifact.md | [README](../README.md) | Exact commands | OK: says it |
| 08-artifact.md | [js4/run.py](../js4/run.py) | One run of the agent, in PLAN v1.3 order | OK: says it |
| 08-artifact.md | [js4/run.py](../js4/run.py) | no board ok: STOP, memory not written; edge violated: STOP before S5, memory not written; second StaleWrite: pending delta saved, STOP | OK: says it |
| 08-artifact.md | [budgets.json](../budgets.json) | board_list_requests_per_run | OK: says it |
| 08-artifact.md | [js4/policy.py](../js4/policy.py) | Permission policy, enforced in code | OK: says it |
| 08-artifact.md | [js4/memory.py](../js4/memory.py) | StaleWrite | OK: says it |
| 08-artifact.md | [js4/run.py](../js4/run.py) | the digest is computed by code from the trace | OK: says it |
| 08-artifact.md | [js5/gate.py](../js5/gate.py) | def fingerprint(proposal) | OK: says it |
| 08-artifact.md | [js5/claimcheck.py](../js5/claimcheck.py) | it imports nothing from it | OK: says it |
| 09-audit-note.md | [../review/claude-review-2026-12-21.md](../review/claude-review-2026-12-21.md) | The approval is not bound to anything the approver saw | OK: says it |
| 09-audit-note.md | [../review/prompt.txt](../review/prompt.txt) | Be a hard, specific reviewer | OK: says it |
| 09-audit-note.md | [../logs/review_fixes_before.txt](../logs/review_fixes_before.txt) | FAILED (errors=7) | OK: says it |
| 09-audit-note.md | [../logs/review_fixes_after.txt](../logs/review_fixes_after.txt) | Ran 7 tests | OK: says it |
| 09-audit-note.md | [../out/eval/heldout/result.md](../out/eval/heldout/result.md) | **Agreement:** 10/12 | OK: says it |
| 10-transfer-reflection.md | [../out/eval/heldout/result.md](../out/eval/heldout/result.md) | **Agreement:** 10/12; Finance & Strategy Analyst Rotational Program | OK: says it |
| 10-transfer-reflection.md | [../out/eval/dev/result.md](../out/eval/dev/result.md) | **Agreement:** 17/20 | OK: says it |
| 10-transfer-reflection.md | [../out/dec21/gate_decision.json](../out/dec21/gate_decision.json) | is on my must-skip list | OK: says it |
| 10-transfer-reflection.md | [../out/failure/recovered_gate.json](../out/failure/recovered_gate.json) | was revoked at | OK: says it |
| 10-transfer-reflection.md | [../state/approvals.jsonl](../state/approvals.jsonl) | 2026-12-21T06:44:47+05:30 | OK: says it |
