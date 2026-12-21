# Premortem — the failure I expect

**Document 6 of 10.** Ashwin Thankachan · INFO 7375 · final project.

> Claude Code drafted this document after implementation. Only the prediction
> predates the code. Section 1 gives the chronology and links to the original
> record. **Sections 2 and 5 were rewritten by Ashwin on 2026-12-20**, replacing
> Claude Code's earlier reconstruction; they restate the reasoning behind his
> December 19 clarification in §6. No AI assistance was used for either.

---

## 1. The failure, stated before building

**A person approves one thing and the system runs a different thing.**

Concretely: I approve "revert deploy dp-0007" after reading three cited log lines and a trace. Between
my yes and the fix being carried out, the thing I approved stops being true — a cited line changes, a
new deploy lands, or the proposal is swapped. The system executes anyway, because it recorded that I
said yes, not what I said yes *to*.

This is restated in `contracts/CONTRACT.md` §6, whose header dates it 2026-12-14:

> Predicted in `packet/premortem.md` before it is built: **a person approves fix A, the evidence under
> it changes, and the system must refuse to release.**

### What the record actually shows

*Rewritten 2026-12-19, after an independent review pointed out that this section claimed more than
the previous paragraph could support — and then, on checking, less than the repository can.*

The previous paragraph said the ordering should be treated as *asserted, not proven*. That was the
right verdict about `contracts/CONTRACT.md` and the wrong verdict about **the prediction**, which is
the thing this document is actually about. The two have to be separated, because git answers them
differently.

**What git does prove.** This prediction is in the repository twice, in commits that contain no
TraceCase code at all, in the same git history a grader can run `git log` against:

| commit | date | file | what it says |
|---|---|---|---|
| `814c7d20` | **2026-10-13** | `fall-2026/ashwin-t/final-project-film/PROJECT-BRIEF.md` §6 | *"What could sink it? Approving one thing and running another. I'll trigger this on purpose: approve fix A, swap in fix B, and show that execution is refused until a person reviews it again."* |
| `c997c6ec` | **2026-11-23** | `fall-2026/ashwin-t/final-project-film/SCRIPT.md` B23 | *"And one test that's simply pass or fail. Approve fix A, swap in fix B, and the system must refuse."* |

The same November commit carries B24, said on camera: *"Where it stands tonight: a brief, this plan,
and this film. **No TraceCase code exists yet.** Everything you just heard is what I'm going to
build."* — with a standing note in the script that the line must change if any code were written
before submission.

`59f58b24` (**2026-12-14**) is the first commit in this repository to touch
`fall-2026/ashwin-t/final-project/` at all. So the gap is **62 days** from the written prediction to
the first line of TraceCase code, and **21 days** from the filmed restatement. That is not an
assertion; it is three commits and their dates, and it can be checked with:

```bash
git log --diff-filter=A --format='%h %ad' --date=short -- fall-2026/ashwin-t/final-project/ | tail -1
git log -1 --format='%h %ad' --date=short 814c7d20
```

**What git does not prove.** Three narrower things, and none of them is repaired by the above:

1. **The internal ordering inside `59f58b24`.** The contract file, the first implementation and the
   tests landed in one commit. Git cannot show that `contracts/CONTRACT.md` was written before the
   modules in the same commit were. Its own header says v1, 2026-12-14, before implementation; each
   build workstream was instructed to read it first and reported doing so. That specific ordering is
   **asserted, not proven**, and nothing here changes that.
2. **The exact §6 wording.** What is dated to October and November is the prediction — approve A,
   swap in B, refuse. The contract's particular phrasing of it, and the named trigger
   `python3 -m tracecase change-demo <run_id>`, are December.
3. **That `packet/premortem.md` existed first.** CONTRACT §6 says *"Predicted in
   `packet/premortem.md` before it is built"*, and on 2026-12-14 that file did not exist yet — it
   was written on 2026-12-16 (`c1dc56d7`). The contract is pointing forward at a document it
   expected, not back at one it had. The prediction it attributes to that document is nonetheless
   the October one, verbatim in substance.

**Nothing has been backdated.** No file's date was altered and no commit was rewritten to produce
the table above; it was found by reading a history that was already there. If I were doing this
again the contract would still be its own commit, pushed before the first line of implementation —
the October brief is good evidence by luck of how the course is structured, not by design.

## 2. Why I expected this particular failure

**Retrospective.** I was concerned about the time between review and release.
I could approve a rollback and then have a new deployment change what that
rollback would affect. My name on an approval would tell me nothing about
whether the action still matched what I reviewed.

I wanted the gate to check the proposal and the evidence again at release.
Once a change invalidated my approval, restoring the old evidence should still
require a fresh review. That is what I checked in the recovery run (§6).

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

**Retrospective.** I underestimated how much a deployment outside the cited
evidence could change the decision. I also missed three ways the tests or
run records could give me a misleading result.

**Held.** The invalidation failure happened exactly as predicted and is caught — demonstrated live: an
unrelated deploy changed the fingerprint from `3cb9bb24…` to `3c17ac8d…` and the approval was refused,
while an uncited log line appended afterwards left it untouched.

**What I changed.** Hashing only the cited evidence would miss an uncited
deployment. C-001 tracks deployment changes separately.

**Three failures I missed**

1. Run folders were not self-contained, so every citation would have resolved to nothing and the gate
   would have refused *every* proposal. Found by a cross-module test, not by design.
2. `python3 -m unittest` discovered zero tests and printed `OK`. Every workstream was honestly reporting
   a green suite while the documented command checked nothing.
3. A gate test passed on 2026-12-14 and failed on 2026-12-16, because one entry point of four had no
   clock seam. It would have been red on the grading date.

The result that changed how I read test output was `OK` after zero tests ran.
I now check how many tests actually ran before I trust a green result. I would
also test cases where a check reports success without checking what matters.
The [Gap Account](audit-note.md) records what the review could establish.

---

## 6. Ashwin's confirmation, 2026-12-19

Recorded in his own words, unedited, and reproduced from [MY-WORDS.md](../MY-WORDS.md).

> R2 — Confirmed, with the following clarification.
>
> Section 2 reflects why I considered this failure important. My concern was that a person could
> review and approve a specific action, but the underlying evidence or proposed action could change
> before execution. Recording that someone approved something is insufficient unless the system can
> establish exactly what they approved and whether it remains valid at release.
>
> The controlled failure demonstrated why this matters. Even after I restored the original evidence,
> I expected the previous approval to remain invalid because a fresh human review was necessary.
>
> Section 5 reflects my judgment after implementation. I initially underestimated the importance of
> tracking deployment changes independently of cited evidence. I also did not anticipate the
> non-self-contained run folders, zero-test discovery failure or date-dependent tests.
>
> The biggest lesson for me was that a system can report success while failing to establish the
> condition it claims to verify. I would now prioritize testing false-success conditions alongside
> explicit failure conditions.

### What in this document is October, and what is December

He asked for the chronology to be kept exact and the two kinds of material kept apart. They are:

| | dated | evidence |
|---|---|---|
| **The prediction** — approve A, swap in B, the system must refuse | **2026-10-13**, restated on camera **2026-11-23** | `814c7d20`, `c997c6ec`; both commits contain no TraceCase code, and `59f58b24` (2026-12-14) is the first that does |
| **This document** | **2026-12-16** | `c1dc56d7` |
| **§2, the reasoning** | 2026-12-16, retrospective | written after implementation; confirmed above |
| **§5, the lessons** | 2026-12-16 onward, retrospective | each item is a consequence of running the code |
| **§1's "what git does not prove"** | 2026-12-19 | the three limits are stated, not worked around |

**The complete premortem document did not exist before implementation**, and nothing in this file
claims it did. What existed 62 days before the first line of TraceCase code is the prediction.

### The clarification his confirmation adds

At review, the fingerprint covers the evidence version, world version, diagnosis
and proposed action. Release checks the fingerprint again. C-008 also checks
the live target.

The recovery run tested whether an invalidated approval could be reused. On 2026-12-18 he
restored the planted evidence byte for byte, the fingerprint returned to its approved value, and he
expected the approval to stay dead anyway. It did: gate-log entry 23, `approval_spent`, naming entry
22's timestamp as what killed it. That is C-015, and it is the one prediction in this project that
was stated before the behaviour was built and then held when tested
([MY-WORDS.md](../MY-WORDS.md), [docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-015).

The suite-size check in `scripts/verify_suite.py` catches a drop below 200 tests.
It cannot establish that every expected test ran.
