# GATE_API.md: the interface of jobwatch/gate.py, written before the code

Written by Claude Code (claude-opus-5-5), 2026-12-13, from APPROVAL.md. This document is a spec only: jobwatch/gate.py does not exist when it is committed. Deepak's own test (tests/js5/test_deepak_gate.py) is written against this interface before the code exists.

```python
from jobwatch import gate

APPROVER = "Deepak Kumaran T S"

item = gate.make_item(key="greenhouse:stripe:1", title="Machine Learning Engineer", location="Seattle",
                      url="https://stripe.com/jobs/search?gh_jid=1", score=13,
                      run_id="20261213T000000Z", raw_sha256="ab" * 32)          # filter_version="v1" by default

p = gate.build_proposal([item, ...],
                        scope={"boards": ["greenhouse:stripe", ...], "collection_date": "2026-12-13"},
                        created_at="2026-12-13T20:00:00Z",
                        expires_at="2026-12-15T20:00:00Z")   # dict; p["fingerprint"] is set
gate.fingerprint(p)                                          # sha256 hex of the canonical JSON (APPROVAL.md section 3)

rec = gate.approval_record(p, approver=APPROVER, at="2026-12-13T21:00:00Z", verdict="APPROVE", reason="...")

lookups = {"greenhouse:stripe:1": {"status": 200, "at": "2026-12-13T20:30:00Z",
                                   "title": "Machine Learning Engineer", "location": "Seattle"}}
v = gate.decide(p, approvals=[rec], lookups=lookups, now="2026-12-13T22:00:00Z", approvers=[APPROVER])
v.verdict          # "APPROVE" | "REFUSE" | "DEFER" | "ESCALATE"
v.reasons          # list of strings
v.items            # {key: {"verdict": ..., "reason": ...}}
v.approved_keys    # keys that may be acted on; empty unless v.verdict == "APPROVE"
v.deferred_count   # items deferred (liveness unverified or over the attention budget)
```

Changing one posting (for example a different title) and building a new proposal gives a different fingerprint. `decide` on the new proposal with the old `rec` returns REFUSE with a reason that contains "fingerprint mismatch".
