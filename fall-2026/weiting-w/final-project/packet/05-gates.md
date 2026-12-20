# 05 — Gates

Two human gates. Both work the same way ([`stringwatch/gate.py`](../stringwatch/gate.py)):

1. `python3 -m stringwatch show g1|g2 --out out` prints exactly what is being decided on
   and its SHA-256 fingerprint.
2. The person runs `decide` with `--decision approve|refuse|defer`, their name, a reason,
   and **the first 12 characters of the fingerprint they were shown**. If those characters
   do not match the request on disk, the decision is refused.
3. Before acting, the code recomputes the fingerprint of what it is about to do. If it is
   not the approved one, it does nothing and exits `gate_stale`.

| gate | what the approver sees | what approval allows | refuse | defer |
|---|---|---|---|---|
| **G1** | each item that would be sent: kind, name, the line of code, the project's names for that kind; plus host and model | one model call with exactly those items | nothing is sent; those findings keep `fix: null` | nothing is sent; needs `--recheck-after` |
| **G2** | every finding: file, line, kind, name, verdict, fix | `report.md` is marked "Reviewed by …" | report stays "Not reviewed" | same, with a date |

**Bound to what they saw.** The typed prefix ties the decision to the screen; the
recomputed fingerprint ties the action to the decision. Tests:
`test_g1_approval_does_not_cover_different_snippets` and
`test_approval_goes_stale_when_findings_change` in
[`tests/test_gate.py`](../tests/test_gate.py).

**What the gate does not prove.** That the person read carefully. A typed prefix shows
they had the fingerprint in front of them, not that they checked every line.

## Links out of this document

- `../tests/test_gate.py` -- contains `def test_g1_approval_does_not_cover_different_snippets`
- `../stringwatch/gate.py` -- contains `That typed prefix is what binds`
