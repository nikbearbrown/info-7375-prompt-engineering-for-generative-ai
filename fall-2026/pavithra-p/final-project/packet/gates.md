# gates

Written 2026-12-17, before any DryRun code. Drafted by Claude Code from my gate ([GATE.md](../GATE.md)) and PLAN.md A1, A2, A7, A17, A18. Every human approval in DryRun is listed here, with what the approver saw.

## Gate 1: apply a proposal (the one that matters, GATE.md §1: "The most important action is `apply`, because it actually changes files.")

- **Who decides:** me, at a real terminal (`python3 -m dryrun review <attempt>` reads `/dev/tty`). *Added 2026-12-18 (A28):* `review` could not open the terminal on macOS until the controlled-failure drill found it; it was fixed tests-first, and its first real decisions are in [evidence/controlled-failure](../evidence/controlled-failure/casebook.md).
- **What I see:** the request; the command or commands; the predicted change next to the actual change from the sandbox; the contract result, or "intent was not checked" when there is none; the scope line ("tracked: this workspace only; anything else is not modeled"). Every path is escaped, so a name cannot hide a line or move the cursor. *Corrected 2026-12-19 (review 3, finding 9):* before A32, C1 control and bidirectional characters were not escaped, and commands were shown with JSON escaping (`\"*.log\"`) instead of as written. Both are fixed in A32 (`test_review3_fixes.py::ReviewScreenShowsTheCommandAsWritten`).
- **What the decision is bound to:** SHA-256 over the exact screen bytes I saw, the workspace id, the before-manifest hash, the contract, the diff, the after-copy hash, the image digest, the policy version and the attempt id (A18). *Added 2026-12-19 (A34, review 4 C1):* until A34 the after-copy hash was taken at the review, so a copy changed between the run and the review was bound as if it had passed the checks. The hash is now also taken when the run ends; if the copy differs at the review, the screen says so and approve is refused. The policy version is a string I change by hand when the policy changes, not a hash of the code.
- **Choices:** approve, refuse, defer. Nothing else is accepted (`test_g1_a_person_decides_approve_refuse_or_defer_and_nothing_else`).
- **Effect of approve:** `apply` may replay that diff once, within 30 minutes, if the workspace still matches the before-manifest and the fingerprint still matches.
- **While pending (defer or no decision):** nothing changes; the attempt stays READY and can be reviewed later. An expired approval cannot be used; a new review is needed.
- **Rollback limit:** a backup is taken before apply and restored automatically if the independent verifier finds the result differs from what I approved, or (since A34, review 4 C2) if the verifier itself fails with an error. Once I run `clean`, the backup is gone and an applied change cannot be undone.
- **Cannot be approved:** a BLOCKED, DECLINED, INVALID, REPEAT or BUDGET attempt (`test_g3_…_apply_refuses`).

## Gate 2: recover a blocked proposal (GATE.md §4: "block approval until I review the corrected proposal")

- **Who decides:** me, by running `python3 -m dryrun revise <attempt>` with a note to the model or a command I write myself.
- **What I see first:** the blocked attempt's screen, with its findings.
- **Effect:** a new attempt, linked to the blocked one, that goes through the whole loop and then Gate 1 again. The loop never does this on its own (A1). *Added 2026-12-17 (A24):* I may keep the command and correct only the prediction; that runs again and is checked fresh. Sending the identical command and prediction again is refused as REPEAT (`test_loop.py::Exits::test_same_command_with_a_corrected_prediction_runs_again`, `test_repeat_of_the_same_command_and_the_same_prediction`).

## Gate 3: run the held-out cases (once)

- **Who decides:** me, by adding `--final` to the evaluation command.
- **What I see:** the dev results and the frozen held-out file hash recorded in PLAN.md.
- **Effect:** the held-out cases run once per model label; the result is saved whatever it is. *Corrected 2026-12-17 during the checklist audit:* this line first said "once", but the code allows one run per model label (for example `claude` and `ollama-qwen2.5`; *corrected 2026-12-19:* the label actually used is `ollama`). It refuses a run without `--final` and a second run for the same label (`test_evaluate.py::HeldOutLock`, tests added after the code).

*Added 2026-12-18:* the held-out split ran once for `claude` and once for `ollama`, both on 2026-12-18 ([evidence/18](../evidence/18-heldout-run-2026-12-18.md), [evidence/19](../evidence/19-ollama-runs-2026-12-18.md)).

## Not a gate

- Pushing to GitHub and submitting are my actions outside DryRun.
- Python's status rules (READY, BLOCKED, DECLINED) are checks, not approvals: they decide what may reach me, never what is applied.
