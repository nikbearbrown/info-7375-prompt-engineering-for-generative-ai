# 4. Plan

Previous: [action-surface-map](action-surface-map.md). Next: [gates](gates.md).

JS4's plan (two watchers, versioned memory, edge evidence, stop paths, budgets) is
[JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md); its collection, filter and liveness code is
reused unchanged in `js5/boards.py`, `js5/filter.py`, `js5/checks.py`. JS5's plan is the supervised
run around it. Each step produces a record, and each gate is in [gates](gates.md).

| # | step | who | needs | produces (record) | stop condition |
|---|---|---|---|---|---|
| P1 | write APPROVAL.md before the gate code | Claude Code drafts; I set §8 | — | commit `7e87c7f1` (JS5-1) | — |
| P2 | build gate, tests, evaluation set | Claude Code | P1 | commit `a829d477` (JS5-2); 42 tests; 6 wrong versions caught (46 tests after G4, 51 after G7; wrong versions re-run 2026-12-14, CLAIMS C14) | a test fails → fix before any run |
| P3 | evaluate | `js5.evaluate` | P2 | `out/eval/results-*.json` | — (its result binds to the proposal, gate G2) |
| P4 | propose (live) | `js5.propose` | P3 | `out/runs/<run>/`, `out/proposals/` | paused; a board not seen (JS4 rule); 0 candidates |
| P5 | review the sheet; decide | **me** | P4 | `out/approvals/`, `out/decisions.jsonl` | G3 refuses, defers or escalates |
| P6 | write the controlled-failure prediction; commit | **me** | P5 approval | commit of CONTROLLED-FAILURE.md §1 | the script refuses without it |
| P7 | trigger the failure | `scripts/controlled_failure.py` | P6 | `out/failure/casebook-*.json` | — |
| P8 | review and recover; re-propose; approve; export | **me** + `js5.propose --exclude`, `js5.act export` | P7 | new proposal, approval, `out/act/exported-*.json`, tracker | A9 fails again → stop and record |
| P9 | predict the reviewer's findings; commit; run the review | **me**, then `scripts/review_packet.py` | packet | `review/claude-review-*.json` | the script refuses without predictions |
| P10 | judge findings; Gap Account; decision; sign-off | **me** | P9 | [audit-note](audit-note.md), [transfer-reflection](transfer-reflection.md), [SIGNOFF](../SIGNOFF.md) | — |

**Budgets** (`config/gate.json`, JS4 `config/budgets.json` lineage): 3 board GETs and at most 40
liveness GETs per proposal run; 20 fresh GETs per verify/export; at most 2 Claude calls in all of JS5
(the draft report and the review); 8 items per review.

**Replanning triggers** (each one happened or is wired):
- a rule change makes older proposals unusable. This happened on 2026-12-13: eligibility v1.0 → v1.1
  after the first live run, and the first proposal is now refused by G2
  ([APPROVAL §10](../APPROVAL.md));
- a live finding that the ranking cannot show some boards (also 2026-12-13, same section);
- an escalation in the proposal (2026-12-13, [REGISTER §5](../REGISTER.md)): re-propose without the item, or wait for the person named;
- an A9 failure at export: no partial export, re-propose ([CONTROLLED-FAILURE](../CONTROLLED-FAILURE.md)).
