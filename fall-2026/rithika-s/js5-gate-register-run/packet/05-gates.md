# Gates

Packet document 05 of 10. Drafted with Claude (claude.ai, 2026-12-13); every link below was opened by tools/check_links.py, which checks the quoted text is in the target.

Seven predicates decide whether an approval counts; the gate and an independent standard-library verifier both check them. Budget overflow is DEFER; location outside Boston/remote is ESCALATE; a pause file stops everything.

## Links

- [The gate](../js5/gate.py) - says: "def check_approval"
- [The independent verifier](../checks/verify_approval.py) - says: "def verify"
- [Over-budget items can only be deferred (test)](../tests/test_js5_gate.py) - says: "test_t7_items_past_budget_are_defer_and_cannot_be_approved"
- [Pause stops the verifier too](../evidence/js5/pause-check-verifier.txt) - says: "predicate 5: FAIL"
- [Known gaps after the audit](../APPROVAL.md) - says: "Gaps found by the audit"
