# 05 — Gates

## Approval gate (code)

[gate/decide.py](../gate/decide.py) compares the shortlist's fingerprint with the one approved in
[APPROVAL.md](../APPROVAL.md): approve, refuse (fingerprint differs, expired, out of scope), defer
(still PENDING) or escalate (cannot decide). Tests: [tests/test_gate.py](../tests/test_gate.py).

## Sign-off gate (person)

[verify.py](../verify.py) exits 2 while Cleared by, the review verdicts, the Decision or the
signature in the [README sign-off](../README.md) is PENDING. Only Isaac fills them.

## Attention budget

Isaac reviews at most 20 shortlisted postings and spends at most 15 minutes per approval (same as
`## Attention budget` in [APPROVAL.md](../APPROVAL.md)). A longer shortlist is narrowed first.
