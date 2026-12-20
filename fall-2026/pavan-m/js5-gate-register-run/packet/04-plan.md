# Plan

The JS4 plan defines nine stages, S1–S9, with S9 independently recomputing the report's numbers. JS5 adds a separate approval step after the JS4 run: `scripts/gate_report.py` builds a proposal from `decisions.jsonl`, calculates fingerprints with and without the two exclusions, and calls `check_approval`; it does not run as part of `run_js4`.

- [JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md)
- [scripts/gate_report.py](../scripts/gate_report.py)
