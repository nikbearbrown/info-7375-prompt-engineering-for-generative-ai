# Artifact

> Drafted by Claude on 2026-12-17, updated 2026-12-20. Checked by Lavanya R on 2026-12-20, including the three example reports.

The artifact is the README Checker itself: the Python package in [`checker/`](../checker/) with its
tests in [`tests/`](../tests/). It is run from the command line; there is no hosted version.

- **How to run it**: the exact commands, toolchain and versions are in the project
  [README](../README.md#commands-from-a-fresh-clone).
- **What one run produces** (`out/<run>/`): `gate.md` and `gate.json` (what the approver saw),
  `approval.json` (the decision), `claude/NN-*.json` (every prompt and raw Claude reply),
  `receipts/step-NN.json` (one per step), `trace.jsonl` (observe, act, decide, record, stop events),
  and `report.md`.
- **Real examples**: [smoke run](../out/smoke-gate-2026-12-15/report.md); the professor's case B, incorrect config path ([f17 report](../out/dev-2026-12-19-c/f17-greeter-b/report.md)); a wrong filename caught with the file-list check ([d04 report](../out/dev-2026-12-19-c/d04-calculator/report.md)); the outage kept as blocked ([f16 report](../out/dev-2026-12-19-c/f16-greeter-a/report.md)).
- **Its use** in this project: scored against a locked answer key, with a baseline for comparison ([results](../eval/RESULTS.md)).
- **Fresh-clone checks**: [2026-12-17](../evidence/test-runs/2026-12-17-fresh-clone-same-machine.txt) and [2026-12-20](../evidence/test-runs/2026-12-20-fresh-clone-same-machine.txt)
  (same machine only; the stranger run is separate: [STRANGER-RUN.md](../STRANGER-RUN.md)).
