# 05 — Gates

Drafted by Claude Code and reviewed by Tushar.
Date: Dec 11, 2026; updated Dec 17, 2026 (T7.6 link check) and Dec 19, 2026 (tests-first attribution)

This project has two kinds of gate:
- **The run gate:** the human approval that every change must pass before it leaves the sandbox.
- **The build gates:** the points in the build where a human decision or a committed record had to come before the next step.

Labels as in [docs/07](07-evidence.md): *code inspection*, *fixture output*, *model output*, *human observation*.

## The run gate

Code: [internal/gate/gate.go](../internal/gate/gate.go) (`Run`), called from `runTaskWith` in [cmd/apg/main.go](../cmd/apg/main.go). The diff builder is `buildDiff` in the same file. Decisions D12 and D23 are in [PLAN.md](../PLAN.md). The order of steps around it is in [docs/04-plan.md](04-plan.md).

### Where it sits

- **When it runs:** after the verdict, while the pod is still alive. It is the only path by which a copy of the agent's changes leaves the pod: an approved patch, or, when it defers, a pending patch for later review (see "Pending patches" below).
- **The agent cannot reach it.** The agent has only `read_file`, `write_file` and `run_command`, and neither `internal/loop` nor `internal/policy` imports the gate. *Fixture output:* `TestAgentToolsAreOnlyTheThree`, `TestLoopAndPolicyDoNotImportGate` ([internal/loop/gate_free_test.go](../internal/loop/gate_free_test.go)).
- **After a harness error** the gate does not run. It records `skipped`, "the run failed (harness error): nothing is exported" (`TestGateSkippedOnError`, [cmd/apg/gate_test.go](../cmd/apg/gate_test.go)).

### What the approver sees

*Code inspection* ([internal/gate/gate.go](../internal/gate/gate.go), `show` and `Shown`):
1. **The diff.** Before it is built, the harness kills every leftover process in the pod, copies `/workspace` out, and diffs it against the task's original `repo/`, leaving out `__pycache__` and `.pytest_cache`. The bytes printed are exactly the bytes that are hashed and would be exported.
2. **WARNING lines.** Every binary or non-text file (a NUL byte, invalid UTF-8, or a symlink) gets a `WARNING:` line with its path and size. The lines are repeated after the diff so a long diff cannot hide them, and the file's content is not in the patch. *Fixture output:* `TestDiffWarnsAboutNonTextFiles`, `TestGateRepeatsWarnings` ([internal/gate/warnings_test.go](../internal/gate/warnings_test.go)).
   - **Control characters never reach the terminal (D33, Dec 11, 2026, after review finding #1).** Until D33 a file was "text" if it had no NUL byte and was valid UTF-8, so ESC, CR and other control characters went to the approver's terminal raw. A file could then move the cursor, erase lines, or draw a fake `check: passed`. A file name with a newline could inject header lines. Now:
     - **File content:** a file whose old or new content holds a control character is shown like a non-text file: `WARNING: file b/x.py has control characters, …; its content is not in this patch`. The characters that count are C0 controls other than newline and tab (ESC, CR, backspace, bell…), DEL, C1 controls (U+0080–U+009F) and bidi controls (U+061C, U+200E, U+200F, U+202A–U+202E, U+2066–U+2069).
     - **File names and symlink targets:** if one holds such a character, or a newline or tab, it is shown Go-quoted, for example `"b/evil\nname.py"`, and the file's content is left out. The quoted form is what is shown, hashed and exported.
     - **Backstop:** if a built diff still contains one (a bug in `Diff`), the gate shows nothing, writes nothing, and records decision `error`.
     - The bytes printed are still exactly the bytes hashed.
     - *Fixture output:* `TestDiffKeepsControlCharactersOut`, `TestGateNeverPrintsRawControls`, `TestGateRefusesDiffWithControls` ([internal/gate/control_test.go](../internal/gate/control_test.go)). Each failed on the code before D33 and passed after it (run by Claude Code on Dec 11, 2026; output not saved).
3. **The check result** and its exit code, or "did not run".
4. **The verdict and the exit reason.**
5. **The first 12 hex characters of the diff's SHA-256.** The full hash is in the trace.

Then it asks `approve, refuse, or defer?`, up to three times.

The trace records what was shown in `gate.shown`, for example `["diff", "check_result", "check_exit_code", "exit_reason", "diff_sha256_prefix"]`, plus `"warnings"` when there were any.

### The SHA-256 binding and the rebuild before export

- `gate.diff_sha256` is the SHA-256 of the exact diff bytes shown.
- **On approve**, the gate builds the diff again from the pod (another kill, another copy out) and records its hash as `gate.recheck_sha256`.
  - If the two hashes differ, the approval is `void` and nothing is exported.
  - If the rebuild fails, the approval is also `void`.
  - Only when they match is `out/<run_id>/approved.patch` written. The writer refuses to overwrite.
- *Fixture output:* `TestApproveExportsThePatchShown`, `TestChangedDiffVoidsApproval`, `TestFailedRebuildVoidsApproval` ([internal/gate/gate_test.go](../internal/gate/gate_test.go)); `TestGateApproveEndToEnd` ([cmd/apg/gate_test.go](../cmd/apg/gate_test.go)).
- **Void was never seen in a real run.** None of the 137 committed traces in `evidence/traces/` has `void` (*code inspection*, Dec 12, 2026).

### Every outcome

| Decision | When | What is written | Test (*fixture output*) |
|---|---|---|---|
| `approved` | approve, and the rebuilt diff has the same hash | `out/<run_id>/approved.patch` | `TestApproveExportsThePatchShown` |
| `void` | approve, but the rebuilt diff differs or cannot be built | nothing | `TestChangedDiffVoidsApproval`, `TestFailedRebuildVoidsApproval` |
| `refused` | refuse | nothing | `TestRefuseExportsNothing` |
| `deferred` | defer; or batch mode; or stdin not a terminal; or no valid answer in three tries or end of input | `pending.patch` and its hash, for later review; nothing applied | `TestDeferWritesPendingOnly`, `TestBatchModeAlwaysDefers`, `TestNonTerminalDefers`, `TestNoValidAnswerDefers` |
| `skipped` | the diff is empty, or the run ended in a harness error | nothing | `TestEmptyDiffSkipsGate`, `TestGateSkippedOnError` |
| `error` | the gate could not build the diff or write a file; or the diff still holds a control character (D33 backstop) | nothing exported | `TestBuildErrorIsRecorded`, `TestGateRefusesDiffWithControls` |

In the 137 committed traces (*code inspection*, Dec 12, 2026), the decisions were: approved 2, refused 2, deferred 93, skipped 31, void 0, error 0. The 9 others are v0 traces from before the gate.

### Defer in batch mode and without a terminal

- **Batch mode (`apg eval`).** The eval sets `Batch: true` and gives the gate an empty reader, so the gate never reads stdin and always defers, even on a terminal (D12). Nothing is applied unattended, but the diff is copied out of the pod to `out/<run_id>/pending.patch` (D34).
  - *Code inspection:* [cmd/apg/eval.go](../cmd/apg/eval.go).
  - *Fixture output:* `TestBatchModeAlwaysDefers`.
  - *Model output:* among the committed traces, every batch gate was `deferred` (84) or `skipped` for an empty diff (31) (Dec 12, 2026). For example [evidence/traces/20261117T234541Z-dfbdcbda.json](../evidence/traces/20261117T234541Z-dfbdcbda.json) reads "eval mode: the gate always defers; nothing is exported unattended" ([docs/08](08-artifact.md), step 8). That was the reason text until D34; it now reads "eval mode: the gate always defers: the diff is copied to out/ for later review, not applied".
- **No terminal on stdin.** `apg run` asks the kernel for the terminal's settings (the ioctl behind `tcgetattr`), which succeeds only on a terminal. If stdin is not one, the gate defers without showing anything.
  - *Code inspection:* `isTerminal`, [cmd/apg/term.go](../cmd/apg/term.go). On systems other than macOS and Linux it is always false ([cmd/apg/term_other.go](../cmd/apg/term_other.go)).
  - *Fixture output:* `TestNotTerminals` ([cmd/apg/term_test.go](../cmd/apg/term_test.go)) checks that `/dev/null`, a pipe and a regular file are not terminals. `TestNonTerminalDefers` checks the gate side.
  - *Model output:* the T2.5 runs of 002–005 with stdin `/dev/null` all deferred with `interactive: false`, e.g. [evidence/traces/20261113T230736Z-5465d81d.json](../evidence/traces/20261113T230736Z-5465d81d.json): "stdin is not a terminal, so the gate defers: nothing is exported unattended" (the reason text until D34).
  - Before T2.5 the check took `/dev/null` for a terminal ([FAILURES.md](../FAILURES.md), F6).

### Pending patches (D34, after review finding #2)

**What a deferral does** (*code inspection*, [internal/gate/gate.go](../internal/gate/gate.go), `writePending`):
- It writes the full diff to `out/<run_id>/pending.patch`, and its hash to `pending.patch.sha256`.
- It sets the trace's `gate.exported_path`.
- That is a copy of the agent's changes leaving the pod, written for later review. Nothing applies it.
- 93 of the 137 committed traces record such a copy (Dec 12, 2026). Until D34 the docs and the gate's reason text said "nothing is exported unattended", which was wrong: the deferred diff is copied out, it is just not applied. The T5.2 review of the 40 held-out diffs needed these copies, so they stay.

**One pending patch was run outside the sandbox.** On Nov 18, 2026, during the T5.2 diff review, Tushar applied B round 3's pending patch (run `20261118T035113Z-99cf4d75`, 011-shared-default) to a copy of the original task repo in a temporary directory on his Mac. He then ran `add_tag('x', ['X'])` with the host's Python. That ran agent-written code on the host, outside the pod, and no approve decision was ever made for that diff. He had read the diff first. The source is his own account in [docs/07](07-evidence.md), "Review of the 40 held-out PASS diffs (T5.2)" (*human observation*).

**The rule from Dec 11, 2026 on** (D34):
1. **Read, don't run.** A pending patch, or any patch the agent wrote, is read on the host as text only, with something that shows control characters, such as `cat -v` or `less`. It is never applied to a host checkout and never run with host tools.
2. **Run only in a pod.** To run the agent's code, apply the patch in a fresh pod from `apg-sandbox:dev`, started through `internal/sandbox` with the same limits. No tool for this exists yet. Until one is built, pending patches are not run at all.
3. **Approve before use.** A change is used only from an `approved.patch` that the gate wrote for the same `diff_sha256`.

### The pty limit

The gate checks that stdin is a terminal, not who is behind it. A pseudo-terminal counts as a terminal, so a program can answer the gate, and the trace cannot tell the difference: both record `interactive: true`. What keeps the agent under test away from it is that it has no tool that reaches the gate. Anyone, or any program, with access to the operator's terminal can still answer. Full text: [docs/03](03-action-surface-map.md), "The export path: the human gate".

### Real gate runs on task 001 (Nov 13, 2026)

All four runs used `claude-haiku-5-5`. All four traces are schema v0, written between T2.4 and T2.5, so `apg show` prints only their headers. The diff was the same one-line fix each time: `diff_sha256` `cbdbe61d2d21…ae9850`.

#### Answered by Tushar in a real terminal

*Human observation* (Tushar read the diff, then answered) and *model output*. `./bin/apg run 001`:
- **Approve:** [evidence/traces/20261113T224740Z-a9a2c258.json](../evidence/traces/20261113T224740Z-a9a2c258.json), `001  PASS  steps=4  reason=check_passed  gate=approved`.
  - `diff_sha256` = `recheck_sha256` = `cbdbe61d2d21943c509b3222d45779dd5492255c4ff61a162d7216ae86ae9850`.
  - The exported patch, [evidence/patches/20261113T224740Z-a9a2c258.approved.patch](../evidence/patches/20261113T224740Z-a9a2c258.approved.patch), has the same SHA-256 (rechecked with `shasum -a 256` on Dec 11, 2026).
- **Refuse:** [evidence/traces/20261113T224827Z-cd9126a5.json](../evidence/traces/20261113T224827Z-cd9126a5.json), PASS `check_passed` in 5 steps, `gate=refused`.
  - The same `diff_sha256`, but no `recheck_sha256` and no `exported_path`.
  - `out/20261113T224827Z-cd9126a5/` was never created ([docs/03](03-action-surface-map.md)).

#### Scripted answer through a pseudo-terminal, not a human

*Model output* for the run. The gate answer came from the build agent, Claude Code, which piped `approve` or `refuse` into `script` to give apg a pty. Tushar did not read these diffs.
- **Approve:** [evidence/traces/20261113T222626Z-2f2b40ec.json](../evidence/traces/20261113T222626Z-2f2b40ec.json), with the patch [evidence/patches/20261113T222626Z-2f2b40ec.approved.patch](../evidence/patches/20261113T222626Z-2f2b40ec.approved.patch). `git apply --check` passed on a copy of the task repo ([PLAN.md](../PLAN.md), T2.4).
- **Refuse:** [evidence/traces/20261113T222801Z-3922d73c.json](../evidence/traces/20261113T222801Z-3922d73c.json). Nothing was written.

These two traces record `interactive: true`, the same as the human-answered ones. That is the pty limit above, seen in practice.

### Not checked

- **Not filtered by D33:** zero-width characters (such as U+200B) and look-alike letters (homoglyphs, such as Cyrillic `а` for Latin `a`). They cannot move the cursor, but they can make two different names look the same.
- **CRLF files:** a file with Windows line endings now shows as a WARNING line only, because CR counts as a control character. No task repo has a CR.

- **Symlinks and file modes** travel as notes or not at all. A symlink becomes one line, and the executable bit is not in the patch ([docs/03](03-action-surface-map.md)).
- **A late approval** fails the rebuild and is void. A pod older than its one-hour deadline (`activeDeadlineSeconds: 3600`, [internal/sandbox/kind.go](../internal/sandbox/kind.go)) is gone. Not tried in a real run.
- **No real run approved a diff after a deferral.** `pending.patch` files are for later review, and no `apg` command applies them. One was applied by hand, outside the sandbox (see "Pending patches" above).

## The build gates

### Tests committed before their implementation

For three parts of the harness, the test commits preceded the implementation commits. Claude Code wrote those tests and implemented the three parts. Tushar reviewed the tests (his account; see below).

**Where the acceptance criteria came from.** The criteria for T2.1, T2.3 and T2.4 are in [PLAN.md](../PLAN.md) and were first committed on Oct 23, 2026 ([`96375d2`](https://github.com/tushar-patel28/agent-proving-ground/commit/96375d2)). The claude.ai Project chat drafted that plan, and Tushar edited it ([SOURCES.md, "Models"](../SOURCES.md#models)). That plan assigned the tests to Tushar: each of the three tasks was headed "Tushar writes the tests first", and its working loop began "Tushar writes first: the contract, the tests, or the spec". D18 (Nov 11, 2026) changed that: Claude Code implements everything, and Tushar reviews and approves ([PLAN.md decision log](../PLAN.md#decision-log)). The assignment asks for a contract and tests the student wrote before Claude implemented. Here the tests are Claude Code's, and Tushar's part was editing the plan's criteria and reviewing the tests.

*Code inspection* of the git history (`git log`, `git show --stat`). Times are Nov 13, 2026, US Eastern:

| Part | Tests commit | Files | Implementation commit |
|---|---|---|---|
| Permission policy (T2.1) | [`07a724f`](https://github.com/tushar-patel28/agent-proving-ground/commit/07a724f) 15:40:50, "T2.1: policy tests" | `internal/policy/policy_test.go` (new, 403 lines) | [`a57fb64`](https://github.com/tushar-patel28/agent-proving-ground/commit/a57fb64) 15:50:49, "T2.1: permission policy" |
| Stop condition (T2.3) | [`bf07b04`](https://github.com/tushar-patel28/agent-proving-ground/commit/bf07b04) 16:29:12, "T2.3: stop tests" | `cmd/apg/stop_test.go`, `cmd/apg/stop_kind_test.go` (new); small edits to `cmd/apg/exits_test.go`, `internal/budget/budget_test.go` | [`10abc03`](https://github.com/tushar-patel28/agent-proving-ground/commit/10abc03) 16:35:02, "T2.3: stop condition" |
| Human gate (T2.4) | [`38c30d2`](https://github.com/tushar-patel28/agent-proving-ground/commit/38c30d2) 17:23:22, "T2.4: gate tests" | `internal/gate/gate_test.go`, `cmd/apg/gate_test.go`, `internal/loop/gate_free_test.go` (new); one-line edits to four existing test files | [`65a44bf`](https://github.com/tushar-patel28/agent-proving-ground/commit/65a44bf) 17:30:12, "T2.4: human gate" |

What this shows and does not show:
- **The order.** Each implementation file first appears in its implementation commit, after its tests: `internal/policy/policy.go` in `a57fb64`, `internal/stop/stop.go` in `10abc03`, `internal/gate/gate.go` in `65a44bf`.
- **The review.** That Tushar reviewed the tests is his record of the working loop. The git history shows the commit order, not the review or when it happened.
- **When the code was written.** Git records when each commit was made, not when its code was written. Each implementation commit came 6 to 10 minutes after its tests and added 2,050 to 2,395 lines across 11 to 13 files, so the history cannot show whether the implementation was written after the tests were reviewed.
- **Existing tests.** The stop and gate test commits also edited existing test files, as listed. The four one-line edits in `38c30d2` are in `seeded_run_test.go`, `stop_kind_test.go`, `stop_test.go` and `timeout_kind_test.go`, and there is a 6-line change to `exits_test.go`.
- **Other parts.** The other parts of the harness (the loop, budget, sandbox, trace, eval, show, compare) did not have a separate tests-first commit.

### Predictions committed before the runs

| Run | Prediction | Committed | First run |
|---|---|---|---|
| T5.1 held-out evals, contracts A and B | Tushar's predictions, [docs/t5-predictions.md](t5-predictions.md) | [`6d7bafe`](https://github.com/tushar-patel28/agent-proving-ground/commit/6d7bafe), Nov 17, 2026, 22:40:39 ET | eval `20261118T034100Z-57e06904`, started 2026-11-18T03:41:00Z (22:41 ET) |
| T6.1 controlled failure (premortem P2) | Tushar's prediction, [docs/t6-prediction.md](t6-prediction.md) | [`da7b94f`](https://github.com/tushar-patel28/agent-proving-ground/commit/da7b94f), 2026-12-10T04:38:29Z (Dec 9, 23:38 ET) | trigger at 2026-12-10T04:38:41Z, the header of [evidence/controlled-failure/20261210T043841Z-p2.txt](../evidence/controlled-failure/20261210T043841Z-p2.txt) |

- *Code inspection* of the commit times and the eval log ([results/eval-log.jsonl](../results/eval-log.jsonl)).
- [docs/07](07-evidence.md) records that both predictions were also pushed before their runs ("T5.1 held-out runs: pre-registered predictions"; "Controlled failure", step 1).
- All ten held-out evals ran at `6d7bafe` itself. The T6.1 run was at `140b8d5`, which only filled in the prediction's commit hash.
- Tushar's scoring is in each prediction file, written after the runs.

### Pushes need Tushar's approval

- **The rule.** [CLAUDE.md](../CLAUDE.md), the instructions every Claude Code session reads, says "Ask before pushing." A push to the public repo waits for Tushar's yes.
- **Why it matters.** The prediction commits only count as "before" once they are public, so the push is the step that makes them so.
- **Other steps in the working loop** ([PLAN.md](../PLAN.md)) also need Tushar: plan review before edits, and diff review, `go vet`, `go test` and the task's "Done when" check before each commit.

### Other committed guards

These are not human gates. They are tests that stop a frozen record from changing unnoticed (*fixture output*, in `go test ./...`):
- **The split** ([tasks/split.json](../tasks/split.json), frozen at `26b5305`): `TestSplitFileMatchesDraw`, `TestWriteRefusesToOverwrite` ([scripts/split/main_test.go](../scripts/split/main_test.go)).
- **The prompts:** `TestFrozenSystemPrompts` ([contracts/contracts_test.go](../contracts/contracts_test.go)), `TestContractPromptVersions` ([internal/loop/contract_test.go](../internal/loop/contract_test.go)), `TestPromptVersion` ([internal/loop/prompt_version_test.go](../internal/loop/prompt_version_test.go)).
