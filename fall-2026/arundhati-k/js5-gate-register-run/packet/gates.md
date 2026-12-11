# gates — what has to be true before anything is released

> Packet document 5/10. Rules are mine (APPROVAL.md, committed before any gate code); the code that enforces them is linked.

| gate | rule (mine) | code | tested by |
|---|---|---|---|
| markers | my files have no unanswered lines | [open_markers](../jsagent5/gate.py "def open_markers") | `MarkersGate` |
| G1 fingerprint | a yes covers exactly what was shown | [fingerprint](../jsagent5/gate.py "everything shown") | `Fingerprint`, `test_old_yes_does_not_cover_changed_proposal` |
| G2 owner | only me — [§2](../APPROVAL.md "Who may approve: only me") | `record_decision` | `test_only_owner_can_approve` |
| G3 expiry | 24 h — [§1](../APPROVAL.md "Expiry: 24 hours") | `authorize` | `test_yes_stops_counting_after_expiry` |
| G4 scope | same boards, snapshot, filter | `authorize` | `Predicate` |
| G5 live | every item re-checked live at act time; one gone blocks all — [prediction](../CONTROLLED-FAILURE.md "Approved but gone") | `authorize` + C-LIVE | `LiveAtActTime` |
| triage | refuse / escalate (OGS) / defer — [§4](../APPROVAL.md "Northeastern OGS office") | [triage](../jsagent5/gate.py "def triage") | `Triage` |
| budget | 10 per sitting — [§6](../APPROVAL.md "10 per sitting") | `make_proposal` | `Budget` |

Earlier gate (JS2): [GATE.md](../../js2-loop-tools-diff/GATE.md "written before any code")
