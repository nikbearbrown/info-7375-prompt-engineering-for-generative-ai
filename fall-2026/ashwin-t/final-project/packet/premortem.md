# Premortem — the failure I expect

**Document 6 of 10.** Ashwin Thankachan · INFO 7375 · final project.

> **DRAFT — needs Ashwin's confirmation before submission.** This file was drafted by Claude Code from
> the project record. The prediction it describes is the one written into
> [contracts/CONTRACT.md §6](../contracts/CONTRACT.md) before any code existed; the reasoning in §2 and
> the judgement in §5 are reconstructions and must be replaced with Ashwin's own words or confirmed as
> his. Nothing here may stand unchecked.

---

## 1. The failure, stated before building

**A person approves one thing and the system runs a different thing.**

Concretely: I approve "revert deploy dp-0007" after reading three cited log lines and a trace. Between
my yes and the fix being carried out, the thing I approved stops being true — a cited line changes, a
new deploy lands, or the proposal is swapped. The system executes anyway, because it recorded that I
said yes, not what I said yes *to*.

This is written in `contracts/CONTRACT.md` §6, fixed on 2026-12-14 before any module was implemented:

> Predicted in `packet/premortem.md` before it is built: **a person approves fix A, the evidence under
> it changes, and the system must refuse to release.**

**Traceability weakness, stated plainly.** The contract and the first implementation landed in the same
commit (`59f58b24`), so git does not independently prove the contract came first. The evidence that it
did is weaker than I would like: the contract file's own header dates it, and each build workstream was
instructed to read it before writing code and reported doing so. A reviewer should treat the ordering as
asserted, not proven. If I were doing this again the contract would be its own commit, pushed before the
first line of implementation.

## 2. Why I expected this particular failure

Because it is the failure that an approval gate *invites*. A gate that only records the fact of consent
is worse than no gate: it produces an audit trail that looks like control and is not. The person's name
sits next to an action they never saw. And it fails silently — nothing errors, nothing logs, the fix just
runs.

It is also the failure my own project is most exposed to. TraceCase reads evidence that is still being
written. A live service appends log lines continuously and deploys land without warning. The window
between "I read this" and "this ran" is exactly where the evidence moves.

## 3. How it would be caught

An independent check, not a promise in a comment: the fingerprint is recomputed from live state at
release and compared to the one that was approved. Any difference refuses.

The fingerprint covers the diagnosis, the action, a hash over the cited evidence as it resolves *now*,
and a hash over the deploy list. See [docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-001 for
why the deploy list is versioned separately, and which design was rejected.

## 4. What recovery looks like

Not "retry". A refusal means the world moved, so the investigation is stale: collect again, build a new
proposal, and ask a person again. The old approval is never repaired or extended — it is dead, and the
gate log records the refusal with both fingerprints and which version moved.

## 5. Predictions I got wrong, and ones I did not make

Recorded here because a premortem that only lists hits is worthless.

**Held.** The invalidation failure happened exactly as predicted and is caught — demonstrated live: an
unrelated deploy changed the fingerprint from `3cb9bb24…` to `3c17ac8d…` and the approval was refused,
while an uncited log line appended afterwards left it untouched.

**Wrong, and I had to change the design.** I predicted that hashing the cited evidence would be enough.
It was not: a deploy nobody cited could not move the fingerprint, so the contract contradicted itself.
Fixed in C-001.

**Did not predict — three failures that found us instead:**

1. Run folders were not self-contained, so every citation would have resolved to nothing and the gate
   would have refused *every* proposal. Found by a cross-module test, not by design.
2. `python3 -m unittest` discovered zero tests and printed `OK`. Every workstream was honestly reporting
   a green suite while the documented command checked nothing.
3. A gate test passed on 2026-12-14 and failed on 2026-12-16, because one entry point of four had no
   clock seam. It would have been red on the grading date.

All three share a shape I did not anticipate and should have: **the dangerous failure is not the one
that errors, it is the one that reports success.** A refused proposal is loud. A suite that runs nothing
and says OK is silent, and it is the same class of thing this project exists to detect — a claim that
looks supported and is not. I built a system to catch fabricated evidence and then produced three pieces
of accidentally fabricated evidence about the system itself.

That belongs in the Gap Account in [audit-note.md](audit-note.md), and it is the most useful thing I
learned here.
