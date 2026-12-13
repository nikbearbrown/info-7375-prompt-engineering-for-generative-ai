# Packet link check

61 links, 0 failing.

| Document | Link | Phrase the target must contain | Result |
|---|---|---|---|
| 01-brief.md | [APPROVAL.md](../APPROVAL.md) | Only I should be allowed to approve | OK: says it |
| 01-brief.md | [03-action-surface-map.md](03-action-surface-map.md) | Action-surface map | OK: says it |
| 01-brief.md | [10-transfer-reflection.md](10-transfer-reflection.md) | NARROW | OK: says it |
| 02-data-boundary.md | [REGISTER.md §1](../REGISTER.md) | Label _(me)_ | OK: says it |
| 02-data-boundary.md | [.gitignore](../.gitignore) | data/*/raw/ | OK: says it |
| 02-data-boundary.md | [REGISTER.md](../REGISTER.md) | My laptop only (`~/.claude/`), never in this folder | OK: says it |
| 02-data-boundary.md | [persona/resume.json](../persona/resume.json) | FICTIONAL PERSONA | OK: says it |
| 02-data-boundary.md | [REGISTER.md](../REGISTER.md) | Not used by this agent | OK: says it |
| 02-data-boundary.md | [REGISTER.md §4](../REGISTER.md) | Nadia is fictional, so she cannot give real consent | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.lever.co"} | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | the agent never applies, messages, emails or logs in | OK: says it |
| 03-action-surface-map.md | [js4/liveness.py](../js4/liveness.py) | Redirects, other codes, non-JSON bodies | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | WRITE_DIRS = ("data", "out", "state", "logs") | OK: says it |
| 03-action-surface-map.md | [js5/io.py](../js5/io.py) | Every JS5 write goes through the same policy | OK: says it |
| 03-action-surface-map.md | [js4/claims.py](../js4/claims.py) | Claude (claude -p, no tools) | OK: says it |
| 03-action-surface-map.md | [js5/gate.py](../js5/gate.py) | APPROVERS = {"Anisha"} | OK: says it |
| 03-action-surface-map.md | [js5/gate.py](../js5/gate.py) | EXPIRY = timedelta(hours=24); BUDGET = 5 | OK: says it |
| 03-action-surface-map.md | [REGISTER.md §3](../REGISTER.md) | The agent should never apply for jobs | OK: says it |
| 03-action-surface-map.md | [js4/policy.py](../js4/policy.py) | only GET (read-only) is allowed | OK: says it |
| 03-action-surface-map.md | [REGISTER.md](../REGISTER.md) | Names of people inside posting texts were not checked | OK: says it |
| 04-plan.md | [APPROVAL.md](../APPROVAL.md) | This file is committed before any gate code exists | OK: says it |
| 04-plan.md | [APPROVAL.md](../APPROVAL.md) | This file is committed before any gate code exists | OK: says it |
| 04-plan.md | [eval/gate_scenarios.md](../eval/gate_scenarios.md) | written BEFORE any gate code or test exists | OK: says it |
| 04-plan.md | [the JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) | Job-Search Agent 4 | OK: says it |
| 04-plan.md | [the JS4 README](../../js4-plan-evidence-memory/README.md) | PLAN.md §1–11, PREMORTEM.md and the 2026-11-27 write-ups were written by Claude Code | OK: says it |
| 05-gates.md | [APPROVAL.md](../APPROVAL.md) | Only I should be allowed to approve the shortlist | OK: says it |
| 05-gates.md | [js5/gate.py](../js5/gate.py) | decide() returns APPROVE / REFUSE / DEFER / ESCALATE | OK: says it |
| 05-gates.md | [tests/test_gate.py](../tests/test_gate.py) | tested against MY expected answers | OK: says it |
| 05-gates.md | [logs/05_after_fix.txt](../logs/05_after_fix.txt) | Ran 14 tests | OK: says it |
| 05-gates.md | [out/dec13/gate_decision.json](../out/dec13/gate_decision.json) | "decision": "REFUSE" | OK: says it |
| 05-gates.md | [out/dec13/gate_decision_narrowed.json](../out/dec13/gate_decision_narrowed.json) | "decision": "APPROVE" | OK: says it |
| 05-gates.md | [out/dec13/change_one_posting.json](../out/dec13/change_one_posting.json) | location changed to 'Remote' (constructed) | OK: says it |
| 05-gates.md | [tests/test_gate_regression.py](../tests/test_gate_regression.py) | equal-opportunity sentence | OK: says it |
| 05-gates.md | [state/approvals.jsonl](../state/approvals.jsonl) | "approver": "Anisha" | OK: says it |
| 06-premortem.md | [FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md) | This file is committed before anything is triggered | OK: says it |
| 06-premortem.md | [FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md) | I expect the final report might say all shortlisted jobs are live even when one is closed | OK: says it |
| 06-premortem.md | [out/failure/claims/graph.md](../out/failure/claims/graph.md) | CONTRADICTED | OK: says it |
| 06-premortem.md | [out/failure/recovered/claims/graph.md](../out/failure/recovered/claims/graph.md) | SUPPORTED | OK: says it |
| 06-premortem.md | [FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md) | My review of the recovery | OK: says it |
| 06-premortem.md | [FRICTIONAL.md](../FRICTIONAL.md) | Sitting 3 | OK: says it |
| 06-premortem.md | [the JS4 PREMORTEM.md](../../js4-plan-evidence-memory/PREMORTEM.md) | Shared memory will fail by a lost update | OK: says it |
| 07-evidence.md | [out/claims/graph.md](../out/claims/graph.md) | Claim-to-evidence graph | OK: says it |
| 07-evidence.md | [out/draft/claims_draft/graph.md](../out/draft/claims_draft/graph.md) | The approved job is a good fit for Nadia's skills | OK: says it |
| 07-evidence.md | [out/report/report.md](../out/report/report.md) | Final report (JS5) | OK: says it |
| 07-evidence.md | [out/eval/result.md](../out/eval/result.md) | Agent skip rate | OK: says it |
| 07-evidence.md | [eval/candidates.frozen.sha256](../eval/candidates.frozen.sha256) | eval/candidates.md | OK: says it |
| 07-evidence.md | [logs/run_dec13_STOPPED_AT_S11.txt](../logs/run_dec13_STOPPED_AT_S11.txt) | STOPPED at S11 | OK: says it |
| 07-evidence.md | [logs/06_recount_dec13_after_stop.txt](../logs/06_recount_dec13_after_stop.txt) | real digest mismatches | OK: says it |
| 08-artifact.md | [out/dec13/proposal.json](../out/dec13/proposal.json) | FP&A Analyst, Cloud Finance | OK: says it |
| 08-artifact.md | [out/dec13/proposal_narrowed.json](../out/dec13/proposal_narrowed.json) | Data Analyst, Intern | OK: says it |
| 08-artifact.md | [out/report/report.md](../out/report/report.md) | Every shortlisted job was live as of | OK: says it |
| 08-artifact.md | [js4/policy.py](../js4/policy.py) | only GET (read-only) is allowed | OK: says it |
| 08-artifact.md | [REGISTER.md §3](../REGISTER.md) | send emails or messages | OK: says it |
| 09-audit-note.md | [review/prompt.txt](../review/prompt.txt) | Be a hard, specific reviewer | OK: says it |
| 09-audit-note.md | [review/claude-review-2026-12-14.md](../review/claude-review-2026-12-14.md) | The gate was never run on the agent's live-run shortlist | OK: says it |
| 09-audit-note.md | [tests/test_claimcheck.py](../tests/test_claimcheck.py) | Review findings #3 and #4 | OK: says it |
| 09-audit-note.md | [10-transfer-reflection.md](10-transfer-reflection.md) | NARROW | OK: says it |
| 10-transfer-reflection.md | [out/eval/result.md](../out/eval/result.md) | Agent skip rate | OK: says it |
| 10-transfer-reflection.md | [out/dec13/gate_decision.json](../out/dec13/gate_decision.json) | REFUSE | OK: says it |
| 10-transfer-reflection.md | [out/failure/claims/graph.md](../out/failure/claims/graph.md) | CONTRADICTED | OK: says it |
| 10-transfer-reflection.md | [09-audit-note.md](09-audit-note.md) | My judgments | OK: says it |
