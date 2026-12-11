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

## Added after the student's test (2026-12-11)

The page above is what the student's test was written against: the test was committed in `1a0e3f5f` and seen failing before any gate code existed. The gate committed in `73a4eff9` accepts every call above unchanged. Everything it adds is optional and has a default:

- `new_proposal` also takes `queue_total` (default: the number of postings), `deferred_keys` (default: none) and `reason` (default: "proposed for checking by hand; each posting carries its checks and their evidence"). `proposal["batch"]` is a dict with `index`, `size`, `queue_total` and `deferred_keys`.
- A posting may also carry `content_sha256` and `checks`. The checks are `live`, `location`, `authorization` and `pay`. Each has a `status` and may have a `passage` (text) and an `evidence` dict: `path` and `sha256`, and optionally `field` and `span`. `live` also needs `checked_at`. A posting without its content hash, or without evidence for any of the four checks, is deferred with the reason `evidence missing`.
- `new_decision` also takes `acknowledged`: the postings, each written `board key`, whose silent sponsorship the approver accepts as "sponsorship unknown". It becomes the decision's ninth field.
- `decide` also accepts `None` as the decision. The outcome is then `DEFERRED`, with the reason "awaiting the approver's decision".
- `scope` still accepts any dict. When it has a `boards` list, a posting on a board outside that list is refused.
