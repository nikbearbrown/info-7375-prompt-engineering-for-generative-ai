# 0004 — Register-before-gate is judged by git ancestry, not by commit time

## Status
Accepted (JS5).

## Context
JS5 criterion C1 says the approval rules (`APPROVAL.md`) and the data register (`REGISTER.md`)
must exist before any approval-gate code is written. `check_order.py` proves this from git
history so a TA can rerun it from a clean clone. The first version compared commit timestamps.
Timestamps are set by whoever makes the commit and can be wrong or edited; and a gate commit
made on a side branch that never contained the documents is "later" by the clock while it was
written without them. Neither case shows the rules were in place when the gate was written.

## Decision
- The documents commit is the first commit (in history order, `--topo-order`) that adds each of
  `APPROVAL.md` and `REGISTER.md`.
- The first gate commit is the first commit in history order that touches `gate/`, `gate.py`
  or `gate_*.py` in the JS5 folder.
- `PASS` only when each documents commit is a strict ancestor of the first gate commit
  (`git merge-base --is-ancestor`, and not the same commit). Otherwise `FAIL`, whatever the
  timestamps say.
- With the documents committed and no gate code yet: `PENDING` (exit 2). With gate code but no
  documents: `FAIL`.
- The pure rule `decide()` receives the ancestry question as a function, so it is unit-tested
  on made-up histories without git; separate tests build real scratch repositories.

```mermaid
graph LR
  start --> docs[APPROVAL.md + REGISTER.md]
  docs --> gate1[first gate/ commit]
  start -.-> side[gate/ on side branch] -.-> merge
  gate1 --> merge
```
The solid path is `PASS`; a first gate commit on the dotted path is `FAIL`.

## Alternatives
- Compare commit or author timestamps (the old rule): simple, but fooled by clock skew and by
  side branches.
- Check every commit that adds gate code instead of only the first: stricter, but "first gate
  commit" is what C1 asks for and what the acceptance check reads.

## Consequences
- Rewriting history (rebase) can change the answer; that is intended, since the claim is about
  the history a reader can see.
- If two branches both add gate code, "first" follows git's topological order, which picks one
  of them; a later gate file on a branch without the documents is not caught by this rule.

## Extension: prediction before trigger (C4)
The same ancestry rule proves the controlled-failure prediction came before the run that
triggered it. Line 2 of `failure/evidence/01-trigger.txt` records the last commit of
`failure/PREDICTION.md` at trigger time; `check_order.py` prints
`prediction-before-trigger: PASS` only when that commit exists, is not the first commit under
`failure/evidence/`, and `git merge-base --is-ancestor` says it precedes it. A missing commit,
one on a side branch, or the evidence commit itself is `FAIL` (exit 1). With no evidence
committed the line is `PENDING` and leaves the exit code to the C1 order line. Recording the
commit in the evidence file ties the evidence to the exact prediction text it was judged against.

## Extension: prediction before review, and squashed merges (C5 audit)
`prediction-before-review` compares P, the first commit whose `docs/09-audit-note.md` has a
`## Prediction` section, with R, the first commit of `audit/reviewer-raw.txt`. Each Feature
reaches `main` as one squashed commit, so P and R can be the same commit even though the
prediction was written first; on this repository both are `6ef7f89`. Git cannot tell those
two orders apart, and rewriting history or redoing the review only to change the answer would hide what happened.
So the rule blocks only what git can show is wrong:
- P missing, or P neither a strict ancestor of R nor equal to R: `FAIL` (exit 1).
- P equal to R: `PASS (same commit <sha>; order not provable from git history, see
  docs/09-audit-note.md Gap Account)`. The line itself carries the caveat and the audit note
  explains it, so a reader does not take it as proof.
- P a strict ancestor of R: plain `PASS`.

The cost: a same-commit PASS takes the Prediction's own date at its word. The alternative, a
FAIL that no later commit can clear, would keep the whole verify run red without telling the
reader anything new.

## Extension: approval before the supervised run (F7)
The supervised run on the real shortlist must come after a person cleared it.
`approval-before-supervised-run` is `PASS` only when the commit that first fills `## Cleared by`
in `APPROVAL.md` is a strict ancestor of the first commit under `runs/supervised-*`. If it is
not, or no commit fills Cleared by, the line is `FAIL`. With no run committed it is `PENDING`.
The run itself reads `shortlist/shortlist.json` once into `snapshot.json`, gates that snapshot's
fingerprint against the Approved fingerprint, and from then on uses only the snapshot. A change
to the original file after the gate cannot reach the run. The 72-hour expiry is counted from the
clearance commit's time, which a reader can check in git.
