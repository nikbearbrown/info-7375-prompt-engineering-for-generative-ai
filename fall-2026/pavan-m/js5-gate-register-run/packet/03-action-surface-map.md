# Action-surface map

The agent's runtime write boundary is `out/`; it reads from `evidence/` but does not write there. The policy enforces GET-only requests over HTTPS to three exact hosts and checks every redirect hop, while the separate gate-report script writes only under `evidence/gate/` when I run it manually.

The JS1 action-surface comparison explains why I chose the lower-autonomy approach rather than letting Claude fetch information for itself. That comparison is about how the task is given to Claude, not the agent's runtime permissions.

- [agent/policy.py](../agent/policy.py)
- [JS2 GATE.md §6 Permission policy](../../js2-loop-tools-diff/GATE.md)
- [scripts/gate_report.py](../scripts/gate_report.py)
- [scripts/_gate_evidence.py](../scripts/_gate_evidence.py)
- [JS1 ACTION_SURFACE.md](../../js1-contract-and-watch/reports/ACTION_SURFACE.md)
- [REGISTER.md §3 Never](../REGISTER.md)
