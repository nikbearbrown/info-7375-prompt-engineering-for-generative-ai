# Gates

There are two gates. The **posting gate** decides what may be proposed. The **human approval gate** decides whether a proposal may act. The second is the subject of decision D6 ([`AUTHOR_GATE_CONTRACT.md`](../AUTHOR_GATE_CONTRACT.md)).

## 1. Posting gate ([`agent/gate.py`](../agent/gate.py), APPROVAL.md 2.2)

The checks run in a fixed order, and the first failure decides the outcome:

1. keyword-only role → skip
2. location contradicted → skip
3. evidence conflict → escalate
4. senior → skip
5. internship → skip
6. co-op → skip
7. sponsorship conflict → skip
8. clearance required → skip
9. location insufficient → escalate
10. stale evidence (over 72 h) → defer
11. liveness: gone → skip; error → escalate

Hedged wording ("a plus", "case by case", "must be authorized to work"), negated requirements and missing Greenhouse text never cause a skip. They leave `sponsorship_unverified` or `clearance_unverified` on the posting (APPROVAL.md C23–C25). At most 10 postings are proposed. On the frozen held-out set the gate matched all 10 labels ([`eval/held_out/results_report.md`](../eval/held_out/results_report.md)).

## 2. Human approval gate

### What the approver sees

`python3 -m agent.approve <proposal>` ([`agent/approve.py`](../agent/approve.py)) refuses unless stdin and stdout are a real terminal. It then prints:
- the proposal path and the **full fingerprint**;
- `created_at`, `expires_at` and the evidence start time;
- every source file with its sha256;
- for each posting, in queue order: board, id, title, URL and **every flag**;
- "Being shortlisted is not a claim of eligibility, work authorization or sponsorship";
- a note that the record will be signed with `~/.ssh/final_project_approval`;
- a warning, if the proposal has expired, the evidence is stale or the spec changed. In that case only refuse, defer or escalate can be recorded.

The approver must then type:
1. their name, exactly as the proposal's approver;
2. the **first 12 characters of the fingerprint**;
3. the decision: approve, refuse, defer or escalate;
4. **every flag on every posting**, by name;
5. a question, for escalate.

Empty input records nothing: silence is never approval.

### Fingerprint binding

The fingerprint is `sha256(b"js5-proposal-v1\n" + canonical JSON)` of the proposal's content ([`agent/canonical.py`](../agent/canonical.py)). It covers:
- every posting's board, id, title, URL, action, evidence and flags;
- the approver list;
- the timestamps;
- the source file hashes;
- the spec hash.

The record names that fingerprint. Rule 1 refuses if the record's fingerprint, the stored fingerprint and a fresh recomputation differ, so **any change to the postings after approval is refused**. [`tests/test_rule16.py`](../tests/test_rule16.py) `test_changed_shortlist_cannot_reuse_signed_approval` shows that a changed title is caught by Rule 1, and re-pointing the record at the new fingerprint is caught by Rule 16.

### Expiry

A proposal expires 24 h after it is built, or when its liveness evidence is 72 h old, whichever comes first. Rule 3 requires `created_at ≤ approved_at < expires_at`, and the run must also happen before `expires_at`. Rule 13 requires the evidence to be fresh when the run starts.

### SSH signature requirement (Rule 16, D6)

After writing the record, `agent.approve`:
1. reads the key fingerprint from `~/.ssh/final_project_approval.pub` and refuses to sign unless it is `SHA256:QH5s4y7QelYwhtzaN8TeXi6yLhWr55EK6j1DlE/PpGA`;
2. runs `ssh-keygen -Y sign -f ~/.ssh/final_project_approval -n final-project-approval` over `b"final-project-approval-record-v1\n"` + the record as sorted, compact JSON, without `ssh_signature`. `SSH_AUTH_SOCK` is removed, so only the key file and its passphrase can sign;
3. adds `ssh_signature` and rewrites the file.

Rule 16 ([`agent/approval.py`](../agent/approval.py) `verify_signature`) runs:

```
/usr/bin/ssh-keygen -Y verify -f allowed-signers.txt -I author -n final-project-approval -s <sig>
```

The same bytes go in on stdin. It passes only on exit code 0. A missing signature, a non-armored string, an empty key file, a missing binary, a timeout, a wrong key, a wrong namespace, or any edit after signing all fail with `AUTHENTICITY_REFUSAL`. Rules 0–15 are unchanged and still apply. Test mode is unchanged. [`output/controlled_failure_demo.txt`](../output/controlled_failure_demo.txt) shows a production record with every other rule passing, refused by Rule 16 alone.

### Refusal path

The author types `refuse`. The record is written and signed, and the supervised run records `effective: refuse` with nothing written. Any rule failure is recorded as `refused_by_gate`, listing the failed rules in `output/audit.jsonl`. As AUTHOR_GATE_CONTRACT.md says: on refusal nothing is written, and the audit log records the refusal with its reason.

### Deferral path

The author types `defer`, or there is no record, or there is no proposal, or `PAUSE` exists. The supervised run records `defer` and takes no action. The author reviews again later with fresh evidence. Stale evidence is the standing deferral case ([`REGISTER.md`](../REGISTER.md) Section 5): on 2026-12-17 six postings were deferred `stale_evidence`, and the question for the author is whether to run `--live`.

### Escalation path

The author types `escalate` and a question. No action is taken until a new proposal answers the question. The gate itself escalates `evidence_conflict`, `location_unknown` and `liveness_error`, because each needs a person to read the posting.
