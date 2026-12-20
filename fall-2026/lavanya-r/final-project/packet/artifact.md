# Artifact

> **DRAFT by Claude, 2026-12-17.** Lavanya R checks it.

The artifact is the README Checker itself: the Python package in [`checker/`](../checker/) with its
tests in [`tests/`](../tests/). It is run from the command line; there is no hosted version.

- **How to run it**: the exact commands, toolchain and versions are in the project
  [README](../README.md#commands-from-a-fresh-clone).
- **What one run produces** (`out/<run>/`): `gate.md` and `gate.json` (what the approver saw),
  `approval.json` (the decision), `claude/NN-*.json` (every prompt and raw Claude reply),
  `receipts/step-NN.json` (one per step), `trace.jsonl` (observe, act, decide, record, stop events),
  and `report.md`.
- **A real example**: [out/smoke-gate-2026-12-15/report.md](../out/smoke-gate-2026-12-15/report.md).
- **Fresh-clone check**: [evidence/test-runs/2026-12-17-fresh-clone-same-machine.txt](../evidence/test-runs/2026-12-17-fresh-clone-same-machine.txt)
  (same machine only; the stranger run is separate).
