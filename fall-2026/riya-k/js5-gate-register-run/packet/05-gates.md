# 05 Gates

Packet document 5 of 10. **The authoritative gate is [APPROVAL.md](../APPROVAL.md)** (committed `0e2ba4f` before any
gate code). Code: [`js5/gate.py`](../js5/gate.py). Tests: [`tests/test_gate.py`](../tests/test_gate.py).

| Gate | Bound to | Who decides | While pending | Expiry | Rollback |
|---|---|---|---|---|---|
| G-shortlist: write the apply-later list | fingerprint of the whole proposal, plus a live re-check of every reviewed posting at write time | me only | nothing is written; deferred items wait | 24 h (`expires_at`, UTC, strict `<`) | delete `state/approved/shortlist-<run>.json` |
| G-escalate: unclear authorization wording | the item | OGS (outside the agent) | item held, never written | none | n/a |
| G-eval: labels before results | `evalset/labels.sha256` | me | eval refuses to run | n/a | n/a |

Wrong versions the tests must catch (APPROVAL §7) and the proof that they do:
`python3 tools/check_wrong_versions.py` → all 5 caught (output in [07-evidence.md](07-evidence.md)).
