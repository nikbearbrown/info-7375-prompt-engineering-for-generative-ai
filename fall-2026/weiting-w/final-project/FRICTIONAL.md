# FRICTIONAL

Honest log of what I tried and what happened. Dates are Eastern time.

## 2026-12-13 — a classmate's file truncated in my clone
A `git pull` that evening left one large JSON file in another student's folder cut off
at 1.7 MB of 5.7 MB. Found on 12-18 when `git status` showed it modified. Restored with
`git checkout -- <file>`. Learned: never run `git add .` from the repository root.

## 2026-12-18 — two clones
I had cloned the course repository twice (`~/Documents/GitHub/...` and
`~/Downloads/course-repo`). Claude first put the files in the wrong one; I caught it.
The Documents copy was never committed.

## 2026-12-19 — push rejected
`git push` was rejected because classmates had pushed in the meantime. Fixed with
`git pull --rebase` and pushing again.

## 2026-12-19 — the order of writing vs committing
The cases and my own held-out cases were committed first (884d7f91), then the contract and
premortem, then the code. But Claude drafted the code in its own workspace while I was
still reviewing the contract. Git shows the code *entered the repository* after the
contract; it does not show it was *written* after. I am saying so here rather than
letting the commit order imply more.

## 2026-12-19 — first live Claude call failed on my Mac
`CERTIFICATE_VERIFY_FAILED` from Python 3.14 (python.org installer), which does not use
the macOS certificate store until `Install Certificates.command` is run. The agent also
crashed with a traceback instead of stopping. Fixed that: a network or key failure now ends
the run with exit `model_unavailable` and a partial report (`test_a_network_failure_stops_cleanly_with_a_report`).

## 2026-12-19 — first live run with Claude driving: stopped by its own guard
After the certificate fix, the run read one script and then ended with exit `refused`:
three answers in a row came back cut off mid-sentence (`{"move": 0, "why": "Two scripts
are still unread and no report is written, so stop`), so no move could be read, and the
loop refused them as designed. Saved as `evidence/live-run-1-truncated-answers.trace.jsonl`.
The guard worked; the run was useless. Changes: the move number is now read even from a
cut-off answer, the reason is asked for in at most 20 words, `max_tokens` is higher, the
API's `stop_reason` is recorded with each answer, and a refused run still writes a partial
report (before, the command printed a report path that did not exist).

## 2026-12-19 — G1: I refused the first request
Before approving the first G1 request in live run 2, I asked myself whether anything in it
should not leave my machine. Every line of code carried its trailing comment, for example
`// planted: typo, should be Enemy`: the answer would have been sent to the model. No test
caught this; I caught it at the gate. I refused it (`evidence/g1-refused.json`), comments
are now removed before sending, a test was added, and I approved the new request. In a real
project, comments can hold things that should not be sent at all.

## 2026-12-19 — real projects: my harness lied before the tool did
First run of `eval/real_project.py` on Chop Chop: 20 of 35 planted typos "missed". The tool
was fine; the harness was not. It planted each typo at the first `"Name"` in the file, and
in the generated `GameInput.cs` the first match sits inside an embedded JSON string the
scanner (rightly) does not read. Fixed to change the name on the line the scanner found it:
35/35. Lesson: check the measuring code before blaming the thing measured.

## 2026-12-19 — real projects: what they found in the tool
- Both projects stopped at exit `budget` after 100 scripts; they have 204 and 311. Budget
  raised in Amendment A2 (`CONTRACT.md` §12), not by a flag.
- Boss Room: 16 false errors on tags and layers. Its `TagManager.asset` is a Git LFS
  pointer, so the index had no project tags. Now those names are `unverifiable` and the
  report says the index is incomplete.
- `LayerMask.GetMask(new[] { "A", "B" })` was not read. Fixed.
None of these showed up on my fixtures, which I wrote to match what the scanner reads.

## 2026-12-20 — the audit found a wrong held-out case
The reviewer pointed out that Unity's Input System compares action names without case. I
checked the Unity documentation for `InputActionAsset`: "name comparisons are
case-insensitive". Held-out case `input-01` expected `actions["jump"]` to be an error
with the fix `Jump`. The case was wrong, not the checker's new behaviour: the case and the
code were written with the same belief, so they agreed, and 15/15 hid it. Corrected in its
own commit (expected: no findings), as the contract requires. Held-out (rule) was then run again,
so it is no longer an untouched first run; the first result stays in git history
(`b64f797c`). The held-out run with Claude was scored against the old case and was not
repeated.

## 2026-12-20 — what the audit found, and what I changed
21 findings, none false. The worst: a G2 approval of one clean run could mark a different,
partial run as reviewed, because the fingerprint covered only the (empty) list of findings.
I fixed 9 (Amendment A3, `CONTRACT.md` §13) and documented the rest in
`packet/09-audit-note.md`.

## Unresolved
Still open:
- `Animator.StringToHash` used for state names, and shaders or input actions defined in
  `Packages/`, give false errors. Not fixed; documented.
- With `--driver claude` at most 30 scripts are read. Raising it means many paid calls.
- G1 is checked by the caller, not inside the Policy, and the gates stop accidents, not
  someone who can write to the output folder.
- Recall on real (not planted) mistakes is unmeasured: the two real projects had none.
- Claude's 15/15 on the hard cases is one run; a re-run may answer differently.
- Held-out (rule) was run again after the `input-01` correction, so it is no longer an
  untouched first run.

What I changed in the contract and the cases, after the code existed:
- Amendment A1 (`CONTRACT.md` §11): Claude may choose the next step.
- Amendment A2 (§12): budget raised for real projects; Git LFS pointers; `GetMask` arrays.
- Amendment A3 (§13): the nine audit fixes, input action names without case.
- Case `input-01` corrected in its own commit (`f5fb45b3`), because it was wrong.
- Added, not changed: 15 hard cases (`f2641c98`) and 7 audit cases.
