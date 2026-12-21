# Sign-off and driver's seat: DryRun

Drafted by Claude Code on 2026-12-19 from what ran and what is saved. The signature line and the line marked *mine* are my words.

```text
Sign-off - DryRun, final project

Checked:      1. The loop stops by itself: INVALID after 3 unusable replies, BUDGET when the wall time is used,
                 REPEAT for the same commands and prediction, and (since A32) a failed model call is recorded
                 and counted as an ask; the wall time is also checked after the model replies (A33) and after
                 the sandbox run, a model or sandbox call waits at most the time left, and an evaluation run's
                 printed cap on model calls holds call by call (A34); no sandbox run starts once the budget
                 is used up (A35). tests/test_loop.py,
                 tests/test_review3_fixes.py, tests/test_review3_remaining.py.
              2. The policy is enforced on the argv that will run, before anything runs: tests/test_policy.py;
                 in the failure split, X03 to X08 were declined or blocked as labelled (13 of 13 statuses as
                 labelled, run twice: evidence/eval/failure-planted-*).
              3. The sandbox: no network, read-only root, non-root user, process limit, argv with no shell,
                 image pinned by digest. tests/test_sandbox_docker.py (9), run with Docker on.
              4. The gate: only a READY attempt can be approved; an approval is single use, expires after 30
                 minutes, and is refused if the folder, the screen, (since A32) the policy version or (since
                 A34) the sandbox copy changed after the run. The policy version is a string I change by hand.
                 tests/test_gate.py, tests/test_gate_contract.py, tests/test_review3_fixes.py. Live: my approve
                 for BLOCKED attempt 71 was refused; my approve for attempt 72 was recorded (decision 1).
              5. Apply replays the approved change and never runs the command; the separate check found the
                 folder equal to the approved copy (APPLIED_VERIFIED, attempt 72), and a second apply was
                 refused (USED). A planted replay bug is rolled back, and so is an error part-way through
                 the replay or (A34) inside the check itself: tests/test_gate.py::Gate::test_failed_verification_rolls_back,
                 tests/test_review3_remaining.py::ReplayErrorIsRolledBack.
              6. The controlled failure X02: predicted first (GATE.md section 4), triggered with a planted
                 reply, caught by the comparison, recovered through my note, my review at my terminal and
                 apply (evidence/controlled-failure/casebook.md).
              7. Every count in the README and the packet that is listed in scripts/check_packet.py equals
                 the count recomputed from the run's results.json; every relative link and backticked test or
                 commit reference outside the word-for-word reviews exists (0 problems). It checks that a
                 target exists, not that it says what the link claims. The held-out file's SHA-256 is
                 unchanged since A26. All 158 saved evaluation rows re-derive from the exported attempt
                 records (evidence/32-attempts-export-and-rederivation.txt).
              8. The hook: one live Claude Code session (evidence/05-hook-live-check.md); since A32 it blocks
                 every command run in a registered workspace, and (since A34) also when its marker was
                 removed (tests/test_review3_fixes.py::HookNeverPassesACommandToTheHost,
                 tests/test_review4_fixes.py::HookBlocksWhenTheMarkerIsRemoved).
              9. 203 tests pass with Docker running (evidence/38-tests-after-stranger-run-fixes.txt).
             10. A stranger run: Ashwin ran it from a fresh clone on 2026-12-20, AI-assisted from setup;
                 his six findings were checked, and A37 changed what they showed (STRANGER-RUN.md).

How:          By hand: I typed approve or refuse at my own terminal for attempts 71 and 72. I re-ran the
                 October -mtime preview on my Mac on 2026-10-13 (evidence/background). I reviewed all 31
                 labels (two "no" answers changed X10 and X12) and wrote my reasons for H01 to H10. I judged
                 all 20 findings of the strict review (packet/audit-note.md section 2).
              By tests written before the code: for most changes, saved failing and then passing
                 (evidence/00, 03, 06, 11, 15, 20, 23, 26, 28, 30, 33, 35, 37). The exceptions are listed in packet/evidence.md
                 section 1.
              By recomputation: scripts/check_packet.py recomputes the listed counts from results.json.
              With Claude's help: Claude Code wrote all the code and tests, ran every run and drafted the
                 documents. A fresh Claude Code subagent wrote reviews 1 and 3; ChatGPT wrote reviews 2, 4 and 5.

Not checked:  1. Any real folder. Every workspace was built by DryRun from a synthetic spec.
              2. macOS or GNU find inside DryRun: every command ran in BusyBox.
              3. Another person approving a READY attempt. Only I approved, and only once. (Corrected
                 2026-12-20: once in the drill, attempt 72, and once more in the demo recording, in a
                 fresh copy that was not saved; README "Recording".) Ashwin's
                 stranger run typed approve only on a BLOCKED attempt, which was refused. His run was
                 AI-assisted and not timed (STRANGER-RUN.md).
              4. Whether I read each screen with care: the record shows the decision, not my attention.
              5. The hook live after A30, A32 and A34: the changes are tested offline only.
              6. Claude Code's Edit and Write tools: the hook covers Bash only. An edited protected list in
                 the marker is caught (A33); other edits are not.
              7. Any model other than claude-opus-5-5 and qwen2.5:3b, and more than 3 runs per case.
              8. A crash in a real evaluation run: the partial-save path (A33) is tested offline only.
              9. What a created or modified file says: the screen shows its size and SHA-256 (A33), not
                 its text.
              10. A host other than a Mac: Linux and Windows were not tried. (Corrected 2026-12-20: this
                  said "a host other than my Mac"; Ashwin's stranger run used his own Mac, macOS 26.6.2.)
              11. A baseline run without DryRun: the baseline is read from the same run.

Not claiming: That DryRun makes commands safe.
              That "24 of 30 right" measures normal use: it measures whether the change matched a contract,
              and normal use has no contract.
              That the held-out set was blind: Claude Code wrote it, and two rules came from a review that
              cited two held-out cases (evidence/18, corrected).
              That a person typed each decision: the terminal check is a convenience, not proof.
              That the separate check is fully independent of the snapshot code.
              That a result in the sandbox holds on my Mac.

Signed or withheld: Signed: I stand behind DryRun within its tested limits, but I do not claim it is ready for real files or other environments.
```

## Driver's seat

| Task | What Claude did | What I did | Why it stays with me |
|---|---|---|---|
| The gate | asked the six questions; implemented and tested against my answers | answered the six questions before any code (GATE.md, with the ChatGPT disclosure) | the rules the code must follow are a decision about my risk, not a technical step |
| Labels and cases | drafted all 31 cases and their expected results | answered every case, changed X10 and X12, wrote my reasons for H01 to H10 | the answer key decides what counts as right |
| Code and tests | wrote all of it, tests first for most changes | read the results, ran the drill, found the `review` bug at my own terminal | a passing test is not the same as a working tool at my terminal |
| Evaluation | ran every split and wrote the evidence notes | wrote my Expected line before each scored run | a prediction written after the run is not a prediction |
| Approvals | built the screen and the fingerprint | typed approve or refuse at my terminal | *mine:* I am responsible for accepting the consequences of a command, so the final approval must be my decision, not Claude’s. |
| Review findings | a fresh subagent reviewed; Claude Code checked facts and fixed what I judged real | judged all 20 findings | a reviewer of the same kind as the builder can share its blind spots |
| Decision and sign-off | drafted the sign-off from what ran | chose narrow, and signed (2026-12-20) | I am accountable for what is submitted |
