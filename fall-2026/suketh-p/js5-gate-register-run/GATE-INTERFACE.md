# The gate's interface, for the student's pre-code test

Claude Code wrote this page on 2026-12-11, before any gate code existed and before the student's own gate test. It lists only the functions that test calls. The student specified the test in [APPROVAL.md](APPROVAL.md) ("My pre-code gate test changes one field in a synthetic posting…") and chose to write its code. `jobwatch/gate.py` will be written to this interface after that test is committed and seen failing.

The rules behind each outcome come from APPROVAL.md.

## The four functions

```python
from jobwatch import gate

proposal = gate.new_proposal(proposal_id, items=..., scope=..., issued_at=...)
fingerprint = gate.fingerprint(proposal)
decision = gate.new_decision(proposal, decision_id=..., approver=..., verdict=..., decided_at=...)
result = gate.decide(proposal, decision, root=..., now=...)
```

**`gate.new_proposal(proposal_id, *, items, scope, issued_at, batch=1)`** returns the proposal as a dict.
- `proposal_id`: letters, digits, `.`, `_` or `-`, at most 64 characters. It names the file a publication would write.
- `items`: a list of dicts. Each needs `board`, `key`, `title`, `location` and `url`, all strings.
- `scope`: a dict. Any dict is accepted, for example `{"boards": ["greenhouse/anthropic"], "capture_run": "SYNTHETIC"}`.
- `issued_at`: a UTC time written `YYYY-MM-DDTHH:MM:SSZ`. The proposal expires 24 hours later (`proposal["expires_at"]`).

**`gate.fingerprint(proposal)`** returns the SHA-256, in hex, of the proposal's canonical JSON. Any change to any field gives a different fingerprint.

**`gate.new_decision(proposal, *, decision_id, approver, verdict, decided_at)`** returns a decision bound to the proposal as it is at that moment. The decision is a dict with these fields: `decision_id`, `approver`, `verdict`, `proposal_id`, `fingerprint`, `scope`, `expires_at` and `decided_at`. A test may also build this dict by hand.
- `verdict`: `"approve"`, `"refuse"` or `"defer"`.
- `approver`: the gate accepts only the sole approver APPROVAL.md names, `Suketh Reddy Produtoor`.

**`gate.decide(proposal, decision, *, root, now)`** runs the gate and returns a dict:
- `outcome`: `"APPROVED"`, `"REFUSED"`, `"ESCALATED"` or `"DEFERRED"`;
- `reasons`: a list of strings, one per reason found;
- `published`: the path written, or `None`.

How `decide` behaves:
- `root` is the project folder to work in; a test passes a temporary folder. `now` is a UTC time in the same format.
- It writes `approved/<proposal id>.md` under `root` only when the outcome is `APPROVED`. On any other outcome it writes nothing under `approved/`.
- It records every decision ID it sees in `proposals/decisions.jsonl` under `root`. A decision ID seen before is refused ("decision ID already used").
- When the proposal's fingerprint is not the one the decision names, one reason starts with `fingerprint differs`.
- It collects every reason, then picks the outcome in APPROVAL.md's order: refuse, then escalate, then defer.
- An item with no evidence of its checks gives the reason `evidence missing` (a deferral). So a proposal of bare synthetic items is never `APPROVED`. A test of the fingerprint refusal does not need it to be.
