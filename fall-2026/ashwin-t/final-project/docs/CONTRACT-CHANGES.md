# Contract changes

Every change to `contracts/CONTRACT.md` after v1, with the reason. The contract was written before
implementation on 2026-12-14; these are the places implementation found it wrong or under-specified.

---

## C-001 — the fingerprint could not see a new deploy

**Raised by:** the gate/checker workstream, 2026-12-14, while implementing §2.3.
**Status:** accepted. Contract §2.3 and §2.4 amended.

**The problem.** §2.4 lists "a new deploy landed" among the changes that must invalidate an approval.
But §2.3 defines the fingerprint over *cited* evidence ids and their hashes only. A deploy that was
never cited has no evidence id, so it cannot move the fingerprint. An edit to a cited deploy entry was
caught; a brand-new deploy appended afterwards was not. The two paragraphs contradicted each other and
the implementation could only satisfy one.

**Why it matters.** This is the exact risk the gate exists to stop. A person approves "restart
worker-1" having seen the system as it stood at 18:31. A deploy lands at 18:34. The approval is now a
yes to a world that no longer exists, and nothing would have refused it.

**The rejected fix.** Fold a whole-file digest of every backing source into `evidence_version`. This
invalidates on *any* appended log line. A live service writes log lines continuously, so every
approval would expire the moment it was granted and the gate would be useless. A gate that always
refuses teaches a person to bypass it.

**The accepted fix.** Deploys are rare, discrete and causally decisive in a way that log noise is not,
so they get their own version, separate from cited evidence:

```
world_version = sha256 over the ordered list of every deploy_id in deploys/deploys.json
fingerprint   = sha256 over diagnosis + action + evidence_version + world_version
```

New deploy → `world_version` changes → fingerprint changes → release refused. New log lines that
nothing cites → nothing changes → the approval stands. A cited line changing is still caught by
`evidence_version`, as before.

**Cost, stated plainly.** This still does not catch every change in the world — only cited evidence and
the deploy list. A configuration change made outside the deploy log would pass unnoticed. That
limitation belongs in the Gap Account in `packet/audit-note.md`, not papered over here.

**Tests required:** a new deploy appended after approval refuses release; an unrelated log line
appended after approval does *not* refuse. Both must pass.

---

## C-002 — run-folder file names the gate reads

**Raised by:** the gate/checker workstream, 2026-12-14.
**Status:** accepted, documented. No behaviour change.

§2.5 and §2.6 fixed what the agent *reads* from the service but never named the files the agent
*writes* for the gate. Pinned now, so the loop and the gate agree:

| File | Written by | Read by | Contents |
|---|---|---|---|
| `draft.json` | the loop | the gate | `proposal_id`, `diagnosis`, `action`, `claims` |
| `claims.json` | the loop | gate, checker | the Claim records, §2.2 |
| `evidence.json` | the loop | gate, checker | the EvidenceRecord list, §2.1 |
| `proposal.json` | `gate show` | `gate approve` | the fingerprinted Proposal, §2.3 |
| `release.json` | `gate release` | — | the release record |

All live in `evidence/runs/<run_id>/`. All overridable via `root=` for tests.

---

## C-003 — four smaller readings, accepted as implemented

Recorded so the reasoning is not lost; no contract text changed.

1. **Two windows, not one.** `approve` refuses more than 30 minutes after the proposal was built; the
   approval itself is then good for 30 minutes from when it was granted. Both boundaries tested.
2. **`evidence_version` hashes live bytes, not stored ones.** Hashing the frozen values in
   `evidence.json` would make "a cited line changed" undetectable — the one thing it exists to detect.
   A locator that no longer resolves contributes a `MISSING` sentinel.
3. **Hash encoding is domain-labelled and length-framed.** Plain concatenation would let a crafted
   diagnosis impersonate another proposal's action. Pinned by an independent re-implementation in the
   tests.
4. **`gate show` refuses (exit 4) when citations already fail.** Not in the contract. Asking a person
   to approve a proposal whose citations are already broken defeats the gate.
5. **Release authorises; it does not act.** v1 is read-only, so the release record carries
   `"applied": false`. Executing the fix would make the gate the one component able to write to the
   service, which §0.4 forbids.
