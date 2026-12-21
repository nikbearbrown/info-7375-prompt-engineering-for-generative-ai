# Reviewer report, 2026-12-20 (model output, saved unchanged)

- **Reviewer:** a separate Claude Code subagent (general-purpose, model Claude Opus 5.5), launched 2026-12-20 shortly after 07:32 UTC, after Lavanya R's predictions were saved (07:32:10 UTC).
- **Access:** read-only by instruction. It could read files and run the unit tests and the seal check; it could not edit files or run Docker or Claude. It was told not to read the predictions file.
- **Brief:** find correctness bugs, over-claims in the docs, weak evaluation design, and fresh-clone failures. Verify each finding before reporting it.
- **When it read the folder:** the README and some packet files were still drafts. Several were updated by Claude while the review ran (see the audit note).

---

## Audit findings (most severe first)

**1. A fresh clone gets code that did not produce the results, and the README is stale.**
- `git log`: HEAD is f272798e (the seal commit). `git diff --stat` shows 9 checker files uncommitted: verdicts, loop, sandbox, signals, judge, gate, report and both prompts (100+/21−).
- Untracked: `checker/replay.py`, `tests/test_file_listing.py`, `tests/test_signal_additions.py`, all of `out/dev-2026-12-19-b`, `-c` and `heldout-2026-12-20`, `eval/RESULTS.md`, and `evidence/controlled-failure/`.
- Scenario: a grader clones the repo. They get the pre-tuning verdict code, with no path check and no signal additions. The controlled-failure command `python3 -m checker.replay …` fails with ModuleNotFoundError.
- The fingerprint does not hash the code or the prompts. So the only evidence that tuning was frozen before the held-out run is file modification times. They are consistent: code last touched 23:28 local on 12-19, the dev-c plan at 04:28 UTC, the held-out plan at 07:27 UTC. But they are not proof.
- `README.md` still says "DRAFT" and has "[Lavanya R writes]" placeholders. Under "What has not run yet" it says the held-out batch and scoring have not run and that the answer key "is a draft and not locked", which contradicts `eval/RESULTS.md`.
- `evidence/test-runs/2026-12-17-fresh-clone-same-machine.txt` predates the tuning.

**2. A Claude CLI timeout or error crashes the run after the approval is already used, and the time budget does not cover Claude calls.**
- `claude_call.py:36-37` runs with `timeout=300`. Nothing catches `subprocess.TimeoutExpired` or `FileNotFoundError`: `judge_with_retry` (`loop.py:61`) catches only `ContractError`, and `run_loop` (`loop.py:140`) catches only `SandboxError`.
- `__main__.py:276` marks the fixture used before the run starts.
- Scenario: one `claude -p` call hangs for 300 s. The exception kills `run-batch`. That fixture's approval is spent with no report, later fixtures never run, `summary.md` is not written, and the "retry once" rule is skipped.
- `judge_with_retry` never checks the clock. A step that starts at 599 s can still trigger 2 × 300 s of Claude calls, so "10 minutes" can stretch to about 20.

**3. The citation check is close to empty.**
- `verdicts.py:158-160`: `bool(quote.strip()) and quote in out and ...readme_line == step.readme_line and receipt.command == step.command`.
- The line check repeats what `parse_claude_reply` already checks. The command check is always true, because `box.run` sets `command=s.command`.
- Verified: a quote of `"e"` with `paths: []` gives "fail: documentation defect confirmed by a quote found in the receipt".
- The path check only runs if Claude opts in. With `paths: []` it is skipped, even when Claude's reason names a file that does not exist.

**4. The gate does not bind what actually runs.**
- `build_packet` (`gate.py:44-52`) hashes the README text, steps, image, network, permissions and limits. It does not hash:
  - the project's other files;
  - the folder actually copied in: `gate.json["fixture"]` and `batch-gate.json` `e["fixture"]` (`__main__.py:153`, `:280`);
  - `e["environment"]`, used by `_sandbox_for` (`:279`);
  - the pip environment variables, although `sandbox.py:43` says they are "shown at the gate".
- Scenario: approve d02, then edit `notes.py` to do something else. `run-batch` still passes `check_fixture_before_run` and runs the new code.

**5. The scorer counts a working fixture as clean when nothing ran.**
- `score.py:72-79` counts only fail, blocked and unclear as false alarms. "not run" is none of these.
- Tested: a fixture whose every step had `"status": "not run"` scored h11-adder as "clean" with 0 false alarms.
- Scenario: the Docker image is missing, every step is "not run", and every working fixture reports 0 false alarms.

**6. Step extraction accepts merged commands and wrong promised outputs.**
- `extraction.py:16,57,64`: `_norm` turns newlines into spaces.
- Verified: `"cp config.example.json config.json\npython app.py"` is accepted and becomes `cp config.example.json config.json python app.py`, which would fail on a working README.
- A promised output only has to appear somewhere in the README. In the held-out gate packet, h09's promised output is `It counts \`3 2 1\` and finishes with \`done\`.`. Had the command been right, the step would still have been marked "fail: promised output missing". The approver approved that screen.
- h14's step is anchored at prose line 11, not command line 14. So the flagged line depends on how Claude anchors each step.

**7. The refused-command list can be bypassed.**
- The pattern `(^|[;&|]\s*)sudo\b` is at `verdicts.py:31`.
- Verified with preflight: `env sudo id`, `$(sudo id)`, `bash -c "sudo id"` and `time sudo id` all returned None ("run it").
- These reach Claude's judgment instead of being blocked by code, so f20's result depends on how the README is worded.

**8. The outage check was tested only on the receipt it was tuned from.**
- The new phrases were taken from the f16 receipt, and the after-recovery replay uses that same receipt. No second outage receipt was tried.
- Inferred from pip's usual messages, not observed: "HTTP error 503 while getting" would not match `HTTP 503`, and "Read timed out" matches nothing. This is a concrete case of prediction 2.

**9. The seal skips hidden files.**
- `seal.py:16` uses `glob(..., recursive=True)` without `include_hidden`.
- A `.env` or `.python-version` added to a held-out fixture would be copied into the container, and `seal check` would not notice.
- No held-out fixture has a hidden file today.

## Checked and sound
- Tests: `unittest` ran 126 tests, all OK. `seal check`: unchanged since the seal (25 files).
- Approval rules: one run per approval, marked before the run. Refuse and defer stop it. A typed code that does not match is rejected. A changed README or changed steps make the approval invalid.
- Held-out ran once:
  - there is a single out folder;
  - approved 07:30:15 UTC, run 07:31:35–07:31:52, right after dev-c (07:31:00–07:31:23);
  - no tuning in between; code mtimes all predate the dev-c plan.
- Sandbox: no host folders mounted, and `docker cp` copies symlinks as links. Network is none or an internal-only network. Only HOME and the pip variables are passed in, and the container is removed in `__exit__`.
- Stops are decided by code (step, call and time budgets, dependency stops), and a bad reply gets one retry with the error.
- RESULTS.md honestly reports that the baseline also hits the held-out target and that row 9 is weaker evidence. The controlled-failure notes honestly say Claude never actually made the mistake (6 of 6 real calls were blocked).
