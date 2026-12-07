# Sign-off — Job-Search Agent 4

**Status: UNSIGNED.** This file names no commit, so `plan/runner.py` refuses
to run `R1` and `reports/run.md` does not exist. That refusal is captured in
`evidence/signoff-refused.txt`, and it is the gate working rather than a gap
in the folder.

**Who wrote what, before anyone signs anything.** Every line of code, every
test and every document in this folder was written in one session with Claude
(Opus 5), and every commit says so in a `Co-Authored-By` line. Claude was
also the first reviewer of `PLAN.md` (§9.0). So the template's option *"by a
test I wrote before reading Claude's code"* does not apply to anything here,
and saying otherwise would be the easiest and worst lie available in this
document. What is left for me to sign is what I checked **by hand, by running
it, and by judgement** — and the four blanks below are exactly that.

---

## Checked

Which properties, by which of my own tests. The tests are named; the
right-hand column is mine to fill in and is empty until I have run the
command and looked at the output.

| property | the test or artifact that covers it | how I checked it myself | done |
|---|---|---|---|
| `PLAN.md` was committed before the premortem, and the premortem before any code | `tests/test_commit_order.py` (9 tests) and `reports/commit-boundaries.txt` | `git log --oneline --reverse --name-status -- fall-2026/weiting-w/js4-plan-evidence-memory` and read the first three commits | ☐ |
| the plan is acyclic and executable, with a condition on every edge | `tests/test_plan_shape.py` (19 tests) | `python3 -m plan.runner --shape-only` and read the order | ☐ |
| the run halts at the human gate and `R1` cannot run without this file | `tests/test_human_gate.py`, `evidence/signoff-refused.txt` | `python3 -m plan.runner` (expect exit 2), then `--after-signoff` (expect `R-SIGNOFF`) | ☐ |
| 2 of 4 tool checks separate the planted server; `K3`/`K4` are blind | `reports/evidence-matrix.md`, `tests/test_evidence_checks.py` | read the two-column table and decide whether `K1`/`K2` separate it *for the stated reason* | ☐ |
| the claims matrix covers every claim I would act on, and each check reads something the claim did not | `reports/claims-matrix.md`, `tests/test_claims.py` (24 tests) | read the "why each check fails differently" section and look for one I disagree with | ☐ |
| the pay claim is now 22 of 452 and not 214 | `reports/a12-observed.txt` | read the 22 spans in `evidence/claims.jsonl` and judge whether they are pay | ☐ |
| the two-day diff is two real captures, 23 gone / 17 new / 140 both | `reports/liveness-diff.md`, `tests/test_run_results.py::test_the_liveness_numbers` | open the two capture files and count the ids myself for one of the 23 | ☐ |
| a stale write is rejected on both memory stores | `evidence/stale-write-seen.txt`, `evidence/stale-write.txt` | read the three figures in each: rejected, head unchanged, no line appended | ☐ |
| two copies of a scheme agree 20/20 while being right 0/20 | `evidence/workers-locked.txt`, `tests/test_workers.py` | read the three-row table and decide whether the middle row is really two opinions | ☐ |
| posting text in the notes is data | `tests/test_workers.py::test_a_note_built_from_an_injecting_posting_is_inert` | grep `notes/shared-notes.jsonl` for the quarantine delimiter; expect zero | ☐ |
| no network and no model | `tests/test_netguard.py`, `tests/test_injection.py::test_nothing_in_this_folder_sends_a_prompt` | read the two zero rows in the budget table, and `reports/run.md`'s note about why the zeros mean something | ☐ |

## How

- **By hand:** the eleven commands in the table above. Nothing in this folder
  can supply that column for me.
- **By recomputation:** `python3 -m pytest -q` — 223 tests, all of which
  Claude wrote.
- **By a test I wrote before reading Claude's code:** none. There are no such
  tests in this folder, and §9.0 says why.
- **With Claude's help:** everything else. Specifically: the plan, the
  runner, the memory stores, the claims layer, the checks, every report, and
  the first review of the plan. `FRICTIONAL.md` §15 records what I accepted,
  changed and rejected out of that.

## Not checked

At least three, and these are real.

1. **That `PLAN.md` §9.1's counterexample is the one review would have
   found.** It was raised by Claude, in the session that wrote the document
   it criticises. I have not had a classmate or a TA read the plan, and a
   review by the author finds the problems the author can already see —
   §9.0b lists eight it did not find.
2. **That the 140 `isRemote`/`workplaceType` disagreements are a defect in
   Ashby's data rather than in my reading of it.**
   `reports/a11-predicted-effect.txt` records both readings and I cannot
   settle it from the bytes. I have not looked at Ashby's API documentation.
3. **That the 22 surviving pay claims are correct.** I have read the sentence
   shape, not all 22 spans, and the rule that produced them was written an
   hour before it ran.
4. **That the four shortlisted postings are worth applying to.** The filter
   underneath is the one JS3 measured, and on held-out labels it is barely
   distinguishable from rejecting everything.
5. **That the permission table prevents anything.** It is a declaration
   checked at one door, and `W1`/`W2` start subprocesses that walk around it.
   I have not tried to defeat it.
6. **That the three commits whose messages say "No code in this commit" are
   the only bookkeeping errors.** `tools/check_commit_boundaries.py` finds
   those three; I have not read every commit's contents.

## Not claiming

- Not claiming the agent knows whether a posting is still open. 23 of 163 on
  the one board I have twice were gone in eleven days, and **none of the four
  shortlisted postings is on that board** — so for everything I would act on,
  `still_live` is `insufficient`.
- Not claiming it knows what a job pays. 430 of 452 pay claims are
  `insufficient`, and the 22 that are not come from one sentence shape on two
  boards.
- Not claiming it knows what an employer will do about work authorization.
  434 of 452 are `insufficient`; 277 postings with a body say nothing, and
  **not one of them says no**.
- Not claiming it knows whether a role is remote. `isRemote` and
  `workplaceType` disagree on 140 of the 210 postings that have both.
- Not claiming the filter is good. 21 of 21 held-out agreements against 20 of
  21 for rejecting everything unread.
- Not claiming two workers corroborate each other. They agree 20 of 20 while
  being wrong 20 of 20 when the scheme is planted.
- Not claiming the captures are what the four boards served. The chain of
  custody starts at JS2's disk.
- Not claiming any of this was checked by anyone other than me and the model
  that wrote it.

## Signed or withheld

```
Signed or withheld: ____________________   (name)        ____________  (date)
```

> Fill in `I sign commit <hash>` above the line, or write **withheld** and
> why. Withheld is an outcome the assignment allows and the runner treats the
> same way: without a commit named here, `R1` does not run.

---

## The driver's seat

What Claude should do, what I should do, and why one of these rows cannot
move.

| | Claude | me |
|---|---|---|
| **write the plan** | draft it, and say so | decide whether the steps are the steps I want, and whether a refusal path is one I would accept |
| **review the plan** | raise criticisms (§9.1, §9.2) | verify each one by hand, and know that a review by the author is the weakest of the three the assignment allows (§9.0) |
| **write code and tests** | all of it | run it, read what it printed, and notice when a number moves |
| **choose a threshold, a weight, a budget** | compute the predicted effect before the code moves | approve the change, or not. §4.1: I may change a budget and no step may |
| **decide what a claim says** | emit it with its basis and abstain by construction | decide whether `insufficient` is acceptable for a thing I need to know |
| **decide which check counts as independent** | propose one, and state what it reads | **mine, and it does not move. See below** |
| **plant an error** | plant it, label the file, and never present it as a result | check that the planted copy is labelled everywhere it appears |
| **report a number** | print observed against limit, and say which limits never bound | decide whether a number is evidence or decoration |
| **sign off** | nothing | everything. This file |
| **apply to a job** | nothing. No step declares a capability that could | all of it |

### Why "which check counts as independent" stays mine

Because a check is independent of a claim only in a way that depends on what
I am afraid of, and the model cannot be afraid of anything.

`CL3` reads `workplaceType` to check a claim built on `isRemote`. Both fields
come from the same HTTP response, written by the same employer, through the
same applicant-tracking system. Is that independent? It is independent of the
*generator* — one field cannot be the other field's reading of itself — and
it is not independent of the *source*. If Ashby's exporter writes both from
one internal flag, the check is worth nothing and the 140 disagreements are
noise in their pipeline rather than information for me.

I cannot settle that from the bytes, and neither can Claude. What Claude can
do is say exactly what the check reads, which it does, in the column
`reports/claims-matrix.md` calls *why it fails differently*. Deciding whether
that is far enough away from the claim to count is a judgement about what
could plausibly go wrong at the same time in both places — and that is a
judgement about the world, not about the data.

The same goes for `CL6`. It recomputes the score in a second process using
**the same scorer module**. That catches a corrupted wire format and a
summary that does not match its trace, which is what it is for, and it would
not catch a wrong scorer at all. A model asked whether that is independent
will answer whatever the framing invites. I have to decide it, and then write
it in the row above as checked or not checked.
