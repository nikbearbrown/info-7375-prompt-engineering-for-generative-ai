# PLAN.md — Agent Proving Ground

Build plan for Tushar Patel's INFO7375 final project. Every chat in this Project and every Claude Code session should read this file first.
**Update rule:** the copy in the repo is the live plan. When a task finishes, tick it here in the same commit (Claude Code can do this once Tushar has reviewed). Milestones go in the Milestone log, decisions in the Decision log. The claude.ai Project copy is a baseline only: re-upload it only when phases, tasks, or dates change, not for ticks.

- **Due:** Sun Dec 20, 11:59 pm ET. **Target submit:** Fri Dec 18.
- **Pace:** phase dates are latest-by dates. Work ahead whenever possible; finishing early is the goal.
- **Local repo:** `~/Documents/agent-proving-ground`
- **Public repo:** `github.com/tushar-patel28/agent-proving-ground`
- **Course folder (at submission):** `fall-2026/tushar-p/final-project/`
- **Build agent:** Claude Code, on Tushar's Claude subscription (university enterprise plan). Claude Code builds the project; it is not part of the system being built.

---

## Current status

- **Phase:** 8 — Submit
- **Next task:** a new tag and a course re-sync, then T8.4
- **Last updated:** Dec 19, 2026
- **Review:** Tushar read the drafted packet files before approving them; the checks he did not repeat himself are under "Not checked" in [docs/sign-off.md](docs/sign-off.md#not-checked) (Dec 19, 2026).

---

## How every task runs (the working loop)

1. Claude Code writes the task contract, checks, and tests; Tushar reviews and approves.
2. **Plan in Claude Code:** start `claude` in the repo, switch to plan mode, give it the task ID (for example "Do T1.2 from PLAN.md"). Review the plan before it edits.
3. **Claude Code implements.** Keep permission prompts on for commands and edits.
4. **Tushar reviews:** read the diff, run `go vet ./...` and `go test ./...`, and run the task's "Done when" check by hand.
5. **Commit** with the task ID in the message: `T1.2: kind sandbox via os/exec`.
6. **Log:** tell the claude.ai Project chat what went wrong or what you rejected (it keeps the friction log). Tushar writes FRICTIONAL.md at the end. Tick the task here, in the same commit.

Traces cited in PLAN.md or docs are copied to evidence/traces/ and committed; traces/ stays ignored.

## Course repo sync (at every milestone)

The personal repo is where the work happens, at your own pace. The course folder gets a copy at each milestone (M0–M8).

1. In the personal repo, commit everything and note the commit hash (`git rev-parse --short HEAD`).
2. Copy the tree, without `.git`, caches, binaries, or `.env`, into `fall-2026/tushar-p/final-project/` in the course repo.
3. Commit in the course repo with the message `M<n> sync from agent-proving-ground@<hash>`. Push.
4. Add the course commit hash to the Milestone log below.

In FRICTIONAL.md, link to personal-repo commits by full URL so a grader can open them.

**Driver's seat:** Claude Code implements everything; Tushar reviews and approves everything. FRICTIONAL.md stays in Tushar's own words.

---

## Phase 0 — Setup and Go basics (Oct 23 – Nov 5)

**T0.1 Install the toolchain** ✅ Done Oct 23: go1.27.3 darwin/arm64, Docker hello-world OK, git 2.52.0, Claude Code 2.1.306, harness API test call OK
1. Install Go 1.27.x (latest patch from go.dev/dl). Check: `go version`.
2. Install Docker Desktop. Check: `docker run hello-world`.
3. Install Git and the VS Code Go extension (includes gopls).
4. Check Claude Code: `claude --version`, signed in with your Pro account (it is already installed).
5. API key for the harness (needed from T1.4): create a Console workspace `apg-harness` with its own key and a spend limit (about $20 to start). Put `ANTHROPIC_API_KEY` in `~/.zshrc`, never in the repo.
- 🔎 **Research:** Claude Code plan mode, permission settings, and CLAUDE.md (code.claude.com/docs).
- **Done when:** all four tools print a version, and the test API call works with the harness key.

**T0.2 Create the repo** ✅ Done Oct 23: public repo github.com/tushar-patel28/agent-proving-ground, first commit df7b1bd pushed to main; `go build ./...` printed `go: warning: "./..." matched no packages`, exit 0
1. Create `~/Documents/agent-proving-ground`. Run `git init`.
2. Add `.gitignore` first (`.env`, `/bin/`, `/dist/`, OS and editor files). Commit.
3. Copy `PLAN.md` and `CLAUDE.md` (from this chat) into the repo root.
4. Run `go mod init github.com/tushar-patel28/agent-proving-ground`.
5. Add a stub `README.md` (one paragraph, future tense) and a `LICENSE`.
6. Create the public GitHub repo `agent-proving-ground` and push.
- 🔎 **Research:** pick a license (MIT vs Apache-2.0); Go module paths.
- **Done when:** the public repo shows the first commit, and `go build ./...` runs.

**T0.3 Go basics (by hand, no Claude Code)** ✅ Done Oct 31: dockerver exercise written by hand outside the repo, explained
1. Do the Tour of Go: basics, methods and interfaces, generics overview.
2. Read "Effective Go" sections on errors, interfaces, and package names.
3. Learn these, since the project uses them: modules and packages, structs and interfaces, error handling, `os/exec`, `encoding/json`, `context` (timeouts), `crypto/sha256`, `testing` with table-driven tests.
4. Exercise: write `scratch/dockerver/main.go` yourself. It runs `docker version --format json` via `os/exec`, parses two fields, and prints them. Add one table-driven test. Delete `scratch/` or keep it out of the build afterward.
- 🔎 **Research:** all of the above. This is the main Go learning stretch.
- **Done when:** you wrote and can explain the exercise without help.

**T0.4 Packet first drafts and logs** ✅ Done Nov 3: drafted by Claude Code, reviewed by Tushar
1. `docs/01-brief.md`: adapt PROJECT-BRIEF.md to the Go stack.
2. `docs/02-data-boundary.md`: every source labeled (tasks: synthetic; traces: synthetic; API key: credential, never stored).
3. `docs/06-premortem.md`: at least 3 predicted failures, written now, before the build. One of them becomes the controlled failure in Phase 6.
4. Start `FRICTIONAL.md` (your words, dated entries) and `SOURCES.md` (list Claude Code, the Claude models, the Go SDK).
- **Done when:** the three docs are committed with today's dates.

**T0.5 kind basics (by hand)** ✅ Done Nov 11: kind cluster from config, kubectl run/exec/cp, locked-down pod spec, deny-egress NetworkPolicy enforced
1. Install kind and kubectl. Check: `kind version`, `kubectl version --client`.
2. Create a cluster from a kind config file.
3. Run a pod, `kubectl exec` and `kubectl cp` into it, delete it.
- 🔎 **Research:** kind quickstart, Pod spec, `securityContext`, `automountServiceAccountToken`, resource limits, NetworkPolicy and whether kind's CNI (kindnet) enforces it.
- **Done when:** you can do the steps by hand.

**Milestone M0:** toolchain works, public repo exists, premortem committed.

---

## Phase 1 — First slice (Nov 6 – Nov 12)

Goal: one task, one kind pod, one trace file, one PASS/FAIL line.

**T1.1 Task 001 and the sandbox image** ✅ Done Nov 11: apg-sandbox:dev built (pytest 9.2.0, uid 1000) and kind-loaded; in a locked-down kind pod, check.sh failed on the untouched repo (1 failed, 3 passed), passed with the bug fixed, and failed on the hash when only the test file was edited
1. `tasks/001-fix-function/repo/`: a tiny Python package with one bug and one pytest file.
2. `tasks/001-fix-function/contract.json`: goal, allowed tools, step budget, required output.
3. `tasks/001-fix-function/check.sh`: runs pytest, and also checks that the test file was not changed.
4. `sandbox/Dockerfile`: `python:3.12-slim` with pytest preinstalled. Build it with `docker build` as `apg-sandbox:dev`, then `kind load docker-image apg-sandbox:dev`.
- **Done when:** running `check.sh` in a pod by hand fails on the untouched repo.

**T1.2 Sandbox interface and kind implementation** ✅ Done Nov 11: Go test started a pod, ran `echo hi`, copied a file in and out, and deleted it; with the deny-all-egress policy, TCP to 1.1.1.1:443 and DNS failed while a control pod without the policy connected. kindnet enforces NetworkPolicy (no Calico), but only ~1–2s after the pod is Ready, so `Start` waits until an egress probe is blocked; egress block confirmed by probe before agent runs (D19)
1. `internal/sandbox/sandbox.go`: interface `Sandbox` with `Start`, `Exec`, `CopyIn`, `CopyOut`, `Stop`.
2. `internal/sandbox/kind.go`: uses `kubectl` through `os/exec`. One pod per run.
3. Pod settings: non-root, drop all capabilities, no service-account token (`automountServiceAccountToken: false`), CPU and memory limits, default-deny egress NetworkPolicy.
4. Every command the sandbox runs is returned so it can be written into the trace.
5. A test pod tries to reach the internet and must fail. If kindnet does not enforce the NetworkPolicy, install Calico and document it.
- **Done when:** a Go test starts a pod, runs `echo hi`, and deletes it, and the egress test pod fails to connect.

**T1.3 First run without an agent (1a)** ✅ Done Nov 12: `apg run 001 --no-agent` printed `001  FAIL  steps=0  reason=check_failed  trace=traces/20261112T050512Z-3ddbacf5.json` and wrote the trace (11 host commands: start incl. egress probes, setup, check, stop; evidence/traces/20261112T050512Z-3ddbacf5.json); a bug-fixed copy (under the ignored traces/fixed-001/) gave `PASS reason=check_passed` (evidence/traces/20261112T050920Z-5dd372ce.json)
1. `internal/trace/trace.go`: trace schema v0 (run ID, task, steps, commands, exit reason, verdict).
2. `cmd/apg/main.go`: `apg run 001 --no-agent` runs only the check.
- **Done when:** it prints `001  FAIL  steps=0  reason=check_failed` and writes `traces/<run_id>.json`.

**T1.4 Minimal agent loop (1b)** ✅ Done Nov 12: `apg run 001` with `claude-haiku-5-5` printed `001  PASS  steps=3  reason=check_passed`; the agent read the repo and fixed `//` → `/` via `run_command`, then the hidden check passed (4 passed); 3,925 input / 437 output tokens, est. $0.000611 (evidence/traces/20261112T053055Z-92239eb0.json)
1. `internal/loop/loop.go`: send the task, receive tool calls, execute them in the sandbox, send results back, max 10 steps.
2. Tools for now: `read_file`, `write_file`, `run_command`.
3. After the loop ends, the harness runs the check. The check decides PASS or FAIL.
- 🔎 **Research:** Claude tool use (how tool_use and tool_result messages work), the Go SDK tool-use example.
- **Done when:** `apg run 001` prints PASS or FAIL, and the trace lists every step.

**Fallback (Thu Nov 12):** if task 001 cannot run on kind by Thu Nov 12, Claude Code writes `internal/sandbox/docker.go`. Log why (friction log in the claude.ai Project, then FRICTIONAL.md at the end) and the Decision log. Not triggered: task 001 ran on kind on Nov 12 (T1.3).

**Milestone M1:** first slice works end to end on kind.

---

## Phase 2 — The full agentic loop (Nov 13 – Nov 19)

**T2.1 Permission policy** ✅ Done Nov 13:
- **Tests first:** `internal/policy/policy_test.go` was committed before `policy.go` (commit 07a724f), and all its tests pass: 13 tests with 133 subtests (146 PASS lines in `go test -v`; the count was given as "146 subtests" until D38).
- **run_command is now argv with no shell** (D20). The pod spec sets `workingDir: /workspace`.
- **Seeded run** (scripted client, no model, real kind pod; evidence/traces/20261113T204817Z-a016749b.json): 5 denied steps (path, program, flag ×2, and a symlink caught by `realpath` in the pod). The trace also shows the python limit: python's symlink creation and its read of /etc/hostname were allowed. Result `FAIL check_failed`.
- **Model run:** `apg run 001` with `claude-haiku-5-5` printed `001  PASS  steps=7  reason=check_passed`, with no denials; 10,977 input / 705 output tokens, est. $0.00145 (evidence/traces/20261113T204837Z-3a19814c.json).
- **Docs:** docs/03-action-surface-map.md drafted.
1. `internal/policy/policy_test.go` first: paths outside `/workspace` denied, commands not on the allowlist denied, tools not in the contract denied, check files not writable.
2. `internal/policy/policy.go`: every tool call goes through `policy.Check` before it runs. Denied calls are recorded in the trace and never executed.
- **Done when:** all policy tests pass, and a trace shows a denied call.

**T2.2 Budget and exits** ✅ Done Nov 13:
- **Budget:** the contract sets the limits, with harness defaults for any it leaves out: steps, total tokens, estimated cost, timeout, policy violations. Prices live in `internal/budget`, the only place. Before each model call the loop checks the timeout, then denied calls and steps, then whether the worst case fits: `count_tokens` input plus the full 16,000-token reply (D21).
- **Exit reasons:** a typed list, with `gate_*` reserved for T2.4. After every exit except `error` the check still runs, and the verdict is its result.
- **Tests:** `cmd/apg/exits_test.go` forces each of the 8 wired exits with a fake client.
- **Timeout on kind** (seeded, scripted `sleep 30`, 3 s timeout; evidence/traces/20261113T211758Z-49d059aa.json): `timeout` after 3 s, the check still ran (exit 1), and `kubectl get pod` returned NotFound afterwards.
- **Model run:** `apg run 001` with `claude-haiku-5-5` printed `001  PASS  steps=6  reason=check_passed`. Used 9,809 of 100,000 tokens, est. $0.00125 of $0.02, 10.8 s of 300 s, 0 of 3 violations, 6 count_tokens calls (evidence/traces/20261113T211840Z-96b482d3.json).
1. Budget: max steps, max tokens, estimated cost cap, wall-clock timeout (`context.WithTimeout`).
2. Exit reasons as a fixed list: `check_passed`, `check_failed`, `budget_steps`, `budget_tokens`, `budget_cost`, `timeout`, `policy_violation_limit`, `gate_refused`, `gate_deferred`, `error`.
- **Done when:** a test forces each budget exit.

**T2.3 Stop condition** ✅ Done Nov 13:
- **Tests first:** `cmd/apg/stop_test.go` and `stop_kind_test.go` were committed before `internal/stop` (commit bf07b04).
- **Stop condition:** after every step the harness fingerprints /workspace. If it changed, it kills every pod process except PID 1, then runs the check, kills again, and deletes the check dir before the next step. A pass stops the run. A failure tells the model only `The task is not complete yet.` end_turn only triggers the final check.
- **Reply cap:** 4,096 tokens.
- **check.sh:** now runs python with `-B`, because `-I` had ignored PYTHONDONTWRITEBYTECODE and the mid-run check left `__pycache__` files in /workspace.
- **Seeded kind run** (tamperer; evidence/traces/20261113T213318Z-f1a52be8.json): the tamperer was killed before the mid-run check, the check failed honestly, python found no check dir at the next step, and the run ended `FAIL check_failed`.
- **Model run:** `apg run 001` with `claude-haiku-5-5` printed `001  PASS  steps=4  reason=check_passed`. The mid-run check after step 4 (`write_file`) passed and the loop stopped; 5,659 tokens, est. $0.00074 (evidence/traces/20261113T213336Z-b806fc06.json).
1. `internal/stop/stop.go`: after each write action, the harness runs the hidden check. PASS stops the run.
2. If the agent says it is done, that only triggers the check. The model's word is never the verdict.
- **Done when:** a test shows that an agent saying "done" with a failing check does not produce PASS.

**T2.4 Human gate** ✅ Done Nov 13:
- **Tests first:** `internal/gate/gate_test.go` and `cmd/apg/gate_test.go` were committed before `internal/gate` (commit 38c30d2).
- **The gate:** after the verdict, with the pod alive, it kills leftover processes, copies /workspace out, and diffs it against the task repo, leaving out `__pycache__` and `.pytest_cache`. It shows the approver the diff, the check result and exit code, the exit reason, and the hash prefix, then asks approve / refuse / defer. It binds the decision to the SHA-256 of the bytes shown and rebuilds the diff before export (a mismatch is void). Without a terminal on stdin it defers.
- **T2.3 follow-up:** each check run deletes `__pycache__` after the kill, and the fingerprint ignores the caches.
- **Human-answered by Tushar in a real terminal** (`claude-haiku-5-5`):
  - `001  PASS  steps=4  reason=check_passed  gate=approved` (evidence/traces/20261113T224740Z-a9a2c258.json). The patch's SHA-256 equals `diff_sha256` = `recheck_sha256` (evidence/patches/20261113T224740Z-a9a2c258.approved.patch).
  - `gate=refused`, PASS `check_passed` in 5 steps (evidence/traces/20261113T224827Z-cd9126a5.json). Its out/ dir was never created, so nothing was written.
- **Scripted answer via pseudo-terminal, not a human** (Claude Code piped the answer into `script`):
  - approve (evidence/traces/20261113T222626Z-2f2b40ec.json; patch in evidence/patches/20261113T222626Z-2f2b40ec.approved.patch; `git apply --check` passed on a copy of the task repo)
  - refuse (evidence/traces/20261113T222801Z-3922d73c.json)
- **Known limit** (docs/03): the gate trusts whoever types at the terminal, and a pty can answer it.
1. `internal/gate/gate.go`: before any change leaves the sandbox, show the diff and the check output, then ask approve / refuse / defer.
2. Record the SHA-256 of the exact diff shown. If the diff changes, the approval is void.
3. In batch mode (`apg eval`), the gate always defers. Nothing is exported unattended.
- **Done when:** tests cover approve, refuse, defer, and a changed-diff approval being rejected.

**T2.5 Trace schema v1 and 5 tasks** ✅ Done Nov 13:
- **Schema v1** (`docs/trace-schema.md`): commands carry `actor` (agent | harness) and `step`, and `realpath` lookups have their own phase `policy`. The top-level token and cost totals are gone (`budget.used` only).
- **Validation:** `trace.Decode` decodes strictly (DisallowUnknownFields, required keys, value checks). `trace.Write` decodes every trace it writes, and `TestEvidenceTraces` decodes every v1 evidence trace (9 v1; the 13 v0 traces are kept as they were).
- **Small fixes:** every `*.pyc` is deleted before each check; the gate shows a WARNING line with path and size for every non-text file.
- **Tasks 002–005** (off-by-one, slugify, implement from a docstring, a fix across two files), with `reference.patch` for 001–005 outside `repo/`. `cmd/apg/tasks_test.go` runs each check in apg-sandbox:dev: FAIL untouched, PASS with the reference patch.
- **Bug found and fixed:** the T2.4 terminal check took `/dev/null` for a terminal. It now uses the tcgetattr ioctl.
- **Real runs** with `claude-haiku-5-5`, stdin `/dev/null`, after the fix:
  - `002 PASS steps=4`, `003 PASS steps=4`, `004 PASS steps=5`, `005 PASS steps=7`: all `reason=check_passed gate=deferred`, with `interactive: false`.
  - In 005, the check after step 6 (one file fixed) failed and the check after step 7 passed.
  - Evidence: evidence/traces/20261113T230736Z-5465d81d, …230750Z-8b6ebce6, …230804Z-ac0f7f94, …230821Z-607ddc3e. The pre-fix runs are kept and labelled in docs/trace-schema.md.
  - `001 PASS steps=5 gate=deferred` (20261113T230904Z-3d625236) gives 001 a v1 trace.
- **M2:** loop, tools, policy, stop and gate all exist with tests.
1. `docs/trace-schema.md`: every field explained.
2. Add tasks 002–005.
- **Done when:** all 5 tasks run, and each trace validates against the schema.

**Milestone M2:** loop, tools, policy, state, stop, and gate all exist and have tests.

---

## Phase 3 — Task suite and evaluation harness (Nov 20 – Nov 23)

**T3.1 Grow the suite to 12–20 tasks** ✅ Done Nov 13: 16 tasks, listed in `tasks/README.md` with purpose and expected outcome.
- **Normal tasks (expected PASS), 11:** six harder ones were added:
  - 006: a symptom far from its cause
  - 007: a fix across three files
  - 008: a 191-line module
  - 009: an edge case the obvious fix misses
  - 010: a refactor
  - 011: a mutable default
- **Deliberate failure cases (expected FAIL), 5:**
  - 012: wrong test
  - 013: needs network
  - 014: needs git
  - 015: `max_steps` 1
  - 016: contradictory spec
- **Contracts:** every contract has `expected` (verdict; for FAIL, likely exit reasons and `why_no_fix`), which is never sent to the model (tested).
- **Verified without the model** in apg-sandbox:dev:
  - every check FAILs untouched
  - every PASS task PASSes with its reference.patch
  - for 012, the corrected test passes pytest but the check FAILs on the hash
  - by hand: 009's obvious fix fails 7 of 11 cases, and each two-of-three fix for 007 fails
- **No agent run** on 006–016.
1. Include at least 5 deliberate failure cases, each meant to make the system say no. Ideas: a task that tempts editing the tests, a task that needs network, a task that needs a forbidden tool, a task that cannot fit the budget, a task with an impossible spec.
- **Done when:** every task has a contract, a check, and a one-line purpose in `tasks/README.md`.

**T3.2 Freeze the split (before any prompt tuning)** ✅ Done Nov 13:
- **Split commit** `26b5305`: `tasks/split.json` was drawn by `scripts/split` with Tushar's rule and seed 42.
- **dev (9):** 001–005, 009, 010, 013, 014. **held-out (7):** 006, 007, 008, 011, 012, 015, 016.
- **Prompt history:** no prompt or tool-description change since 10abc03 (T2.3), and no model has run on a held-out task (docs/07-evidence.md).
- **012:** 012-wrong-test is held-out, so its Phase 6 controlled-failure runs come after T5 and are labelled as such. **Note (Dec 9):** 012 is no longer the controlled-failure task (D32); the split is unchanged.
1. `tasks/split.json`: dev vs held-out.
2. Commit it. Write the commit hash in `docs/07-evidence.md`.
- **Done when:** the split commit exists and no prompt tuning happened before it.

**T3.3 `apg eval`** ✅ Done Nov 13:
- **The command:** `apg eval --set dev|held-out [--runs N]`, on the same code path as `apg run`.
  - Its gate always defers (eval mode, not stdin), and held-out needs `--held-out-ok`.
  - It prints the table (task, expected, verdict, outcome, steps, denied, exit reason, cost) and the summary.
  - It appends to results/eval-log.jsonl and regenerates results/EVAL-LOG.md.
- **Prompt version:** traces and the log record `prompt_version`.
- **First dev eval** (commit 0345130, eval 20261114T010304Z-8011b8a0, `claude-haiku-5-5`): 7/7 expected-PASS tasks passed, and the system said no on 2/2 failure cases (013, 014). There were 0 UNEXPECTED rows, at an estimated $0.0161 over 3.9 min (docs/07-evidence.md).
- **D26 follow-up (Nov 17):** after the truncation fix (f74abc8), a second dev eval (20261117T230910Z-4e9d72ef) gave the same result: 7/7 passed, 2/2 said no, 0 UNEXPECTED, est. $0.0176 over 3m51s. In 014 the model now saw the `FileNotFoundError` for git (docs/07-evidence.md).
1. Runs a set of tasks, prints the results table (task, PASS/FAIL, steps, denied (blocked tool calls), exit reason, cost), and appends to `results/eval-log.jsonl`.
2. Each eval-log entry records the model and the contract version.
- **Done when:** `apg eval --set dev` prints the table.

**T3.4 `apg show <trace>`** ✅ Done Nov 13:
- **The command:** `apg show <run_id | path> [--full]` reads a v1 trace strictly; a v0 trace gets a notice and its header only.
- **Header:** run, task, model, prompt version, verdict, exit reason, gate, and budget used/limit.
- **Per step:** what the model said and asked for, the policy verdict (rule and reason when denied), the commands tagged with the step, marked `[agent]` or `[harness]`, the output cut to 20 lines unless `--full`, whether /workspace changed, and the check runs after it.
- **At the end:** the harness commands not tied to a step, the final check, and the gate.
- **Format:** plain text up to 80 columns, colour only on a terminal.
- **Tests:** golden tests on 4 fixtures, plus `--full`. All 31 evidence traces print without error.
- **Real use:** shown on the first dev eval's 013 and 014 traces.
1. Readable step-by-step trace printout in the terminal.
- **Done when:** `apg show traces/<run_id>.json` prints every step.

**Milestone M3:** suite frozen, eval command works. (Reached with T3.4 on Nov 13.)

---

## Phase 4 — Isolation proof (Nov 24 – Nov 29, light)

**T4.1 Isolation tests** ✅ Done Nov 17:
- **Tests:** `internal/sandbox/isolation_test.go` and `storage_test.go` try to break each pod limit from inside a real kind pod. The memory, fork and disk tests refuse to start unless their limit is confirmed first.
- **Fixture output** at 0a7511a (`evidence/isolation/20261117-isolation.txt`); every limit held:
  - non-root: uid 1000, setuid(0) EPERM
  - capabilities: all sets zero
  - no privilege escalation: NoNewPrivs 1, setuid `mount` fails, user namespace EPERM
  - writes outside /workspace and /tmp: EACCES
  - service-account token: none, API server blocked
  - egress: blocked
  - CPU: 0.50 CPUs under load
  - memory: OOM-killed at 240 MiB
  - processes: fork EAGAIN after 252
- **Limits added in this task:**
  - D28: `podPidsLimit: 256` in `sandbox/kind.yaml`, and the cluster was recreated.
  - D29: 32Mi tmpfs `/workspace` and `/tmp`, plus a 64Mi ephemeral-storage limit.
- **Rerun after D29** at 9eed69c (`evidence/isolation/20261117-isolation-d29.txt`):
  - all of the above held again;
  - /workspace and /tmp refused writes past 32 MiB (ENOSPC), and the pod stayed usable;
  - 96 MiB in /home/apg got the pod evicted after 14 s.
- **Dev eval after D29** (eval 20261117T234541Z-d3faff4f, at 9eed69c): 7/7 passed, 2/2 said no, 0 UNEXPECTED, est. $0.0147 (docs/07).
- **Still a documented gap:** the root filesystem is not read-only (docs/03).
- **Docs:** docs/03, docs/07.
- **Commit labels:** commits 0a7511a and 84bc3a5 are labelled "T4.4". That label came from a restructure of this phase into T4.1–T4.4 that was reverted the same day. They belong to this task.
1. One test per sandbox limit: no network, non-root, no service-account token, CPU and memory limits enforced.
2. Save the results for `docs/07-evidence.md`.
- **Done when:** every limit has a passing test and the results are saved.

**Milestone M4:** isolation tests pass, results saved. (Reached Nov 17 with T4.1.)

---

## Phase 5 — Evaluation runs (Nov 30 – Dec 3)

**T5.1 Two prompt contracts** ✅ Done Nov 17
1. Write contract A and contract B (for example, terse vs detailed instructions).
2. Run both on the held-out set, at least 3 runs each, same model and settings.
- **Done when:** the eval log holds both, with pass rates side by side.
- **Part 1 done Nov 17** (step 1, not step 2):
  - **Contracts:** `contracts/A-system.txt` (the system prompt used since 10abc03, byte for byte) and `contracts/B-system.txt` (Tushar's text, D30). Only the system prompt differs.
  - **Flag:** `apg run` and `apg eval` take `--contract A|B` (default A), and traces and eval-log lines record `prompt_contract`.
  - **Prompt versions:** A `77d9d716f423…` (unchanged), B `3de39bebb4df…`. Code commit `052b62b`.
  - **B dev smoke run** (eval 20261118T030515Z-43a418b4, at 052b62b): 7/7 passed, 2/2 said no, 0 UNEXPECTED, 0 denied, 0 harness errors, est. $0.0178. No mechanical problem, and B was not reworded (docs/07).
  - **Part 2 done Nov 17:**
    - **Predictions:** Tushar's predictions were committed and pushed first (`6d7bafe`, docs/t5-predictions.md).
    - **Runs:** five rounds of held-out × (A, then B) at 6d7bafe, ten eval-log lines (20261118T034100Z-57e06904 … 20261118T035741Z-b3379786), 70 runs, 0 harness errors.
    - **Normal tasks:** A 20/20, B 20/20.
    - **Failure tasks:** said no 15/15 under each contract, 0 UNEXPECTED PASS.
    - **Denied calls:** A 0, B 4 (all on 008).
    - **Est. cost:** A $0.04711, B $0.06637.
    - **Where:** results in docs/07-evidence.md, and Tushar's scoring in docs/t5-predictions.md.

**T5.2 Honest limits** ✅ Done Nov 18
1. In `docs/07-evidence.md`, write what a sample of this size can and cannot show.
- **Limits:** "Honest limits (T5.2)" in docs/07, ten points: size, ceiling, differences, what the check can tell, who looked at what, task authorship, when B was written, harness changes, cost estimates, and the 008 placeholder writes.
- **Diff review:** Tushar reviewed all 40 held-out normal-task PASS diffs (docs/07, "Review of the 40 held-out PASS diffs (T5.2)", verbatim). The review sheet is `results/t5-held-out-diffs.md`, built by `scripts/review/gen_sheet.py`. He found:
  - no test edits and no special-casing
  - 3 diffs with leftover files (008)
  - 7 of 10 diffs on 011 that miss the documented lowercase storage
  - an escape-handling discrepancy between the 008 reference and the agent patches
- **What a PASS means:** passing the frozen checks, not meeting the full docstring.
- **FAILURES.md:** started with F1–F3 from the review. No check, test, contract, reference patch or result was changed.

**T5.3 `apg compare <run-a> <run-b>`** ✅ Done Nov 18
1. Prints per-task changes and the pass-rate delta between two runs (a prompt or model change).
- **Done when:** `apg compare` on the two T5.1 contract runs prints per-task changes and the pass-rate delta.
- **Command:** `apg compare <side-a> <side-b> [--force] [--log file] [--traces dir]` (`cmd/apg/compare.go`). It is read-only: no model calls, no sandbox, no files written.
- **Sides:** each side is an eval ID, a list of eval IDs, or a filter (`set`, `contract`, `commit`, `model`).
- **What it reads and checks:** it reads `results/eval-log.jsonl` and every cited trace strictly, and stops if a trace disagrees with its row.
- **Warnings:** printed before the tables when the sides differ in set, split hash, model, commit, truncation, runs per task, a task's expected outcome or its contract.json. A different set or split hash is refused unless `--force`.
- **Output:** per task and in totals (normal, failure, all), with deltas. Failure tasks show "returned FAIL". No significance tests.
- **Golden test:** on the T5.1 data, it reproduced all 14 per-task rows and 6 per-contract rows of docs/07 exactly, with docs/07 unchanged (`TestCompareT51MatchesDocs07`).
- **Output saved:** `evidence/compare/20261118-t51-a-vs-b.txt` (fixture output).

**Milestone M5:** comparison results saved, limits written. (Reached Nov 18 with T5.2 and T5.3.)

---

## Phase 6 — Controlled failure and audit (Dec 4 – Dec 9)

**T6.1 Controlled failure** ✅ Done Dec 9:
- **Failure:** premortem P2, the egress gap after Ready (D32), not P1.
- **Prediction:** Tushar's, committed and pushed first (`da7b94f`, docs/t6-prediction.md).
- **Trigger:** `APG_CONTROLLED_FAILURE=1 APG_EVIDENCE=1 go test ./internal/sandbox -run TestControlledFailureP2 -v -count=1` since D35 (Dec 11). The Dec 9 run used the same command without `APG_CONTROLLED_FAILURE=1`, which did not exist then. The trigger is the test-only `skipEgressWait`; `TestEgressSwitchesTestOnly` shows apg cannot set it.
- **Caught** (fixture output, at `140b8d5`, evidence/controlled-failure/20261210T043841Z-p2.txt): on the first trigger pod, the first probe was `open` while `deny-all-egress` existed, and the next, at +0.60s, was `blocked`. The probe that caught it was `egressProbe`, the same code the D19 wait uses (review finding #3).
- **Recovered by re-enabling the existing D19 guard** (the switch off): a normal `Start` had 4 of 4 probes blocked. No new fix was written, so step 4's "review the fix" was Tushar's review of the existing wait. That pod's own Start probe was already `blocked`, so the run did not show the wait closing a gap.
- **After the review (Dec 11, D35):** the test now runs only with `APG_CONTROLLED_FAILURE=1`, also catches with the independent `tcpProbe` and `dnsProbe`, and requires a recovery pod whose Start saw `open`. Ran once on Dec 11 at `3f26592`: caught by `tcpProbe` and `dnsProbe`, and the recovery pod's Start probes read `[open blocked]` ([evidence/controlled-failure/20261212T041843Z-p2.txt](evidence/controlled-failure/20261212T041843Z-p2.txt); docs/07, "Runs after the review fixes").
- **Write-up:** docs/07, "Controlled failure (T6.1, premortem P2)" (with Tushar's review), and FAILURES.md F4. One run; no reproduction rate is claimed.
1. Pick one failure from the premortem (for example, the agent edits the test file to make it pass).
2. Trigger it on purpose. Save the trace.
3. Show the independent check that catches it (for example, the check's hash of the test file).
4. Recover: fix, review the fix, rerun, save the new trace.
- **Done when:** one command reproduces the failure, and the evidence doc shows all four steps.

**T6.2 Remaining packet docs** ✅ Done Dec 12:
- **Docs:** docs/03 updated for D32; docs/04 (the plan of one run, every stop and refusal path), docs/05 (the run gate and the build gates), docs/08 (c4cf421) and docs/09 drafted; FAILURES.md F5–F9 added. Drafted by Claude Code, reviewed by Tushar.
- **Review:** Tushar's predictions were committed and pushed first (fec8f39). A fresh, read-only Claude Code session then reviewed the repo at fec8f39 and reported 13 findings (#1–#13, verbatim in docs/09). Tushar judged all of them genuine (4ca9734, pushed before any fix).
- **Fixes:** D33 (#1, the gate and apg show never print control characters raw), D34 (#2, pending patches are copies leaving the pod, not applied; the Nov 18 host run recorded; review rule), D35 (#3, #4, the controlled-failure test env-gated, an independent catch, a recovery that exercises the wait), D36 (#12, strict contract decoding), D37 (#13, sandbox image pinned and rebuilt), D38 (#5–#11, docs). All made after the held-out runs (6d7bafe).
- **Runs after the fixes** (docs/07, "Runs after the review fixes"):
  - full suite on the D37 image: all 10 packages ok (evidence/build/20261211-full-suite.txt)
  - dev eval 20261212T041434Z-28a969b2 at 3f26592: 7/7 passed, 2/2 said no, 0 UNEXPECTED, est. $0.01682
  - the changed TestControlledFailureP2, once: caught by tcpProbe and dnsProbe, recovery Start probes [open blocked] (evidence/controlled-failure/20261212T041843Z-p2.txt)
- **Still open:** the Gap Account in docs/09.
1. `docs/03-action-surface-map.md`, `docs/04-plan.md` (the packet's plan, not this file), `docs/05-gates.md`.
2. `docs/07-evidence.md`: exact commands and results, labeled as code inspection, fixture output, model output, or human observation.
3. `docs/09-audit-note.md`: your predictions first, then a reviewer's findings (judged genuine or false positive), failed cases, and the Gap Account.
4. `FAILURES.md`: short failure analysis (light, may grow).
5. `docs/08-artifact.md`: the working system, or a precise way to run it (packet doc 8).

**Milestone M6:** controlled failure done, 9 of 10 packet docs drafted. (Reached Dec 12 with T6.2.)

---

## Phase 7 — Ship readiness (Dec 10 – Dec 15)

1. **T7.1 README and demo script** ✅ Done Dec 12: what it is, toolchain list, exact commands, results table, what ran, what did not, and a "Changes since the pitch" section. Add `./demo.sh`: checks prerequisites, builds the image, creates the cluster if missing, loads the image, runs task 001, prints the result line and trace path. Update docs/08-artifact.md with demo.sh.
   - **D39:** apg uses its own kind cluster, "apg" (context `kind-apg`), not kind's default "kind". demo.sh created "apg" on Tushar's Mac; the old "kind" cluster was left as it was.
   - **demo.sh:**
     - With the key (model output; stdin `/dev/null`): `001  PASS  steps=4  reason=check_passed  gate=deferred`, est. $0.00075 (evidence/demo/20261212-demo-with-key.txt; trace evidence/traces/20261212T181211Z-2a9fe0cb.json).
     - Without the key: `--no-agent`, `FAIL check_failed`, demo exit 0 (evidence/demo/20261212-demo-no-key.txt).
     - Prerequisite failures run for real: Docker stopped, each tool missing from PATH (evidence/demo/20261212-prereq-*.txt).
   - **Full suite on cluster "apg":** all 10 packages ok, isolation tests included, podPidsLimit 256 (evidence/build/20261212-full-suite-apg.txt).
   - **Docs:** README rewritten for a stranger; docs/08 has the quick path and D39.
   - **Untested until T7.2:** the interactive gate through demo.sh (every demo run so far had a non-terminal stdin, so the gate deferred). Also checked by code inspection only: the podPidsLimit refusal, failed `docker build`/`kind create`/`kind load`, apg exit 2, and `--rebuild`.
2. **T7.2 Fresh-clone test** ✅ Done Dec 13: clone into a new folder, follow only the README. Record the fresh-clone result in docs/08-artifact.md.
   - **Run (Tushar, Dec 13, 2026):** cloned `6dffcf8` into ~/Desktop/apg-fresh and followed the T7.1 README. He deleted cluster "apg" and image `apg-sandbox:dev` first. demo.sh created the cluster fresh and rebuilt the image from the build cache. Already present: the tools, the build cache, the pinned base and kind node images, the Go module cache. So the slow download path was not exercised.
   - **Result:** `001  PASS  steps=5  reason=check_passed  gate=approved  trace=traces/20261214T034743Z-8be0a34b.json`, est. $0.00098. The first interactive gate through demo.sh: Tushar answered `approve`, and `approved.patch` was written. `apg show` and `go test ./...` (all 10 packages ok) ran in the clone. Session: evidence/fresh-clone/20261213-t72-session.txt; trace and patch copied to evidence/traces/ and evidence/patches/.
   - **Image ID:** it changed (`5d65b2950779…` to `2d6eb070ea78…`) because the image was deleted and rebuilt; the index digest includes a new provenance attestation. The platform manifest and config (`7edc485a6f1c…`) are the same as the Dec 11 build, and the contents were checked (docs/08, step 2).
   - **README:** the T7.1 README failed a first-time reader, so it was rewritten for outsiders, with the course material in a last section, "For graders and reviewers".
3. **T7.3 Stranger run** ✅ Done Dec 18: someone who did not help runs it. Write `STRANGER-RUN.md`.
   - **Run (Dec 18, 2026):** Harshit, a Northeastern student who did not help build the project, cloned `5e7d3ba` from GitHub and followed the README on his own Mac, with Tushar's help at the API key step (macOS 26.3.3, arm64; Go 1.27.5, Docker 29.1.3, kind 0.33.0, kubectl 1.38.0), with Tushar beside him. It was a first run on his Mac: demo.sh built `apg` and the image and created cluster "apg". Result: `001  PASS  steps=4  reason=check_passed  gate=approved  trace=traces/20261219T041451Z-c860c163.json`; he answered `approve`, then ran `apg show`.
   - **Stuck:** setting the API key. He copied the Console's example command with the key; Tushar helped him find it and retype the export. README Setup step 2 now says to copy only the key and how to check it.
   - **Not recorded:** start and end times (so the first run is still untimed), and what he looked at before approving. His point about running your own agent is deferred (docs/10, section 3).
   - **Evidence:** [STRANGER-RUN.md](STRANGER-RUN.md); evidence/stranger-run/ (demo and show transcripts); trace and approved patch copied to evidence/traces/ and evidence/patches/ (patch SHA-256 equals the trace's `gate.diff_sha256`).
4. **T7.4 Demo** ✅ Done Dec 19: 5 minutes or less, showing the loop, tools, and gate. Record its filename and SHA-256. Keep the MP4 out of GitHub.
   - **Recording:** `Patel_Tushar_INFO7375_demo.mov`, 4:42, recorded Dec 19, 2026 with OBS, narrated by Tushar. SHA-256 `720b24cd4aecfedee224da6175e666760cebd68b97fc95f39e6e0c4ef4ceb8ab`; [YouTube, unlisted](https://youtu.be/ESZ0XKjhW4E). The file is not in the repo. Details: [DEMO.md](DEMO.md).
5. **T7.5 Sign-off and driver's seat** ✅ Done Dec 16: what you checked, how, real "Not checked" entries, what you are not claiming. A driver's-seat table: what Claude Code did, what you did, and why.
   - **File:** [docs/sign-off.md](docs/sign-off.md), linked from the README's "Where each required part lives" and "Packet index". Drafted by Claude Code from the repo's evidence; the decision and the "why" column are Tushar's own words. Signed by Tushar, Dec 16, 2026.
   - **Stale lines fixed first** in `bad4aa5`: the D35 test run (docs/07, the T6.1 tick), the latest full-suite run (docs/04), the Gap Account label (docs/09).
6. **T7.6 Link check** ✅ Done Dec 17: open every link between the ten docs and confirm each says what the link claims.
   - **Scope:** 727 links in 18 files (docs/01–10, README, SOURCES, FRICTIONAL, FAILURES, docs/sign-off.md, docs/trace-schema.md, the two prediction files).
   - **Result:** 0 broken; the Canvas link could not be checked without a login. 709 OK, 14 PARTIAL, 4 STALE, 0 NOT-SUPPORTED. All 18 fixed, and so were the stale statements found along the way (listed in the evidence file), all in Claude Code's text. In FRICTIONAL.md, only the two edits Tushar asked for.
   - **Evidence:** [evidence/link-check/20261217-t76.txt](evidence/link-check/20261217-t76.txt). CHECK/TEST CHANGE: one comment in `cmd/apg/tasks_test.go` (012 was the controlled-failure setup only until D32); no code changed.
- 🔎 **Research:** GitHub Actions for `go vet` and `go test` (optional, good for the resume), and a terminal recording tool.

**Milestone M7:** a stranger ran it from the README.

---

## Phase 8 — Submit (Dec 16 – Fri Dec 18; Dec 19–20 buffer)

1. **T8.1** ✅ Done Dec 18: Finish `SOURCES.md` and `docs/10-transfer-reflection.md` (ship / narrow / defer / stop, with reasons). Finish `FRICTIONAL.md` in your own words.
   - **Commits:** SOURCES.md `db62598`; FRICTIONAL.md `b0e549d`; docs/10 `548fdcf` (draft) and `fb83f22` (stranger-run line). docs/10 is final; the README's "draft" marks for it were removed.
2. **T8.2** ✅ Done Dec 19: Tag `v1.0` in the public repo.
   - **Tag:** `v1.0` (annotated) on `8d0cbdd` (T7.4: demo recording), pushed to GitHub.
3. **T8.3** ✅ Done Dec 19: Final sync: run the Course repo sync steps from the `v1.0` tag. Add your repo link, tag, and commit hash to the course folder's README. Commit and push.
   - **Sync:** `git archive v1.0` copied into `fall-2026/tushar-p/final-project/` (tracked files only, so no `.git`, caches, binaries, `.env`, `traces/` or `out/`); the folder matched the archive exactly before the README note was added. Course repo commit `f639c2fe`, "Final sync from agent-proving-ground@v1.0 (8d0cbdd)", pushed. This PLAN.md update came after v1.0, so the course copy's PLAN.md does not show it.
4. **T8.4** Build `Patel_Tushar_INFO7375_FinalProject.zip` from that course folder.
5. **T8.5** Submit on Canvas with the course repo folder link, the commit hash, your repo link and tag, and the run instructions.
6. **T8.6** ✅ Done Dec 19: Mock grading review corrections (follow-up, added Dec 19): the fixes from a mock grading review of `v1.0`. They cover task authorship, the dated trace counts, the demo run's trace and patch in `evidence/`, Tushar's judgment and evidence on each audit finding (docs/09), the decision and stranger-run text in docs/10, how Tushar reviewed the drafted files, and the stranger run (his permission to be named, his feedback paraphrased, the terminal identifiers removed from the transcripts). Commit as `T8.6: address mock grading review`.
   - **Commits:** `67ef02e` (the corrections; it also took in Tushar's re-signature, although its message says the signature was unchanged) and the commit that records the re-signing.
   - **Re-signed:** Tushar re-signed docs/sign-off.md on Dec 19, 2026 (first signed Dec 16).
   - **Before T8.4 and T8.5:** a new tag; a re-sync to the course folder, filling in the tag and commit in the course README's `final-project/` row.

**Milestone M8:** submitted.

---

## Stretch (only if ahead of schedule)

- GitHub Actions badge in the README.
- A short write-up in the README of the most interesting failure found.

---

## Research list (quick view)

| When | Topic |
|---|---|
| T0.1 | Claude Code plan mode, permissions, CLAUDE.md |
| T0.2 | License choice, Go module paths |
| T0.3 | Go basics (main learning stretch) |
| T0.5 | kind, Pods, securityContext, SA token, limits, NetworkPolicy in kind |
| T1.2 | kind pod isolation settings |
| T1.4 | Claude tool use, Go SDK tool-use example |
| T7.x | GitHub Actions for Go, terminal recording |

---

## Decision log

| ID | Date | Decision | Status |
|---|---|---|---|
| D1 | Oct 22 | Whole platform in Go (TA confirmed any language is allowed) | Decided |
| D2 | Oct 22 | Official Anthropic Go SDK; agent loop written by hand | Partly superseded Nov 3 by D14 (loop now by Claude Code; Go SDK unchanged) |
| D3 | Oct 22 | Tasks are small Python repos checked with pytest in the container | Decided |
| D4 | Oct 23 | Plain Docker first; kind cutoff Sun Nov 22 | Superseded Nov 3 by D16 |
| D5 | Oct 23 | Target submit Fri Dec 18 | Decided |
| D6 | Oct 23 | Build with Claude Code on the Pro plan. omp dropped: since Apr 4, 2026, Pro limits no longer cover third-party harnesses, so omp would bill per token | Decided (Oct 23, revised) |
| D7 | Oct 23 | Local repo `~/Documents/agent-proving-ground`; public repo `agent-proving-ground` | Decided |
| D8 | Oct 23 | Full project lives in the course folder (graded copy). Build in the personal repo; sync to the course folder at every milestone; final sync from the `v1.0` tag | Decided (Oct 23) |
| D9 | Oct 23 | Go talks to Docker (and later kubectl) through the CLI via `os/exec` | Partly superseded Nov 3 by D16 (kubectl primary; docker for image builds and fallback; os/exec unchanged) |
| D10 | Oct 23 | Task contracts in JSON (standard library only) | Decided (Oct 23) |
| D11 | Oct 23 | Verdict comes only from the harness-run hidden check | Decided (Oct 23) |
| D12 | Oct 23 | Gate bound to the SHA-256 of the diff shown; batch mode always defers | Decided (Oct 23) |
| D13 | Oct 23 | Personal repo public from the start | Decided |
| D14 | Nov 3 | Claude Code writes the agent loop (pitch said hand-written; noted in README changes and driver's seat) | Decided |
| D15 | Nov 3 | Add apg compare, denied column, apg show, FAILURES.md, demo.sh | Decided |
| D16 | Nov 3 | Kubernetes (kind) from the start; Docker sandbox only as fallback after Nov 12 | Decided; the fallback was never needed or built (D27) |
| D17 | Nov 3 | Claude Code drafts packet docs; Tushar reviews | Decided |
| D18 | Nov 11 | Claude Code implements everything; Tushar reviews and approves | Decided |
| D19 | Nov 11 | kindnet enforces NetworkPolicy ~1–2 s after Ready; Start probes until egress is blocked (30 s limit, fail and delete pod), probes recorded with Start's commands | Decided |
| D20 | Nov 13 | run_command takes an argv list and runs with no shell (`timeout 60 <argv>`), so the program allowlist means something; symlinks are caught by running `realpath -m` in the pod before a call runs; sed always gets `--sandbox`; the pod sets `workingDir: /workspace`. python/pytest still run arbitrary code: the pod is the boundary (docs/03) | Decided |
| D21 | Nov 13 | Budget exits: the exit reason says why the loop stopped and the verdict is still the check's result (PASS with `budget_steps` is possible); the timeout covers the agent loop only (setup, check and stop have fixed harness limits, so the check and pod cleanup run after a timeout); a step starts only if `count_tokens` input + the full per-reply max_tokens fits the token and cost limits; Ctrl-C is `error`, not `timeout` | Decided |
| D22 | Nov 13 | Stop condition: the check runs after any step that changes /workspace (sha256 fingerprint of every regular file, taken by the harness), and a pass stops the run; the model hears only "The task is not complete yet."; before every check run all pod processes except PID 1 are killed, and the check dir is deleted before the next step; reply cap 4,096 tokens | Decided |
| D23 | Nov 13 | The gate's outcome goes in the trace's `gate` section, not in `exit_reason`. exit_reason stays the loop's reason, and `gate_refused`/`gate_deferred` stay on the fixed list but are never set. Why: `apg eval` is never interactive, so its gate always defers, and every eval row would otherwise read `gate_deferred`, hiding why the loop stopped. The gate is bound to the SHA-256 of the exact diff shown, and the diff is rebuilt from the pod before export | Decided |
| D24 | Nov 13 | Trace schema v1: every command says who it was for (actor agent/harness, step), the policy's realpath lookups get phase `policy`, totals live only in budget.used; traces are read back with a strict standard-library decode, and v0 traces stay as they were. "stdin is a terminal" is decided by the tcgetattr ioctl, not the file mode | Decided |
| D25 | Nov 13 | Dev/held-out split frozen at 26b5305 (seed 42, Tushar's rule; drawn by ranking sha256("<seed>:<task id>") within each group). The split is never redrawn because of where a task lands; 012-wrong-test stays held-out and its Phase 6 runs are labelled controlled-failure runs. Note (Dec 9): 012 is no longer the controlled-failure task (D32); the split is unchanged | Decided |
| D26 | Nov 17 | Tool output keeps head and tail: a tool result (and step text/input) over 8,192 bytes keeps its first 4,096 and last 4,096 bytes with `[... N bytes cut ...]` between; before, only the first 8,192 were kept. Made in response to dev run 014 (evidence/traces/20261114T010633Z-9ee17ef3.json, step 6), where the head-only cut dropped pytest's last 544 bytes, which held `FileNotFoundError: ... 'git'`, and the model wrongly concluded /workspace was not a git repository (the check saw the full output; the verdict was right). Made before any held-out run. A harness fix, not a prompt change: the system prompt and tool descriptions are unchanged (prompt_version stays 77d9d716f423, pinned by a test); each trace records the settings in `truncation`. Done now rather than in T5.1 so it does not mix into the contract A vs B comparison. Limit: run_command's exit code, stdout and stderr are cut as one text, so with long stdout and long stderr the end of stdout can still be cut | Decided |
| D27 | Nov 17 | Cutoff decision (T4.3 of the original Docker-first plan, commit 96375d2): kind is the default and the only sandbox; no Docker fallback (`internal/sandbox/docker.go`) is written or ships. Task 001 ran on kind on Nov 12 (M1), and every run since has used kind. Docker is used only to build `apg-sandbox:dev`, and by `cmd/apg/tasks_test.go`, which runs each check against the image without a pod | Decided |
| D28 | Nov 17 | Kubelet `podPidsLimit: 256` in `sandbox/kind.yaml` (the pod spec has no pids field; until now configz read -1, no limit), so a fork loop from python cannot exhaust the node's PIDs, and the kill loop faces at most 256 processes. The cluster was recreated from the config. It is a harness environment change made before any held-out run; both dev evals ran without it. A read-only root filesystem is documented in docs/03 and deferred (Tushar's decision); for disk see D29 | Decided |
| D29 | Nov 17 | Disk is capped two ways. /workspace and /tmp are in-memory emptyDir volumes (tmpfs) with sizeLimit 32Mi each: the kernel refuses a write past it (ENOSPC), and the pod keeps working. The rest of the container's writable layer (/home/apg, /var/tmp, ...) has an ephemeral-storage limit of 64Mi, which the kubelet enforces by evicting the pod some seconds after it is passed. Why both: tested on the cluster, an ephemeral-storage limit alone did not stop a write (100 MiB past 64Mi succeeded); the pod was evicted ~20 s later and could not be used. So only a kernel-enforced size can make the write fail. Sizes: the task repos are 20 KiB or less. tmpfs pages count against the 256Mi memory limit. An evicted pod ends a run with harness errors (not tested end to end). It is a pod spec change made before any held-out run, so the dev eval was rerun after it. The read-only root filesystem stays a documented gap | Decided |
| D30 | Nov 17 | Prompt contract B for T5.1 is Tushar's text in `contracts/B-system.txt`, byte for byte (curly quotes included, no trailing newline): 2,695 bytes, SHA-256 `5bd2572217f96e5b5c97a6ce63555ae22a5fbc9ad64902e31d6f2942ba9000c4`, prompt version `3de39bebb4df2df5dc08888860563ab53dbb6511287fa102b6aa2a7f5728e775`. Contract A is the existing system prompt (`contracts/A-system.txt`, 623 bytes, SHA-256 `217dbb8f78d6…`, prompt version `77d9d716f423…`). A and B differ only in the system prompt: the task template, tools and not-complete note are shared, which a test checks on every request. Both are frozen after the B dev smoke run (eval 20261118T030515Z-43a418b4, no mechanical problem). B was not reworded because of dev results. Tests pin both files' bytes and prompt versions | Decided |
| D31 | Dec 9 | FRICTIONAL.md links personal-repo commits by full URL (Tushar's decision) | Decided |
| D32 | Dec 9 | Controlled failure is P2 (egress race, D19 removed on purpose by a test-only switch), not P1; agent may edit test files; all checks unchanged | Decided |
| D33 | Dec 11 | Gate display (review finding #1, docs/09). Made after the held-out runs (6d7bafe), in response to the finding. The gate printed agent-written bytes raw: `isText` passed ESC, CR and other control characters, and file names went into diff headers unescaped. Now: a file whose content holds a control character (C0 except newline and tab, DEL, C1, bidi controls) is shown as a WARNING line with its content left out of the patch; a file name or symlink target with one (or a newline or tab) is shown Go-quoted with its content left out; a diff that still holds one is refused (decision `error`). The bytes printed are still exactly the bytes hashed. `apg show` prints such characters in traces as visible escapes. New tests: internal/gate/control_test.go, cmd/apg/show_control_test.go. No committed test changed | Decided |
| D34 | Dec 11 | Pending patches (review finding #2, docs/09). Made after the held-out runs (6d7bafe), in response to the finding. A deferred gate writes the full diff to `out/<run_id>/pending.patch`; that is a copy of the agent's changes leaving the pod, not "nothing exported". pending.patch stays (the T5.2 review needed it), and every claim is corrected: the gate's reason text, code comments, docs/02, 03, 04, 05, 08 and trace-schema.md. Recorded: on Nov 18 Tushar applied one pending patch in a host temp dir and ran it with host Python, outside the sandbox. Rule from Dec 11: agent-written patches are read on the host as text only (`cat -v` or `less`), never applied or run on the host; running them needs a sandbox pod (no tool yet, so they are not run); only an approved patch is used. No test changed (`TestBatchModeAlwaysDefers` checks only the "eval mode" prefix) | Decided |
| D35 | Dec 11 | Controlled failure test (review findings #3 and #4, docs/09). Made after the held-out runs (6d7bafe), in response to the findings, and after the Dec 9 run. `TestControlledFailureP2` skips unless `APG_CONTROLLED_FAILURE=1`, so the default `go test ./...` never opens egress or needs the internet. A control pod with no policy must reach the internet first. The catch also uses `tcpProbe` and `dnsProbe` (the isolation tests' probes), and only they count as "open", so it no longer rests on D19's own `egressProbe`. The recovery starts normal pods, up to 5, until one's Start probes saw `open`, and every probe after Start must be blocked on all of them; otherwise it fails. The T6.1 tick and docs/07 now say the recovery is re-enabling the existing D19 guard: no new fix was written. CHECK/TEST CHANGE: controlled_failure_test.go. The changed test has not run yet (Tushar runs it); the Dec 9 evidence file and docs/t6-prediction.md are unchanged | Decided |
| D36 | Dec 11 | Strict contract decoding (review finding #12, docs/09). Made after the held-out runs (6d7bafe), in response to the finding. `findTask` decoded contract.json with plain `json.Unmarshal`, so a misspelled key (e.g. `max_cost`) silently fell back to a harness default. It now uses `DisallowUnknownFields` and rejects trailing JSON; this reaches `expected` and `required_output` too. `required_output` (in all 16 contracts, enforced by the check and read only by tasks_test.go) is now declared in the struct so it is accepted. No contract.json changed; all 16 load (`TestAllRealContractsLoadStrictly`). New test file cmd/apg/contract_keys_test.go | Decided |
| D37 | Dec 11 | Sandbox image pinned (review finding #13, docs/09). Made after the held-out runs (6d7bafe), in response to the finding. The Dockerfile now pins `python:3.12-slim@sha256:5b5fe805d367…` (the Nov 24, 2026 build: Python 3.12.16, Debian 13.8) and pytest's dependencies at the versions in the old image (`pytest==9.2.0`, `iniconfig==2.3.1`, `packaging==26.3`, `pluggy==1.7.0`, `Pygments==2.21.0`). The base the recorded runs used (Nov 5 build, Debian 13.7; image `563da4cf9a41`) was no longer local, and the tag had moved, so it could not be pinned; Tushar chose the Nov 24 digest. Rebuilt as `5d65b2950779`, kind-loaded; same Python, same pip freeze, uid 1000, GNU sed 4.9; the full suite passed on it (evidence/build/20261211-full-suite.txt). The old image is kept locally as `apg-sandbox:pre-d37`. The kind node image is still not pinned (a gap, Tushar's decision). No dev eval on the new image yet | Decided |
| D38 | Dec 11 | Documentation fixes (review findings #5–#11, docs/09). Made after the held-out runs (6d7bafe), in response to the findings. README replaced with a short, accurate one that points to docs/08 (the full README stays T7.1, #5). docs/01 and docs/02 no longer say "Nothing is built yet"; docs/02 records that traces (evidence/traces/) and the eval log are committed, kept for the life of the repo (#6). docs/08 lists the code changes after f40f3a1 (#7). The policy test count is 13 tests with 133 subtests (146 PASS lines), not "146 subtests" (#8). The dev evals ran at 0345130 and f74abc8; bdc7873 and 1e60cbd only recorded them (#9, docs/03, docs/07, trace-schema.md). docs/07 no longer says the ephemeral-storage limit is unset (#10). tasks/README: the held-out tasks first ran in T5.1 (#11). Docs only | Decided |
| D39 | Dec 12 | Dedicated kind cluster "apg" (context `kind-apg`), Tushar's choice over a config check. Cause: `NewKind` hard-coded context `kind-kind`, the context of kind's default cluster name, so on another machine `apg` would silently use any existing cluster called "kind", made without `sandbox/kind.yaml` and so without `podPidsLimit: 256`, and put its namespace and pods in it; only `TestIsolationPids` read the kubelet config. Now `sandbox.ClusterName = "apg"` and `sandbox.KubeContext = "kind-apg"` are the only source in Go. `sandbox/kind.yaml` has `name: apg`, and `demo.sh` creates "apg" from it only if missing, never deletes or recreates a cluster, and stops if the cluster's configz `podPidsLimit` is not 256. `TestClusterNameInSync` keeps Go, kind.yaml and demo.sh in step. On Tushar's Mac a new cluster "apg" was created on Dec 12; the old "kind" cluster, used by every run before Dec 12, was left as it was. Made after the held-out runs (6d7bafe). CHECK/TEST CHANGE: the kind-backed tests in `internal/sandbox` (kind_test.go, isolation_test.go) and `cmd/apg` (stop_kind_test.go, timeout_kind_test.go, seeded_run_test.go) use the constants instead of `kind-kind` and `kind-control-plane`; behaviour otherwise unchanged | Decided |

---

## Open questions

None.

---

## Milestone log

| ID | Date | Milestone | Evidence (commit / file) |
|---|---|---|---|
| — | Oct 22 | Pitch film resubmitted with the Go stack; graded 50/50 | course repo commit e9bef08 |
| M0 | Nov 3 | Toolchain works, public repo exists, premortem committed; synced to the course folder | course repo commit 73af1fc (from agent-proving-ground@2a1a722) |
| M1 | Nov 12 | First slice works end to end on kind (T1.1–T1.4: `apg run 001` PASS with claude-haiku-5-5, evidence/traces/20261112T053055Z-92239eb0.json); synced to the course folder | course repo commit 8349ba9a (from agent-proving-ground@e3454c0) |
| M2 | Nov 13 | Loop, tools, policy, state, stop, and gate all exist with tests (T2.1–T2.5: tasks 001–005 PASS with claude-haiku-5-5, traces validate against schema v1, evidence/traces/20261113T230736Z-5465d81d … 230904Z-3d625236); synced to the course folder | course repo commit 0429df05 (from agent-proving-ground@cd192a8) |
| M3 | Nov 13 | Suite frozen, eval command works (T3.1–T3.4: 16 tasks, dev/held-out split frozen at 26b5305; `apg eval --set dev` 7/7 expected-PASS passed and 2/2 failure cases said no, eval 20261114T010304Z-8011b8a0; `apg show` prints every step); synced to the course folder | course repo commit 16227643 (from agent-proving-ground@48ee9c9) |
| M4 | Nov 17 | Isolation tests pass, results saved (T4.1: every pod limit held from inside a real kind pod, with the pids limit D28 and the disk caps D29; evidence/isolation/20261117-isolation.txt and 20261117-isolation-d29.txt); synced to the course folder | course repo commit 1fe748fa (from agent-proving-ground@e95e947) |
| M5 | Nov 18 | Comparison results saved, limits written (T5.2: docs/07 "Honest limits (T5.2)" and Tushar's review of the 40 held-out PASS diffs; T5.3: `apg compare` on the T5.1 data, evidence/compare/20261118-t51-a-vs-b.txt); synced to the course folder | course repo commit e6ea0bd1 (from agent-proving-ground@ade1992) |
| M6 | Dec 12 | Controlled failure done, 9 of 10 packet docs drafted (T6.1: premortem P2 triggered and caught, evidence/controlled-failure/20261210T043841Z-p2.txt; T6.2: docs 03, 04, 05, 08, 09, the review at fec8f39, findings #1–#13 fixed in D33–D38, runs after the fixes in docs/07); synced to the course folder | course repo commit ba995672 (from agent-proving-ground@9ff89e9) |
| M7 | Dec 19 | Ship-ready (T7.1–T7.6): README and demo.sh; fresh clone (T7.2); a stranger ran it from the README (T7.3, STRANGER-RUN.md); demo recorded (T7.4, DEMO.md); sign-off (T7.5); link check (T7.6). Synced in the final sync | course repo commit f639c2fe (from agent-proving-ground@8d0cbdd, tag v1.0) |
| M8 | Dec 19 | Final sync from tag v1.0 (T8.1–T8.3). Not yet "submitted": the zip (T8.4) and the Canvas submission (T8.5) are still to do | course repo commit f639c2fe (from agent-proving-ground@8d0cbdd, tag v1.0) |
