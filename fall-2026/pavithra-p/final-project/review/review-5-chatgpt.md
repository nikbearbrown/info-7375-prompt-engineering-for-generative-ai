<!-- Review 5: ChatGPT, 2026-12-19 night, a second look after A34. I gave it a new zip of this folder (DryRun-for-ChatGPT-review-2.zip: after A34, no .git, no state/, no work/) in the same conversation as review 4. I pasted its reply into Claude Code, which saved it below as pasted, unedited (the tables lost their borders in the copy). -->

DryRun — Second Strict TA Review
I independently checked DryRun-for-ChatGPT-review-2.zip. A34 makes substantial improvements. Most of the defects from my previous review are now fixed and verified.
1. Updated grade
Rubric	Maximum	Previous	Current
Working agentic system	40	32	36
Evaluation	30	21	26
Control	30	22	27
Controlled failure and audit	20	18	19
Packet integrity and decision	15	11	12
Demo and stranger run	15	0	0
Frictional	25	20	20
GitHub posting	25	0	0
Relative Quartile (estimated)	50	34	37
Total	250	158	177
Estimated grade improvement177/250
+19 points

Previous version — 63.2%Current version — 70.8%
Relative Quartile remains provisional. The criterion-based score is 140/200.
2. Actual test results
I reran both requested commands.
Ran 179 tests in 1.868s

OK (skipped=9)


0 problem(s); links, test references, 15 number claims and the test count checked; commits not checked (no git repository)


- 170 passed
- 9 skipped — Docker unavailable
- 0 failures
- Previous Python warnings resolved
3. Previous defects — independently retested
Previous finding	Current result
C1 — Modified sandbox content could be approved	Fixed
C2 — Verifier exception left changes applied	Fixed
H1 — Wall-time budget exceeded	Partially fixed
H2 — Model-call cap exceeded	Fixed
H3 — Incorrect content classified as correct	Fixed
H4 — Held-out independence	Historically unresolved
H5 — Hook passed through when marker removed	Fixed
H6 — Insufficient raw evaluation evidence	Substantially fixed
These are based on my own reruns, not just Claude's description of the fixes.
Evidence export verification
The new evidence files contain:
- 171 recorded attempts.
- One recorded approval decision.
- One recorded apply operation.
- Raw model replies, predictions, actual changes and prompt hashes.
I independently recomputed the prediction matches and evaluation classifications for all 158 saved evaluation rows.
158/158 matched
Zero classification discrepancies.

I also verified the reported Claude evaluation costs and the 43 and 60 Ollama calls against the exported records.

This is a major improvement over the previous ZIP.
4. Two remaining technical problems
Medium
 The wall-time budget still permits additional sandbox calls
In dryrun/loop.py:31–42,176–185, the effective timeout has a one-second minimum, and the deadline is not checked before each subsequent sandbox call.

My independent probe produced:
remaining-budget probe: BUDGET
sandbox calls: 2
timeouts passed: [1, 1]


The final result correctly stops at BUDGET, but the second sandbox operation still executes after the deadline.

Fix: Check the remaining budget before every sandbox call and do not start another operation after expiration.
Medium
 Running the exporter in a fresh clone destroys the saved evidence
In scripts/export_attempts.py:95–105, the exporter opens SQLite and overwrites the exported evidence files, even when the historical SQLite database does not exist.

I tested this on a disposable copy.
Before export: 395761 bytes
After export: 0 bytes
Exit code: 1


The original evidence was overwritten before the error was reported.

Fix: Add a read-only verification mode, and refuse to export if the source database is missing. Verify temporary exports before replacing the saved evidence.
5. Why I am still deducting marks
Remaining issue	Explanation
Budget	Improved, but not completely enforced.
Evaluation	Historical held-out leakage cannot be retroactively fixed.
Control	Bash-only coverage and remaining limitations around the approval mechanism.
Packet	Student's signature and driver's-seat line remain incomplete.
Frictional	No substantial new personal reflection about A34.
Submission	Demo, stranger run and GitHub posting are still missing.
The exported approval fingerprint is now present, but because the recorded screen is redacted, I cannot independently recompute the original fingerprint from those redacted bytes.
6. What you should do next
In priority order:
- [ ] Fix the two remaining technical problems.
- [ ] Write your own Frictional entry about the A34 review and what you personally learned.
- [ ] Complete the sign-off and driver's-seat entry in your own words.
- [ ] Complete the stranger run.
- [ ] Record the demo with the final implementation, including a prediction written before the run.
- [ ] Check the recording checksum.
- [ ] Commit, post to GitHub and prepare the matching Canvas ZIP.
Final verdict
Your project is significantly stronger than the previous submission. The major approval-integrity and rollback defects have been addressed, and the evaluation evidence is now much more defensible.

Stop expanding the project's scope. Fix the remaining two defects and concentrate on the unfinished submission requirements.

Completing those requirements could bring my current estimate to approximately 219–225/250, with further upside depending on the actual TA's Relative Quartile assessment.

I did not modify your submitted files. Docker execution, historical Git provenance, student authorship and the missing deliverables remain independently unverified.
