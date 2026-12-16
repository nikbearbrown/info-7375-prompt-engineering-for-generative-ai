# gates

*Index page compiled by Claude on 2026-12-13 from the documents it links. The rules are Siddi's (APPROVAL.md,
REGISTER.md); the code is Claude's, tested.*

**The approval gate (JS5).**
- What a person approves, and when an approval counts (right approver, same run, same fingerprint, under 24 hours,
  not revoked, same boards): [APPROVAL.md §2](../APPROVAL.md "expects: ## 2. The approval predicate"), in code
  [gate.py](../js5/gate.py "expects: def approval_counts").
- The fingerprint, recomputed from the evidence every time since the controlled failure:
  [gate.py](../js5/gate.py "expects: def current_fingerprint").
- No, not yet, and someone else: [APPROVAL.md §4](../APPROVAL.md "expects: ## 4. The three ways the gate avoids saying yes"),
  split verdicts deferred by [REGISTER.md §6](../REGISTER.md "expects: ## 6. Split verdicts").
- The attention budget of 10: [APPROVAL.md §6](../APPROVAL.md "expects: ## 6. The attention budget"),
  [config/gate.json](../config/gate.json "expects: attention_budget").
- The independent check, which imports nothing from the agent:
  [check/fingerprint_check.py](../check/fingerprint_check.py "expects: It imports nothing from js4/ or js5/").
- Tests: [test_gate.py](../tests/test_gate.py "expects: class EditedInPlace"),
  [test_fingerprint_check.py](../tests/test_fingerprint_check.py "expects: test_4_seeded_approval_cannot_authorize_a_real_proposal").

**Gates from earlier assignments, still in force.**
- The filter's four gates (JS3): [FILTER.md](../../js3-filter-tool-score/FILTER.md "expects: ### Gates (any one fails → rejected, and the record names the gate)"),
  with the years gate widened in [filter v1.2](../config/filter.v1.2.json "expects: years_without_experience_word")
  and its [tests](../tests/test_years_gate.py "expects: test_v1_2_never_lowers_a_v1_1_requirement").
- The loop's budgets and exits (JS2): [GATE.md](../../js2-loop-tools-diff/GATE.md "expects: ## 2. BUDGETS"); this run's
  [budgets.json](../config/budgets.json "expects: claude_calls").

What was expected to go wrong at these gates: [premortem.md](premortem.md "expects: # premortem").
