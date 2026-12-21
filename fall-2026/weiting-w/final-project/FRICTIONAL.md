# FRICTIONAL

Honest log of what I tried and what happened. Dates are Eastern time.

## 2026-12-13 — a classmate's file truncated in my clone

Date (mark retrospective entries): 2026-12-13 (retrospective, written 2026-12-19)
What I tried and expected: A normal `git pull` of the course repository; I expected only new commits.
What happened / what I found difficult or checked: One large JSON file in another student's folder was cut off at 1.7 MB of 5.7 MB. I only found it on 12-18, when `git status` showed it modified.
What I did next: Restored it with `git checkout -- <file>`, and from then on only ran `git add` inside my own `final-project` folder.
What Claude or another person contributed: Claude explained how to restore the file; I decided the rule about `git add`.
What I understand now / still do not understand: Never run `git add .` from the repository root of a shared repo. I still do not know what cut the file off.
Evidence, commit, and next step: the repository's history shows no commit of that file from me.

## 2026-12-18 — two clones

Date (mark retrospective entries): 2026-12-18 (retrospective, written 2026-12-19)
What I tried and expected: Start the final project in my local clone of the course repository.
What happened / what I found difficult or checked: I had two clones (`~/Documents/GitHub/...` and `~/Downloads/course-repo`). Claude first put files in the wrong one; I caught it.
What I did next: Chose `~/Downloads/course-repo` as the only working copy; the Documents copy was never committed.
What Claude or another person contributed: Claude wrote the files; I noticed they were in the wrong clone.
What I understand now / still do not understand: Before an agent writes anything, I should confirm the exact folder it is writing to.
Evidence, commit, and next step: first commit in the right clone: `884d7f91`.

## 2026-12-19 — push rejected

Date (mark retrospective entries): 2026-12-19
What I tried and expected: `git push` of my first commits; I expected it to go through.
What happened / what I found difficult or checked: Rejected, because classmates had pushed to the shared repository in the meantime.
What I did next: `git pull --rebase`, then pushed again. Every later push used `git pull --rebase && git push`.
What Claude or another person contributed: Claude explained the error and gave the command; I ran it.
What I understand now / still do not understand: In a shared repository a rejected push is normal, not a mistake in my work.
Evidence, commit, and next step: commit `884d7f91` is in the shared history.

## 2026-12-19 — the order of writing vs committing

Date (mark retrospective entries): 2026-12-19
What I tried and expected: Commit the cases first, then the contract and premortem, then the code, so the order shows the tests came first.
What happened / what I found difficult or checked: The commits are in that order, but Claude drafted the code in its own workspace while I was still reviewing the contract.
What I did next: Kept the commit order, and wrote this entry instead of letting the order imply more than it shows.
What Claude or another person contributed: Claude drafted the contract, cases and code; I reviewed and committed each batch.
What I understand now / still do not understand: Git shows when files entered the repository, not when they were written.
Evidence, commit, and next step: `884d7f91` cases, `c67ef993` contract and premortem, `e0a2862d` code.

## 2026-12-19 — first live Claude call failed on my Mac

Date (mark retrospective entries): 2026-12-19
What I tried and expected: The first run with `--driver claude` on my Mac, with my own API key; I expected Claude to choose the steps.
What happened / what I found difficult or checked: `CERTIFICATE_VERIFY_FAILED` from Python 3.14 (python.org installer), which does not use the macOS certificate store until `Install Certificates.command` is run. The agent crashed with a traceback instead of stopping.
What I did next: Ran `Install Certificates.command`. Asked for a fix so that a network or key failure ends the run with exit `model_unavailable` and a partial report.
What Claude or another person contributed: Claude diagnosed the certificate problem and wrote the fix and its test; I ran it on my machine.
What I understand now / still do not understand: An agent that talks to a network must stop cleanly when the network fails, not crash.
Evidence, commit, and next step: `tests/test_driver.py` (`test_a_network_failure_stops_cleanly_with_a_report`), commit `c9c68040`.

## 2026-12-19 — first live run with Claude driving: stopped by its own guard

Date (mark retrospective entries): 2026-12-19
What I tried and expected: The live run again after the certificate fix; I expected a full run.
What happened / what I found difficult or checked: It read one script, then ended with exit `refused`: three answers in a row came back cut off mid-sentence, so no move could be read, and the loop refused them as designed.
What I did next: Saved the trace. Asked for changes: read the move number even from a cut-off answer, ask for a reason of at most 20 words, raise `max_tokens`, record the API's `stop_reason`, and always write a partial report.
What Claude or another person contributed: Claude found the cause in the trace and made the changes; I ran the second live run.
What I understand now / still do not understand: The guard worked but the run was useless; a safety limit also needs the normal path to fit inside it.
Evidence, commit, and next step: `evidence/live-run-1-truncated-answers.trace.jsonl`, commit `c9c68040`.

## 2026-12-19 — G1: I refused the first request

Date (mark retrospective entries): 2026-12-19
What I tried and expected: Approve the first G1 request in live run 2, after reading it with `show g1`.
What happened / what I found difficult or checked: I asked myself whether anything in it should not leave my machine. Every line of code carried its trailing comment, for example `// planted: typo, should be Enemy`: the answer would have been sent to the model. No test caught this.
What I did next: Refused it. Comments are now removed before sending, a test was added, and I approved the new request with its new fingerprint.
What Claude or another person contributed: I found the problem at the gate; Claude wrote the fix and the test.
What I understand now / still do not understand: In a real project comments can hold things that should never be sent. A gate is only as good as the reading done at it.
Evidence, commit, and next step: `evidence/g1-refused.json`, `evidence/live-run-2/gate-g1.json`, commit `c9c68040`.

## 2026-12-19 — real projects: my harness lied before the tool did

Date (mark retrospective entries): 2026-12-19
What I tried and expected: Run the checker on Chop Chop with one planted typo at a time; I expected most to be caught.
What happened / what I found difficult or checked: 20 of 35 planted typos "missed". The tool was fine; the harness planted each typo at the first `"Name"` in the file, which in the generated `GameInput.cs` sits inside an embedded JSON string the scanner rightly does not read.
What I did next: Changed the harness to plant the typo on the line the scanner found: 35/35.
What Claude or another person contributed: Claude wrote the harness, found the bug and fixed it; I had asked that only complete game projects be used.
What I understand now / still do not understand: Check the measuring code before blaming the thing measured.
Evidence, commit, and next step: `eval/real_project.py`, `eval/results/real-project.json`, commit `4f42656b`.

## 2026-12-19 — real projects: what they found in the tool

Date (mark retrospective entries): 2026-12-19
What I tried and expected: The checker on two real projects; I expected few or no findings on shipped code.
What happened / what I found difficult or checked: Both runs stopped at exit `budget` after 100 of 204 and 311 scripts. Boss Room gave 16 false errors, because its `TagManager.asset` is a Git LFS pointer. `LayerMask.GetMask(new[] { "A", "B" })` was not read.
What I did next: Amendment A2 (`CONTRACT.md` §12): budget raised in the config, not by a flag; LFS pointers make those names `unverifiable`; inline arrays read.
What Claude or another person contributed: Claude proposed the projects, ran them and proposed the fixes; I rejected one that was not a complete game and approved the amendment.
What I understand now / still do not understand: None of these showed up on my fixtures, which were written to match what the scanner reads.
Evidence, commit, and next step: commit `4f42656b`.

## 2026-12-20 — the audit found a wrong held-out case

Date (mark retrospective entries): 2026-12-20
What I tried and expected: An independent review of the code; I predicted five findings before it ran.
What happened / what I found difficult or checked: The reviewer said Unity's Input System compares action names without case. I checked the `InputActionAsset` documentation: "name comparisons are case-insensitive". Held-out case `input-01` expected `actions["jump"]` to be an error, so the case was wrong.
What I did next: Corrected the case in its own commit, as the contract requires, then fixed the code. Held-out (rule) was run again, so it is no longer an untouched first run; the first result stays in history (`b64f797c`). The Claude held-out run was scored against the old case and not repeated.
What Claude or another person contributed: A separate Claude session reviewed the code; this Claude checked the documentation and made the change; I decided the case was wrong.
What I understand now / still do not understand: The case and the code were written with the same belief, so they agreed, and 15/15 hid it. A passing test is only as right as its expected answer.
Evidence, commit, and next step: `evidence/review.md`, commit `f5fb45b3`.

## 2026-12-20 — what the audit found, and what I changed

Date (mark retrospective entries): 2026-12-20
What I tried and expected: Compare the review with my predictions and decide what to fix.
What happened / what I found difficult or checked: 21 findings, none false. The worst: a G2 approval of one clean run could mark a different, partial run as reviewed, because the fingerprint covered only the (empty) list of findings. I had not predicted that one.
What I did next: Chose to fix 9 (Amendment A3, `CONTRACT.md` §13), each with a test, and document the other 12.
What Claude or another person contributed: Claude checked each finding in the code, drafted the judgments and made the fixes; I chose how many to fix and confirmed the judgments.
What I understand now / still do not understand: My predictions found the expected weaknesses, but not the most serious one.
Evidence, commit, and next step: `packet/09-audit-note.md`, commit `9b8f5ea3`.

## 2026-12-20 — the Frictional audit

Date (mark retrospective entries): 2026-12-20
What I tried and expected: Ran the course's Frictional audit on my folder before submitting, as required; I expected it to find gaps in what someone else could verify.
What happened / what I found difficult or checked: Report 1 had no P0 or P1 steps, only P2: my log entries were written as paragraphs, so most of the template rows (what I tried, who contributed what, what I learned, evidence) could not be found, and the README had no Install section.
What I did next: Rewrote every log entry in the course template, adding for each one who did what, what I understand now, and the commit; added Install, Purpose and "License and AI use" sections to the README. Report 2 had no next steps.
What Claude or another person contributed: Claude read how the tool recognises the template and restructured the log and README; I read the reports and checked that each entry says what actually happened.
What I understand now / still do not understand: A clean audit only means the record is easy to check, not that the work is right; the judgments in the log still have to be mine.
Evidence, commit, and next step: `evidence/frictional/report-1.md`, `evidence/frictional/report-2.md`, commit `d63e49b4`.

## 2026-12-20 — the stranger run, on Windows

Date (mark retrospective entries): 2026-12-20
What I tried and expected: A friend who is not a programmer followed the README on their own Windows computer. I had only tested on macOS and Linux and expected some trouble, but not this much.
What happened / what I found difficult or checked: The demo, G2, controlled failure and link check worked. But 2 tests failed, every evaluation set matched 0 expected findings, and the real-project run crashed with a PermissionError.
What I did next: Sent the results to Claude. The cause was one line of thinking repeated in several places: file paths were written with the system's separator, so on Windows `Assets\Scripts\X.cs` never matched `Assets/Scripts/X.cs`. Paths are now always written with `/`; the harness now deletes git's read-only files.
What Claude or another person contributed: My friend ran everything and reported exact numbers; Claude found the cause and made the fix; I found the person and wrote down what happened.
What I understand now / still do not understand: "Works on my machine" includes the operating system. A stranger also tests the instructions around the code: their `git pull` failing silently cost more time than the bug.
Evidence, commit, and next step: `STRANGER-RUN.md`, fix in `1f401fef`. Run 2 on the same Windows computer: 78/78 tests and every evaluation as on my Mac. Getting the fix there was its own lesson: `git pull` had failed silently twice, so they had been testing old code; a fresh copy of only my folder solved it, and that is now the README's Install step.

## 2026-12-20 — the demo video, and the last Frictional audit

Date (mark retrospective entries): 2026-12-20
What I tried and expected: Recorded the demo from a script, one segment at a time, and expected the edited video to fit in 5 minutes on the first cut.
What happened / what I found difficult or checked: The first cut was 5:15. Reading the narration out loud showed that sentences with colons sounded wrong, and I needed to know exactly what to point at on screen for each sentence. Two checks while recording: the evaluation numbers on screen had to match the saved results, and segment 7 had said "everything failed" on Windows, which was not true (install, demo and G2 had passed).
What I did next: Rewrote the narration as spoken sentences with an on-screen cue before each one, changed the Windows line to "most of the tests failed", cut waits and pauses to 4:58, uploaded it unlisted and recorded the file name, link and SHA-256 in the README. Then ran the Frictional audit a third time (`evidence/frictional/report-3.md`): no next steps.
What Claude or another person contributed: Claude drafted the script and the cues and checked each command's output against the code and the saved results; I recorded, narrated and edited the video and chose what to cut.
What I understand now / still do not understand: Showing the work forces me to say exactly what each number means; the saved Claude result in segment 6 is one earlier run, not a live one.
Evidence, commit, and next step: README "Demo recording" (commit `64918857`), `evidence/frictional/report-3.md`. Next: the Canvas zip.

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
