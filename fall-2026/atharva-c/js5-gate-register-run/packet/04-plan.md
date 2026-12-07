# 04 · Plan

One run is JS4's plan, S0–S9, unchanged ([JS4 PLAN, Steps](../../js4-plan-evidence-memory/PLAN.md#2-steps) <!-- says: "S8 verify" -->). It is checked acyclic and executable before every run (`python3 -m agent.plan_check`, [plan.json](../plan.json)). JS5 adds three steps after S9 and one human step:

| Step | What | Input → output | Who |
| :--- | :--- | :--- | :--- |
| S10 propose | Build the proposal from the raw files; hold escalated and gone items; cut into batches of ≤ 8 | `out/<run>/raw/` → `proposal.json` | agent ([propose.py](../agent/propose.py)) |
| S11 recheck | Fresh GET of each item in one batch | `proposal.json` → `recheck-*.jsonl` | agent ([recheck.py](../agent/recheck.py)) |
| H1 review | Read every item, type the fingerprint, approve or reject | → `approvals/approvals.jsonl` | **me** ([approve.py](../agent/approve.py)) |
| S12 gate | Recompute the fingerprint from raw; check P1–P10 | → `gate-decisions.jsonl`, `approved/` | agent ([gate.py](../agent/gate.py)) |

**Order on 2026-12-07 (as run):** S0–S9 live at 04:54:10 UTC, then S10, then S11 + S12 for batch 1. H1 at 05:56:59 UTC: I approved batch 1, 8 of 8 reviewed. S12 again at 05:57:41: `APPROVED` ([CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md#recovery-of-the-stale-list-with-review) <!-- says: "Status: done." -->).

**Changes made during the run** (logged, not hidden): verify v1.4 and gate v1.1 ([APPROVAL.md, changes after the runs](../APPROVAL.md#changes-after-the-runs-v11-2026-12-07)).
