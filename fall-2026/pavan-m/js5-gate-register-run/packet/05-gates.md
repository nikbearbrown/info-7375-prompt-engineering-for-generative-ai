# Gates

The earlier JS2 gate sets limits of 4 boards, 10 requests, 60 seconds per run, and 10 seconds per request; its exit codes distinguish completion, incomplete runs, budget exhaustion, and errors. JS4 adds a memory-version check at S7, and JS5 adds the approval gate using a proposal fingerprint, expiry, and four verdicts; `test_gate.py` contains 14 tests.

The Dec 12 verdict was `NOT_YET` for two recorded reasons: source-level liveness was not verified and no approval record existed. That verdict predates the Dec 13 recovery, and the gate has not been run again since.

- [APPROVAL.md](../APPROVAL.md)
- [agent/gate.py](../agent/gate.py)
- [tests/test_gate.py](../tests/test_gate.py)
- [JS4 PLAN.md, S7](../../js4-plan-evidence-memory/PLAN.md)
- [JS2 GATE.md](../../js2-loop-tools-diff/GATE.md)
- [Dec 12 gate verdict](../evidence/gate/gate_2026-12-12T172524_2026-12-12T233451.json)
