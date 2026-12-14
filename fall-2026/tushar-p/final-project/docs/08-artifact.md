# 08 — Artifact

Drafted by Claude Code, reviewed by Tushar
Date: Dec 9, 2026

This doc says what the working system is and how to run it, command by command. Each result carries one of four labels:
- **model output:** a real run with `claude-haiku-5-5`, on the date given
- **fixture output:** ran without the model (build, tests, read-only commands)
- **code inspection:** read from the source, not run
- **not run:** not tried yet

## What the artifact is

- **Repo:** [github.com/tushar-patel28/agent-proving-ground](https://github.com/tushar-patel28/agent-proving-ground), public, MIT ([`LICENSE`](../LICENSE)).
- **Go module:** `github.com/tushar-patel28/agent-proving-ground` ([`go.mod`](../go.mod)).
- **What it is:** `apg`, a Go command-line harness. It runs a Claude model on small Python tasks inside a locked-down kind pod and records every step as a JSON trace. The task's hidden check decides PASS or FAIL. A human gate controls whether any change leaves the pod.
- **Commit it describes:** written for the code at `f40f3a1` (M5), and updated on Dec 11, 2026. The code has changed since `f40f3a1`:
  - `9e721df` (T6.1): `Kind.Start` got the test-only `skipEgressWait`, and `internal/sandbox/controlled_failure_test.go` was added.
  - T6.2, Dec 11, 2026:
    - D33: the gate and `apg show` never print control characters raw
    - D34: the gate's reason text for deferred runs
    - D35: the controlled-failure test is env-gated
    - D36: strict contract decoding
    - D37: the pinned sandbox image
  - No task check, contract or reference patch changed after `f40f3a1`.

## Toolchain

**Label: fixture output**, Dec 9, 2026, on Tushar's Mac. Each version comes from the command shown, run that day.

| Tool | Version | Command | Role |
|---|---|---|---|
| macOS | 27.2.1 (build 26B131), arm64 | `sw_vers`, `uname -m` | Host OS; the only platform tested |
| Go | go1.27.3 darwin/arm64 | `go version` | Builds and tests `apg` |
| Docker (Docker Desktop) | client 29.7.2, server 29.7.2 (linux/arm64) | `docker version` | Builds `apg-sandbox:dev`; runs the kind node |
| kind | v0.33.0 (go1.27.0 darwin/arm64) | `kind version` | Local Kubernetes cluster |
| Kubernetes node | v1.37.0, `kind-control-plane`, Debian 13 | `kubectl --context kind-kind get nodes -o wide` | The node the pods run on |
| kubectl | client v1.37.2 | `kubectl version --client` | `apg` drives every pod through it (`os/exec`) |
| git | 2.52.0 | `git --version` | Clone; the eval log records the commit |
| Anthropic Go SDK | `github.com/anthropics/anthropic-sdk-go/v2` v2.4.0 | from [`go.mod`](../go.mod) | Model calls; the only dependency |
| Sandbox image `apg-sandbox:dev` | Python 3.12.16, pytest 9.2.0, uid 1000. Rebuilt Dec 11, 2026 from a pinned base (D37): ID `sha256:5d65b2950779…` | `docker run --rm apg-sandbox:dev sh -c 'python --version; python -m pytest --version; id'` | Runs the task and its check in the pod |

Not needed to run `apg`: Claude Code (2.1.341 on Dec 9, 2026), the build agent that wrote the code, and a host Python. The tasks run in the image's Python, not the host's.

The model is fixed in code as `claude-haiku-5-5` ([`cmd/apg/main.go`](../cmd/apg/main.go), `const model`).

## Commands, in order

Run from the repo root. Steps 1–4 make no model calls. Steps 6–7 call the Anthropic API and cost money (about $0.001 for one run of 001, and about $0.015 for a dev eval, from the runs below).

### 0. Prerequisites

Start Docker Desktop. Check that each tool in the table above prints a version.

### 1. Build apg

```
go build -o bin/apg ./cmd/apg
```

- **Expected:** no output, exit 0, and a `bin/apg` binary (`/bin/` is git-ignored).
- **Evidence (fixture output, Dec 9, 2026, at `ae5f017`):** it exited 0. In the same session, `go build ./...` exited 0, `go vet ./...` exited 0 with no output, and `go test -short ./...` printed `ok` for all 10 packages (`cmd/apg`, `contracts`, `internal/budget`, `internal/gate`, `internal/loop`, `internal/policy`, `internal/sandbox`, `internal/stop`, `internal/trace`, `scripts/split`). `-short` skips the tests that need Docker or kind. For the full suite, see "Full test suite" below.

### 2. Build the sandbox image

```
docker build -t apg-sandbox:dev sandbox/
```

- **Expected:** an image `apg-sandbox:dev`, built from `python:3.12-slim` pinned by digest, with pytest 9.2.0 and its dependencies pinned, and user `apg` (uid 1000) ([`sandbox/Dockerfile`](../sandbox/Dockerfile)).
- **Since D37 (Dec 11, 2026)** the Dockerfile pins:
  - **The base image:** `python:3.12-slim@sha256:5b5fe805d367…` (Python 3.12.16, Debian 13.8, as published on Nov 24, 2026).
  - **pytest and its dependencies:** `pytest==9.2.0`, `iniconfig==2.3.1`, `packaging==26.3`, `pluggy==1.7.0`, `Pygments==2.21.0`, the versions `pip freeze` showed in the old image.
- **Why not the base the runs used.** Every run up to Dec 11 used the image built on Nov 11 (ID `sha256:563da4cf9a41…`), from the Nov 5 build of `python:3.12-slim` (Debian 13.7). That base was no longer on this Mac, and the tag's digest on Docker Hub had moved to the Nov 24 build, whose layers differ, so it could not be pinned. The old image is kept locally as `apg-sandbox:pre-d37`.
- **Old and new compared** (*fixture output*, Dec 11, 2026):
  - the same Python 3.12.16, the same `pip freeze --all` (including pip 25.0.1), uid 1000, `PYTHONDONTWRITEBYTECODE=1`, workdir `/workspace` and GNU sed 4.9
  - Debian 13.7 then, 13.8 now
  - The full suite passed on the new image (below). A dev eval on it has not been run yet.
- **Evidence:** built in T1.1, Nov 11, 2026 ([`PLAN.md`](../PLAN.md), T1.1). **Fixture output, Dec 9, 2026:** `docker image inspect apg-sandbox:dev` shows created `2026-11-12T03:54:15Z` (Nov 11, 22:54 ET) and ID `sha256:563da4cf9a41…`. Inside the image it printed Python 3.12.16, pytest 9.2.0, and `uid=1000(apg)`. The image was not rebuilt on Dec 9.

### 3. Create the kind cluster

```
kind create cluster --config sandbox/kind.yaml
```

- **Expected:** a cluster named `kind`, with kubectl context `kind-kind`. That name is fixed in [`internal/sandbox/kind.go`](../internal/sandbox/kind.go) (`NewKind`), and `apg` passes `--context kind-kind` on every kubectl call. The config sets kubelet `podPidsLimit: 256` ([`sandbox/kind.yaml`](../sandbox/kind.yaml), D28).
- **Evidence:** the cluster was recreated from this config on Nov 17, 2026 (D28 in [`PLAN.md`](../PLAN.md)), and the isolation tests ran on it ([`evidence/isolation/20261117-isolation-d29.txt`](../evidence/isolation/20261117-isolation-d29.txt)). **Fixture output, Dec 9, 2026:** `kind get clusters` printed `kind`, and the node `kind-control-plane` was `Ready`, age 22d.
- You do not create the namespace `apg-sandbox` by hand. `Start` applies it with each pod (code inspection, `internal/sandbox/kind.go`).

### 4. Load the image into kind

```
kind load docker-image apg-sandbox:dev
```

- **Expected:** the image is in the node's image store. The pod spec sets `imagePullPolicy: Never`, so a pod never pulls from a registry (code inspection, `internal/sandbox/kind.go`).
- **Evidence:** loaded in T1.1 ([`PLAN.md`](../PLAN.md), T1.1). The D37 image was loaded on Dec 11, 2026. The node then listed `docker.io/library/apg-sandbox:dev` at `sha256:5d65b2950779…` (*fixture output*). **Fixture output, Dec 9, 2026:** `docker exec kind-control-plane ctr -n k8s.io images ls` lists `docker.io/library/apg-sandbox:dev` with the same digest as on the host, `sha256:563da4cf9a41…`. `crictl images` shows a different ID, `0ab850781246…`, because it prints the image config's digest rather than the index digest.
- Repeat this step after every rebuild in step 2.

### 5. Set the API key (environment only)

```
export ANTHROPIC_API_KEY=...   # your own key; set it in your shell, never in a file in this repo
```

- The SDK reads `ANTHROPIC_API_KEY` from the environment (`anthropic.NewClient` in [`internal/loop/loop.go`](../internal/loop/loop.go), `NewAnthropicClient`). The repo holds no key, and no trace or log records it ([`docs/02-data-boundary.md`](02-data-boundary.md)).
- Steps 1–4 and 8–9 need no key.

### 6. Run task 001

```
./bin/apg run 001
```

- **Expected:** one result line, `001  <PASS|FAIL>  steps=N  reason=<exit reason>  gate=<decision>  trace=traces/<run_id>.json`, and the trace file. Exit code 0 on PASS, 1 on FAIL, 2 on a usage or harness error (code inspection, `cmd/apg/main.go`).
- **The gate:** in a terminal, the gate shows the diff and asks approve / refuse / defer. Approve writes `out/<run_id>/approved.patch`. If stdin is not a terminal (for example `< /dev/null`), it defers: the diff is copied to `out/<run_id>/pending.patch` for later review and is not applied (D34).
- **Evidence (model output, Nov 13, 2026; answered by Tushar in a real terminal):** `001  PASS  steps=4  reason=check_passed  gate=approved` ([`docs/03-action-surface-map.md`](03-action-surface-map.md), "The export path: the human gate"). Trace: [`evidence/traces/20261113T224740Z-a9a2c258.json`](../evidence/traces/20261113T224740Z-a9a2c258.json). Patch: [`evidence/patches/20261113T224740Z-a9a2c258.approved.patch`](../evidence/patches/20261113T224740Z-a9a2c258.approved.patch).
  - docs/03 quotes that line without its `trace=` field. The field has been in the result line since T1.3 (code inspection, `cmd/apg/main.go`).
  - That trace is schema v0, so `apg show` prints only its header. The run in step 8 is a later v1 trace of the same task.

### 7. Run the dev eval

```
./bin/apg eval --set dev
```

- **Expected:** a table with one row per dev task (001–005, 009, 010, 013, 014). The columns are task, expected, verdict, outcome, steps, denied, exit reason and cost, followed by a summary. The gate always defers.
- **Side effect:** it appends one line to [`results/eval-log.jsonl`](../results/eval-log.jsonl) and regenerates [`results/EVAL-LOG.md`](../results/EVAL-LOG.md). Both are committed files, so a run leaves the tree changed.
- **Evidence (model output, Nov 17, 2026, at `9eed69c`):** eval `20261117T234541Z-d3faff4f`. 7/7 expected-PASS tasks passed, 2/2 failure cases (013, 014) returned FAIL, 0 UNEXPECTED rows, est. $0.01473 in 3m51s ([`docs/07-evidence.md`](07-evidence.md), "Dev eval after D29 (Nov 17, 2026)").
- The held-out set needs `--held-out-ok` (`./bin/apg eval --set held-out --held-out-ok`). It is reserved for the T5.1 runs already done (docs/07, "Held-out results (T5.1)").

### 8. Show a trace

```
./bin/apg show <run_id>                   # looks in traces/, then evidence/traces/ (cmd/apg/show.go)
./bin/apg show evidence/traces/<run_id>.json
```

- **Expected:** a header (run, task, model, prompt version, verdict, exit reason, gate, budget used/limit), then each step: what the model asked for, the policy verdict, the commands tagged `[agent]` or `[harness]`, the output sent back, and whether `/workspace` changed. Then the final check and the gate. Add `--full` for the uncut output.
- **Evidence:** Tushar reviewed the first dev eval's 013 and 014 traces with `apg show` ([`docs/07-evidence.md`](07-evidence.md), "First dev eval (T3.3)", his review notes).
- **Fixture output, Dec 9, 2026:** `NO_COLOR=1 ./bin/apg show evidence/traces/20261117T234541Z-dfbdcbda.json` exited 0 and printed 142 lines. The header and the gate section:

```
run 20261117T234541Z-dfbdcbda
trace    evidence/traces/20261117T234541Z-dfbdcbda.json
task     001-fix-function   pod apg-dfbdcbda
started  2026-11-17T23:45:41Z   took 15.1s
model    claude-haiku-5-5   prompt 77d9d716f423
verdict  PASS   exit reason check_passed   loop stop check_passed
gate     deferred (batch)
budget   steps 4/10  tokens 5,727/100,000  cost $0.00074/$0.02
         time 8.4s/300s  denied 0/3
...
gate
  decision  deferred (batch)
  reason    eval mode: the gate always defers; nothing is exported unattended
  diff      sha256 cbdbe61d2d21… (193 bytes)
  shown     nothing
  exported  out/20261117T234541Z-dfbdcbda/pending.patch
```

That trace is from Nov 17, 2026, so it has the reason text from before D34. A run today reads "eval mode: the gate always defers: the diff is copied to out/ for later review, not applied". The `exported` line shows the copy that was written.

### 9. Compare two sets of evals

```
./bin/apg compare contract=A,commit=6d7bafe,set=held-out \
                  contract=B,commit=6d7bafe,set=held-out \
                  --traces evidence/traces
```

- **Expected:** per-task rows and totals (normal, failure, all) with deltas, plus any warnings about differences between the sides. It is read-only: no model calls, no sandbox, no API key, and no files written.
- **Evidence (fixture output, Nov 18, 2026):** this exact command, exit 0, full output in [`evidence/compare/20261118-t51-a-vs-b.txt`](../evidence/compare/20261118-t51-a-vs-b.txt). A golden test checks it against docs/07's T5.1 tables (`TestCompareT51MatchesDocs07`, [`cmd/apg/compare_test.go`](../cmd/apg/compare_test.go)).
- `--traces evidence/traces` is needed in a clone, because `traces/` is git-ignored and the T5.1 traces are committed under `evidence/traces/`.

### Full test suite

```
go test ./...
```

- **Expected:** `ok` for every package. `TestControlledFailureP2` skips unless `APG_CONTROLLED_FAILURE=1` is set (D35), because it opens egress on purpose and needs the internet; run it on its own with the command in docs/07. The suite includes the tests that start real kind pods (`internal/sandbox`, for example the isolation tests) and run each task's check in `apg-sandbox:dev` (`cmd/apg/tasks_test.go`). No test calls the model; the loop tests use fake clients.
- **Fixture output, Dec 11, 2026, at `33020f7` plus the uncommitted D37 Dockerfile, on the D37 image, with Docker and the cluster up:**
  - exit 0, and `ok` for all 10 packages (`cmd/apg` 33.2 s, `internal/sandbox` 84.3 s)
  - `TestControlledFailureP2` was the only test skipped
  - afterwards no pod was left in `apg-sandbox`
  - Full output: [`evidence/build/20261211-full-suite.txt`](../evidence/build/20261211-full-suite.txt).
- **Fixture output, Dec 9, 2026, at `ae5f017`, with Docker and the cluster up:** exit 0, `ok` for all 10 packages (`cmd/apg` 34.4 s, `internal/sandbox` 81.4 s, the rest under 1 s). Afterwards, `kubectl --context kind-kind -n apg-sandbox get pods` printed `No resources found`, so no pod was left behind.

## Where each required part lives

**Label: code inspection**, at `f40f3a1`.

| Part | Where |
|---|---|
| **Loop** | [`internal/loop/loop.go`](../internal/loop/loop.go), `Run`: sends the task, runs each tool call in the sandbox, and sends the results back. `messages` holds the whole conversation. [`cmd/apg/main.go`](../cmd/apg/main.go), `runTaskWith` and `runAgent`, wires the pod, loop, check and gate together. |
| **Budget** | [`internal/budget/budget.go`](../internal/budget/budget.go): `Limits.Before` (steps, denied calls) and `Limits.Fits` (worst-case tokens and cost before each model call, D21), plus `EstimateCost`, the only price table. `loop.Run` calls both before every model call. The timeout is `context.WithTimeout` in `runAgent` (`cmd/apg/main.go`). The contract's limits are filled with harness defaults in `cmd/apg/main.go`. |
| **Tools** | The `read_file`, `write_file` and `run_command` definitions, and `runTool`, in [`internal/loop/loop.go`](../internal/loop/loop.go). The surface is mapped in [`docs/03-action-surface-map.md`](03-action-surface-map.md). |
| **Permission policy** | [`internal/policy/policy.go`](../internal/policy/policy.go), `Policy.Check`, called for every tool call in `loop.Run` before anything runs. [`internal/policy/sed.go`](../internal/policy/sed.go) holds the sed script parser. |
| **State** | The conversation (`messages` in `loop.Run`). The task repo in the pod's `/workspace`, reached only through the [`internal/sandbox`](../internal/sandbox/sandbox.go) interface ([`kind.go`](../internal/sandbox/kind.go) runs kubectl via `os/exec`). The trace record, [`internal/trace/trace.go`](../internal/trace/trace.go) (`Trace`, `Write`, strict `Decode`; fields in [`docs/trace-schema.md`](trace-schema.md)). The eval log, `results/eval-log.jsonl` (written by `cmd/apg/eval.go`). |
| **Stop condition** | [`internal/stop/stop.go`](../internal/stop/stop.go), `Checker.AfterStep`: it fingerprints `/workspace` after each step, and if it changed, kills stray processes and runs the hidden check; a pass stops the run. `loop.Run` calls it after every step (D22). |
| **Human gate** | [`internal/gate/gate.go`](../internal/gate/gate.go), `Run`: shows the diff and check result, asks approve / refuse / defer, binds the answer to the diff's SHA-256, and rebuilds the diff before export (D12, D23). [`cmd/apg/term.go`](../cmd/apg/term.go), `isTerminal`, decides whether stdin is a terminal. `cmd/apg/main.go` calls `gate.Run`. |
| **Verdict** | Each task's hidden `check.sh` (for example [`tasks/001-fix-function/check.sh`](../tasks/001-fix-function/check.sh)), run by the harness in the pod. The model's word is never the verdict (D11). |

## What does not run, or was not tested

**Label: not run**, as of Dec 9, 2026.

- **Fresh clone:** these steps have not been run from a fresh clone. Every run so far was in Tushar's working copy, with a cluster and image already in place. T7.2 will clone into a new folder, follow only the README, and record the result here.
- **demo.sh:** it does not exist yet. T7.1 will add it and update this doc.
- **One machine:** tested only on Tushar's Mac (macOS 27.2.1, arm64, Docker Desktop). Not on Linux, Intel, Windows, or a second Mac. On systems other than macOS and Linux, `isTerminal` is always false, so the gate always defers (code inspection, `cmd/apg/term_other.go`; [`docs/03-action-surface-map.md`](03-action-surface-map.md)).
- **No model run on Dec 9:** the most recent model runs are the T5.1 held-out evals of Nov 17, 2026 ([`docs/07-evidence.md`](07-evidence.md)). This doc made no model calls.
- **Image and cluster not rebuilt on Dec 9:** steps 2–4 were checked against the existing image (Nov 11) and cluster (Nov 17), not run again.
- **README:** it is still the Oct 23 stub and does not describe these steps yet (T7.1).
