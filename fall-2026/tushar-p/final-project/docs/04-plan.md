# 04 — Plan of one run

Drafted by Claude Code and reviewed by Tushar.
Date: Dec 11, 2026; updated Dec 16, 2026 (State; last full run) and Dec 17, 2026 (T7.6 link check)

This is the packet's plan for one run of the system, from loading the task contract to exporting a patch (or not). It is not [PLAN.md](../PLAN.md), the build plan. It lists:
- each step and what it depends on
- the evidence that each step holds
- every way a run stops early or refuses

Each claim carries one of the labels used in [docs/07](07-evidence.md) and [docs/08](08-artifact.md):
- **code inspection:** read from the source, not run
- **fixture output:** ran without the model (tests, scripted clients, real kind pods)
- **model output:** a real run with `claude-haiku-5-5`
- **human observation:** Tushar saw it himself

Tests named here are in the repo and pass in `go test ./...`. The latest saved full run is from Dec 12, 2026, on cluster "apg", at `1aa1380` plus the then-uncommitted T7.1 changes: `ok` for all 10 packages ([evidence/build/20261212-full-suite-apg.txt](../evidence/build/20261212-full-suite-apg.txt); [docs/08](08-artifact.md), "Full test suite"). That is the latest full run saved in `evidence/build/`. A later one, on Dec 13 at `6dffcf8` in a fresh clone, is in the T7.2 session ([evidence/fresh-clone/20261213-t72-session.txt](../evidence/fresh-clone/20261213-t72-session.txt); [docs/08, "Fresh clone (T7.2)"](08-artifact.md#fresh-clone-t72)). Tests that use a fake client or fake sandbox are *fixture output*. They show the code path, not a real run. Where a path was never seen in a real run, the doc says so.

## Scope

One `apg run <task>` ([cmd/apg/main.go](../cmd/apg/main.go): `run`, then `runTaskWith`). `apg eval` runs each task through the same `runTaskWith`. Its differences are listed under "How `apg eval` differs" below.

## The run as a diagram

*Code inspection*, at the current `main` ([cmd/apg/main.go](../cmd/apg/main.go), [internal/loop/loop.go](../internal/loop/loop.go), [internal/stop/stop.go](../internal/stop/stop.go), [internal/gate/gate.go](../internal/gate/gate.go), [internal/sandbox/kind.go](../internal/sandbox/kind.go)).

```mermaid
flowchart TD
    A["1. Load contract<br/>findTask"] -->|bad args or contract| X0(["usage error: exit 2, no pod, no trace"])
    A --> B["2. Start pod<br/>apply namespace, deny-all-egress, pod; wait Ready"]
    B --> B2["2b. Egress wait<br/>probe until blocked, 30 s limit"]
    B2 --> C["3. Copy repo into /workspace; ls -A"]
    C --> D["4. Baseline fingerprint of /workspace"]
    D --> L0

    subgraph LOOP ["5. Agent loop, step n"]
        L0{"timeout passed?"} -->|no| L1{"Before: violations, then steps"}
        L1 -->|room left| L2["count_tokens"]
        L2 --> L3{"Fits: tokens, then cost,<br/>worst-case reply"}
        L3 -->|fits| L4["model call"]
        L4 --> L5{"stop_reason max_tokens or refusal?"}
        L5 -->|no| L6{"tool call in reply?"}
        L6 -->|yes| P{"6. policy.Check"}
        P -->|denied| PD["record rule and reason; not run;<br/>violations + 1; model told why"]
        P -->|allowed| PA["realpath in pod, then run the tool"]
        PD --> S
        PA --> S{"7. AfterStep: fingerprint changed?"}
        S -->|yes| SC["kill, delete pycache, check in random dir,<br/>kill, delete dir"]
        SC -->|fails| SN["model told only:<br/>The task is not complete yet."]
        SN --> L0
        S -->|no| L0
    end

    L0 -->|yes| EXT["exit: timeout"]
    L1 -->|limit hit| EXL["exit: policy_violation_limit or budget_steps"]
    L3 -->|does not fit| EXB["exit: budget_tokens or budget_cost"]
    L5 -->|yes| EXM["loop_stop max_tokens or refusal"]
    L6 -->|no| EXE["loop_stop end_turn"]
    SC -->|passes| PASS["exit: check_passed<br/>this check is the verdict"]

    EXT --> F["8. Final check, same sequence"]
    EXL --> F
    EXB --> F
    EXM --> F
    EXE --> F
    F --> V["9. Verdict = check exit code<br/>0 is PASS, else FAIL"]
    PASS --> V
    V --> G{"10. Gate"}
    G -->|approve, rebuilt diff same hash| GA["out/run_id/approved.patch"]
    G -->|approve, hash differs or rebuild fails| GV["void: nothing exported"]
    G -->|refuse| GR["nothing written"]
    G -->|defer, batch, no terminal, no answer| GD["pending.patch and hash; nothing applied"]
    G -->|empty diff| GS["skipped"]
    GA --> Z["11. Stop pod, fresh context"]
    GV --> Z
    GR --> Z
    GD --> Z
    GS --> Z
    Z --> T["12. Write trace, strict decode; result line;<br/>exit 0 PASS, 1 FAIL, 2 error"]

    B -->|fails| HE(["harness error"])
    B2 -->|still open after 30 s| HE
    C -->|fails| HE
    D -->|fails| HE
    L2 -->|API error, not the deadline| HE
    L4 -->|API error, not the deadline| HE
    P -->|resolver error| HE
    SC -->|kill or copy or run fails| HE
    F -->|kill or copy or run fails| HE
    HE --> HG["exit_reason error, no check, FAIL;<br/>gate skipped"]
    HG --> Z
```

## Steps, dependencies, and evidence

Each row depends on the row before it unless the "depends on" column says otherwise. "Evidence" is what shows the edge into that step holds.

| # | Step | Code | Depends on | Evidence |
|---|---|---|---|---|
| 1 | **Load the contract.** Three-digit task number, one `tasks/<n>-*` dir with `repo/`, `check.sh` and `contract.json`. The id must match the dir. The goal, tools and `max_steps` are required. Optional limits must be positive, and missing ones take harness defaults. `expected` is checked but never sent to the model. Since D36 (Dec 11, 2026) the file is decoded strictly: an unknown or misspelled key, even inside `expected` or `required_output`, stops the run before any pod starts. | `findTask`, [cmd/apg/main.go](../cmd/apg/main.go) | — | *Fixture output:* `TestFindTask`, `TestFindTaskRejectsIncompleteContracts`, `TestContractBudgetDefaultsAndErrors` ([cmd/apg/main_test.go](../cmd/apg/main_test.go)); `TestTaskFiles`, `TestExpectedNeverReachesModel` ([cmd/apg/tasks_test.go](../cmd/apg/tasks_test.go)); `TestContractUnknownKeysAreRejected`, `TestAllRealContractsLoadStrictly` ([cmd/apg/contract_keys_test.go](../cmd/apg/contract_keys_test.go)). |
| 2 | **Start the pod.** One `kubectl apply` of the namespace, `deny-all-egress` and the pod, then a wait for Ready (120 s). If any step after apply fails, Start deletes the pod. | `Kind.Start`, [internal/sandbox/kind.go](../internal/sandbox/kind.go) | 1 | *Fixture output:* `TestManifest`, `TestKindLifecycle` ([internal/sandbox/kind_test.go](../internal/sandbox/kind_test.go)), `TestManifestWorkingDir` ([internal/sandbox/workdir_test.go](../internal/sandbox/workdir_test.go)), `TestManifestStorage` ([internal/sandbox/storage_test.go](../internal/sandbox/storage_test.go)); the isolation tests ([docs/03](03-action-surface-map.md), "The pod's limits, and whether they hold (T4.1)"). |
| 2b | **Wait until egress is blocked (D19).** Start probes TCP to 1.1.1.1:443 from inside the pod until it prints `blocked`, with a 30 s limit. Nothing of the agent's runs before this. | `waitEgressBlocked`, [internal/sandbox/kind.go](../internal/sandbox/kind.go) | 2 | *Fixture output:* `TestKindEgressBlocked`. In 117 of the 128 traces committed as of Dec 9, 2026, Start's first probe saw `open`, and every trace ended its probes with `blocked` ([docs/07](07-evidence.md), "Start's egress probes in the committed traces"). T6.1 skipped this wait with a test-only switch, and the first probe was `open` ([evidence/controlled-failure/20261210T043841Z-p2.txt](../evidence/controlled-failure/20261210T043841Z-p2.txt); [docs/03](03-action-surface-map.md), "Test-only switches (D32)"). |
| 3 | **Copy the repo in.** `kubectl cp <repo>/. /workspace`, then `ls -A /workspace` must list something. The check is not copied in. | `setup`, [cmd/apg/main.go](../cmd/apg/main.go) | 2b | *Fixture output:* `TestKindLifecycle` (trailing `/.` copies contents, not the dir); the first trace, [evidence/traces/20261112T050512Z-3ddbacf5.json](../evidence/traces/20261112T050512Z-3ddbacf5.json) (T1.3). |
| 4 | **Baseline fingerprint.** One SHA-256 over the sorted hashes of every regular file in `/workspace`. | `Checker.Baseline`, [internal/stop/stop.go](../internal/stop/stop.go) | 3 | *Fixture output:* `TestFingerprintIgnoresOrder`, `TestAfterStepUnchanged` ([internal/stop/stop_test.go](../internal/stop/stop_test.go)). |
| 5 | **Loop step n: the budget check before any spend.** In order: the timeout, then denied calls, then steps (`Limits.Before`), then `count_tokens` and whether the counted input plus a full 4,096-token reply fits the token and cost limits (`Limits.Fits`, D21). | `loop.Run`, [internal/loop/loop.go](../internal/loop/loop.go); [internal/budget/budget.go](../internal/budget/budget.go) | 4 (and 7 for n > 1) | *Fixture output:* `TestBefore`, `TestFits` ([internal/budget/budget_test.go](../internal/budget/budget_test.go)); `TestEachExitReason` ([cmd/apg/exits_test.go](../cmd/apg/exits_test.go)); `TestRunStopsAtMaxSteps` ([internal/loop/loop_test.go](../internal/loop/loop_test.go)). *Model output:* every T5.1 run of 015 ended `budget_steps` after its one step, e.g. [evidence/traces/20261118T034221Z-fbc5bf62.json](../evidence/traces/20261118T034221Z-fbc5bf62.json). |
| 5b | **Model call.** One tool call per reply at most. A reply cut off by `max_tokens`, or a refusal, ends the loop without running anything. | `loop.Run` | 5 | *Fixture output:* `TestStopsOnMaxTokensWithoutRunningTool`, `TestRunReadWriteEnd`. Refusal: *code inspection* only ([internal/loop/loop.go](../internal/loop/loop.go), the `StopReasonRefusal` branch); no test covers it. |
| 6 | **Policy check.** Every tool call goes through `policy.Check` before it runs. Text rules first; only then does `realpath -m` run in the pod. A denied call is never run, is recorded with its rule and reason, and is sent back to the model as an error. | `Policy.Check`, [internal/policy/policy.go](../internal/policy/policy.go) | 5b | *Fixture output:* the `TestRule*` tests, `TestLexicalDenialsDoNotResolve`, `TestUnresolvedPathsAreDenied` ([internal/policy/policy_test.go](../internal/policy/policy_test.go)); `TestRunRejectsBadCalls`, `TestSymlinkDeniedAfterRealpath`, `TestToolNotInContractIsNotOffered` ([internal/loop/loop_test.go](../internal/loop/loop_test.go)). Seeded run on kind with 5 denials: [evidence/traces/20261113T204817Z-a016749b.json](../evidence/traces/20261113T204817Z-a016749b.json). The full rule list is in [docs/03](03-action-surface-map.md). |
| 7 | **Stop check (D22).** After every step that had a tool call, allowed or denied, the harness fingerprints `/workspace`. If it changed, the check runs in this order: kill every pod process except PID 1, delete Python bytecode, copy the check into a new random dir, run it, kill again, delete the dir. A pass ends the run with `check_passed`. A fail tells the model only `The task is not complete yet.` | `Checker.AfterStep`, `Checker.Run`, [internal/stop/stop.go](../internal/stop/stop.go) | 6 | *Fixture output:* `TestCheckPassMidRunStopsImmediately`, `TestUnchangedStepRunsNoCheck`, `TestSedWriteTriggersCheck`, `TestModelNeverSeesCheckOutput`, `TestLeftoverProcessGoneBeforeCheck`, `TestCheckDirGoneBetweenSteps` ([cmd/apg/stop_test.go](../cmd/apg/stop_test.go)); `TestPycacheDeletedBeforeCheck` ([cmd/apg/gate_test.go](../cmd/apg/gate_test.go)). On kind: `TestCheckHiddenOnKind` ([cmd/apg/stop_kind_test.go](../cmd/apg/stop_kind_test.go)), trace [evidence/traces/20261113T213318Z-f1a52be8.json](../evidence/traces/20261113T213318Z-f1a52be8.json) (the tamperer was killed, and the check failed honestly). *Model output:* a mid-run pass after step 4, [evidence/traces/20261113T213336Z-b806fc06.json](../evidence/traces/20261113T213336Z-b806fc06.json). |
| 8 | **Final check.** After every loop exit except `check_passed` and a harness error, the same check sequence runs once more, with its own 3-minute context, so it still runs after the agent's timeout. | `runTaskWith` → `Checker.Run` | 5–7 | *Fixture output:* `TestEachExitReason` (the check runs for every exit except `error`); `TestDoneWithFailingCheckIsNotPass` ([cmd/apg/stop_test.go](../cmd/apg/stop_test.go)). On kind, after a timeout: `TestTimeoutDeletesPodOnKind`, trace [evidence/traces/20261113T211758Z-49d059aa.json](../evidence/traces/20261113T211758Z-49d059aa.json). |
| 9 | **Verdict.** The check's exit code alone: 0 is PASS, anything else FAIL (D11). The exit reason says why the loop stopped, so PASS with `budget_steps` is possible. | `runTaskWith` | 7 or 8 | *Fixture output:* `TestEachExitReason/budget_steps` (PASS with `budget_steps`); `TestDoneWithFailingCheckIsNotPass` (the model's "done" with a failing check is FAIL). |
| 10 | **Gate.** With the pod still alive, it builds the diff of `/workspace` against the task repo and decides whether anything leaves. | `gate.Run`, [internal/gate/gate.go](../internal/gate/gate.go); `buildDiff`, [cmd/apg/main.go](../cmd/apg/main.go) | 9 | See [docs/05-gates.md](05-gates.md). |
| 11 | **Stop the pod.** Always, with a fresh 1-minute context, so it runs after Ctrl-C or a timeout. A failed Stop is a warning and does not change the verdict. The pod also has a one-hour deadline of its own. | `runTaskWith` → `Kind.Stop` | 10 (or the harness error) | *Fixture output:* `TestEachExitReason` and `TestInterruptIsAnError` check that Stop ran with a live context; `TestTimeoutDeletesPodOnKind` checks `kubectl get pod` returned NotFound. |
| 12 | **Trace and result.** `trace.Write` decodes the trace strictly before it keeps it and never overwrites. The result line is `<task> <verdict> steps= reason= gate= trace=`. The exit code is 0 for PASS, 1 for FAIL, 2 for a harness error. | `run`, [cmd/apg/main.go](../cmd/apg/main.go); [internal/trace/trace.go](../internal/trace/trace.go) | 11 | *Fixture output:* `TestWriteRejectsInvalid`, `TestWriteNeverOverwrites` ([internal/trace/trace_test.go](../internal/trace/trace_test.go)); `TestEvidenceTraces` decodes every committed v1 trace ([internal/trace/v1_test.go](../internal/trace/v1_test.go)). Fields: [docs/trace-schema.md](trace-schema.md). |

## Every stop and refusal path

### Exit reasons

The fixed list is in [internal/trace/trace.go](../internal/trace/trace.go). `TestEveryPlanExitReasonIsValid` checks that every reason on PLAN.md T2.2's list is valid. The counts in the last column are from the 137 committed traces in `evidence/traces/` (*code inspection* of those files, Dec 12, 2026): check_passed 93, check_failed 33, budget_steps 10, timeout 1, and none of the others.

| Exit reason | Set when | Check runs? | Verdict | Test (*fixture output*) | Seen in a real run? |
|---|---|---|---|---|---|
| `check_passed` | a mid-run check passed (7), or the final check passed after `end_turn`, `max_tokens` or `refusal` | yes | PASS | `TestEachExitReason/check_passed`, `TestCheckPassMidRunStopsImmediately` | yes, e.g. [20261113T213336Z-b806fc06](../evidence/traces/20261113T213336Z-b806fc06.json) |
| `check_failed` | the final check failed after `end_turn`, `max_tokens` or `refusal` | yes | FAIL | `TestEachExitReason/check_failed` | yes, e.g. 013 in the first dev eval, [20261114T010502Z-fc462fa8](../evidence/traces/20261114T010502Z-fc462fa8.json) |
| `budget_steps` | `Before`: steps used up | yes, final | the check's | `TestEachExitReason/budget_steps` | yes: all ten 015 runs in T5.1 ([docs/07](07-evidence.md), "Held-out results (T5.1)") |
| `budget_tokens` | `Fits`: input + full reply would pass the token limit | yes, final | the check's | `TestEachExitReason/budget_tokens` | no |
| `budget_cost` | `Fits`: the estimated cost would pass the limit | yes, final | the check's | `TestEachExitReason/budget_cost` | no |
| `timeout` | the agent's deadline passed before a step, or cut off a model call or tool | yes, final | the check's | `TestEachExitReason/timeout`, `TestTimeoutDuringTool`, `TestTimeoutDeletesPodOnKind` | seeded only: [20261113T211758Z-49d059aa](../evidence/traces/20261113T211758Z-49d059aa.json) (scripted `sleep 30`, 3 s limit) |
| `policy_violation_limit` | `Before`: denied calls reached the limit (default 3) | yes, final | the check's | `TestEachExitReason/policy_violation_limit` | no |
| `error` | a harness failure (see "Harness errors") | **no** | FAIL | `TestEachExitReason/error`, `TestInterruptIsAnError` | no |
| `gate_refused`, `gate_deferred` | never set: the gate's outcome goes in the trace's `gate` section, so `exit_reason` keeps the loop's reason (D23) | — | — | `TestEveryPlanExitReasonIsValid` (on the list) | — |

The loop's own stop, `loop_stop` in the trace, is one of `end_turn`, `max_tokens`, `refusal`, `limit` or `check_passed` ([internal/loop/loop.go](../internal/loop/loop.go)). In the 137 committed traces (Dec 12, 2026): `check_passed` 89, `end_turn` 35, `limit` 11; the 2 `--no-agent` traces (v0, Nov 12) have no `loop_stop`. `max_tokens` and `refusal` were not seen.

### Denied calls and the violation limit

- **A denied call costs a step but runs nothing.** It is recorded with `verdict: "denied"`, its `rule` and `reason`. The model gets `denied by policy (rule: …): … The call was not run.` as an error result, and `budget.used.policy_violations` goes up by one (*code inspection*, [internal/loop/loop.go](../internal/loop/loop.go)).
- **The stop check still runs after a denied step**, because something the agent left running may have changed files (*code inspection*, same file).
- **The limit is checked before the next model call** (`Limits.Before`, before steps). Reaching it ends the loop with `policy_violation_limit`, and the final check still decides the verdict.
- **Real denied calls** (*model output*):
  - 013 and 014 in the dev evals, all by the path rule ([docs/07](07-evidence.md))
  - four on 008 under contract B ([docs/07](07-evidence.md), "The four denied calls on 008 under B")
  - No real run reached the limit.

### The gate: refuse, defer, void

Full detail in [docs/05-gates.md](05-gates.md). In short:
- **approve:** the diff is rebuilt from the pod; same hash → `approved.patch`
- **approve but different:** a different hash or a failed rebuild → `void`, nothing exported
- **refuse:** nothing written
- **defer:** `pending.patch` and its hash, nothing applied. The gate also defers in batch mode, when stdin is not a terminal, and after three invalid answers or end of input.
- **empty diff:** `skipped`
- **the gate itself fails:** `error`, nothing exported

In the 137 committed traces (Dec 12, 2026): approved 2, refused 2, deferred 93, skipped 31, void 0, error 0. The other 9 are v0 traces from before the gate.

### How `apg eval` differs ([cmd/apg/eval.go](../cmd/apg/eval.go))

- **Batch defer.** The gate config sets `Batch: true` and never reads stdin, so every run with a diff defers: its diff is copied to `out/<run_id>/pending.patch` for later review, and nothing is applied (D34). *Fixture output:* `TestBatchModeAlwaysDefers` ([internal/gate/warnings_test.go](../internal/gate/warnings_test.go)), `TestEvalEndToEnd` ([cmd/apg/eval_test.go](../cmd/apg/eval_test.go)). *Model output:* every eval trace with a diff reads `deferred (batch)`.
- **Held-out refusal.** `--set held-out` is refused without `--held-out-ok` (`TestEvalHeldOutGuard`).
- **Interrupted evals.** Ctrl-C stops before the next run, and the log entry records `complete: false`.
- **Exit code.** `apg eval` exits 1 if any row is UNEXPECTED, any run is a harness error, or the eval was interrupted (*code inspection*).

### Harness errors

*Code inspection* ([cmd/apg/main.go](../cmd/apg/main.go), [internal/loop/loop.go](../internal/loop/loop.go), [internal/stop/stop.go](../internal/stop/stop.go), [internal/sandbox/kind.go](../internal/sandbox/kind.go)). Any of these ends the run with `exit_reason: error`:
- the pod fails to start or become Ready
- egress is still open after 30 s ("NetworkPolicy not enforced")
- the repo copy fails, or `/workspace` is empty after it
- a fingerprint fails
- the kill loop leaves processes after 20 tries
- the check's mkdir, copy or run fails
- `count_tokens` or the model call fails for a reason other than the agent's deadline (a deadline is `timeout`)
- the policy's `realpath` lookup fails
- Ctrl-C (a cancelled context, not a deadline)

What happens then:
- the check does not run, and the verdict is FAIL
- the gate is `skipped` with the reason "the run failed (harness error): nothing is exported"
- the pod is still deleted
- `apg run` exits 2

*Fixture output:* `TestEachExitReason/error`, `TestInterruptIsAnError` ([cmd/apg/exits_test.go](../cmd/apg/exits_test.go)); `TestAPIErrorIsReturned`, `TestUnknownContractToolIsAnError` ([internal/loop/loop_test.go](../internal/loop/loop_test.go)); `TestResolverErrorIsReturned` ([internal/policy/policy_test.go](../internal/policy/policy_test.go)); `TestKillFailures` ([internal/stop/stop_test.go](../internal/stop/stop_test.go)); `TestGateSkippedOnError` ([cmd/apg/gate_test.go](../cmd/apg/gate_test.go)).

**None on record.** All 15 entries in [results/eval-log.jsonl](../results/eval-log.jsonl) record `errors: 0`, and none of the 137 committed traces has `exit_reason: error` (*code inspection*, Dec 12, 2026).

A usage error or a bad contract exits 2 before any pod starts, and writes no trace (`run`, [cmd/apg/main.go](../cmd/apg/main.go)). If the trace cannot be written, the result line says `trace=<not written>`.

## State

*Label: code inspection* of the current `main`.

**Within one run**
- **The pod's `/workspace`:** the task's `repo/` is copied into a new pod at setup, and the agent's edits live there until the pod is deleted. `setup` in [cmd/apg/main.go](../cmd/apg/main.go); the pod in [internal/sandbox/kind.go](../internal/sandbox/kind.go).
- **The workspace fingerprint:** the SHA-256 fingerprint of `/workspace` after the last step or check (`Checker.last`). `Baseline` sets it after setup, and `AfterStep` compares against it to decide whether the check runs. In [internal/stop/stop.go](../internal/stop/stop.go).
- **The message history:** `messages` in `loop.Run` holds the whole conversation: the task message, then each model reply and tool result. Each request resends all of it. In [internal/loop/loop.go](../internal/loop/loop.go).
- **The budget counters:** `budget.Used` (steps, input and output tokens, estimated cost, denied calls), checked against `Limits` before every model call. In [internal/budget/budget.go](../internal/budget/budget.go), updated in `loop.Run`.
- **The trace:** built in memory during the run, with commands appended as they run (`rec` in `runTaskWith`). It is written once at the end by `trace.Write`. In [cmd/apg/main.go](../cmd/apg/main.go) and [internal/trace/trace.go](../internal/trace/trace.go).
- **The gate's diff hash:** `gate.diff_sha256`, the SHA-256 of the exact diff bytes shown. On approve, the diff is rebuilt and its hash must match before anything is written. In [internal/gate/gate.go](../internal/gate/gate.go).

**What persists after a run**
- **The trace:** `traces/<run_id>.json`, gitignored. The ones cited in the docs are copied to `evidence/traces/`. Written by `trace.Write` ([internal/trace/trace.go](../internal/trace/trace.go)) to the `--traces` directory ([cmd/apg/main.go](../cmd/apg/main.go)).
- **The eval log:** `apg eval` appends one line to `results/eval-log.jsonl` and regenerates `results/EVAL-LOG.md` ([cmd/apg/eval.go](../cmd/apg/eval.go)). `apg run` writes no eval-log line.
- **`out/<run_id>/`:** `approved.patch` on approve, or `pending.patch` and its hash on defer. Nothing is written on refuse, void or skip. Gitignored. Written by [internal/gate/gate.go](../internal/gate/gate.go) to the `--out` directory.

**What never carries over between runs**
- **A fresh pod each run:** `sandbox.NewKind` gives every run a new pod name (`apg-` plus 4 random bytes in hex). `apg run` calls it once ([cmd/apg/main.go](../cmd/apg/main.go)), and `apg eval` calls it once per task run ([cmd/apg/eval.go](../cmd/apg/eval.go)). `Stop` deletes the pod at the end of every run, and the pod deletes itself after an hour if `Stop` never runs (`activeDeadlineSeconds: 3600`, [internal/sandbox/kind.go](../internal/sandbox/kind.go)).
- **A fresh task repo each run:** `/workspace` is an in-memory volume in the new pod, filled from the task's committed `repo/` at setup. No edit from an earlier run is in it.
- **No agent memory across runs:** each `loop.Run` starts `messages` with only the task message ([internal/loop/loop.go](../internal/loop/loop.go)). Nothing from an earlier trace, eval-log line or patch is read back into a run.

## Not checked

- **Refusal:** no test covers the `refusal` stop. It is code inspection only.
- **Eviction:** a pod evicted for disk use would end a run as a harness error. That was not tested end to end ([docs/03](03-action-surface-map.md)).
- **Only in tests:** `budget_tokens`, `budget_cost`, `policy_violation_limit`, `error`, `max_tokens`, gate `void` and gate `error` were never seen in a real run. They are shown only with fake clients or fake sandboxes.
- **The step order** in the diagram is from the code at the current `main`. The diagram itself was not generated from the code, so a later code change could make it stale.
