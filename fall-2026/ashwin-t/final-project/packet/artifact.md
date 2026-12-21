# The artifact: what TraceCase is, and how to run it

Every command in this document was executed on 2026-12-16 on the machine described in
[Toolchain](#2-toolchain), and the output under it is that run's real output, pasted. Where a command
failed, the failure and its exit code are shown rather than hidden. Commands that were **not** run
are in [What was not run](#7-what-was-not-run) and are labelled there; none of them appear above it.

---

## 1. What the system is

TraceCase is an agent that investigates a failure in a small demo service by reading that service's
logs, traces and deploy history; records every byte it read as an `EvidenceRecord` with a locator and
a sha256; proposes **one** fix; and releases nothing until a person approves that exact proposal at a
terminal. Approval is pinned to a fingerprint computed over the diagnosis, the action, the cited
evidence and the full deploy list. If anything underneath moves between approval and release, release
is refused.

Five parts, all Python standard library:

| Part | Files | What it does |
|---|---|---|
| policy | `agent/policy.py` | the tool allow-list as **data**, the refusal as **code**; the CONTRACT §3.5 exit codes |
| tools | `agent/tools/` | `read_logs`, `query_traces`, `read_deploys`. Read-only. Nothing else, no shell |
| loop | `agent/loop.py` | observe → decide → act → record → stop, under a step budget and a time budget |
| checker | `agent/checker.py` | re-reads each cited locator and compares sha256. Sets `citation_status`. Never sets `support_label` |
| gate | `agent/gate.py` | `show` (build + fingerprint), `approve` (tty only), `release` (recompute, refuse on any difference) |

Beside them: `faults/` (18 synthetic scenarios and their generator), `eval/` (the harness, the
single-prompt baseline, the human rubric), and `service/` (a Spring Boot demo service — a separate
stack, and the only part of the repository that is not reproducible on this machine).

**The model.** *As written on 2026-12-16:* `agent/model.py` has exactly two adapters. `replay` reads
a recorded transcript and is the offline default; `anthropic` is a live HTTPS call that needs
`ANTHROPIC_API_KEY`. Everything in this document ran on `replay`.

> **The transcript is hand-written.** `evidence/transcripts/stale-cache-01.json` is the only
> transcript in the repository and its own `note` field says: *"HAND-WRITTEN, not a recording of a
> live model."* No live model call has ever been made by this project. Every agent run shown below
> replays turns a person typed. Nothing here measures a model.

> **Corrected 2026-12-19 — two of those statements are now false.** There are **three** adapters,
> not two: `ollama` was added on 2026-12-17 under
> [C-006](../docs/CONTRACT-CHANGES.md), a live HTTP call to a local daemon on `localhost:11434`
> needing no key. And live model calls **have** been made — every one of the 18 scenarios was run
> against `qwen2.5:7b` through that adapter, in both experiment arms
> ([../eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md)).
>
> What is still true, and is the part that matters for this document: the transcript is still
> hand-written, it is still the offline default, and **everything shown below this line still ran on
> `replay`**, on 2026-12-16, before any live run existed. No pasted output in this document is model
> output. The three numbers the project reports do not come from anything on this page — they come
> from the run records under `evidence/runs/` and the reports in `results/`.

---

## 2. Toolchain

All versions below were read from the tool itself, by running it.

```
$ python3 --version
Python 3.9.6

$ which python3
/usr/bin/python3
```

```
$ java -version
openjdk version "17.0.19" 2026-04-21
OpenJDK Runtime Environment Homebrew (build 17.0.19+0)
OpenJDK 64-Bit Server VM Homebrew (build 17.0.19+0, mixed mode, sharing)
```

```
$ cd service && ./mvnw --version
Apache Maven 3.9.9 (8e8579a9e76f7d015ee5ec7bfcdc97d260186937)
Maven home: /Users/ashwinthankachan/.m2/wrapper/dists/apache-maven-3.9.9/3477a4f1
Java version: 17.0.19, vendor: Homebrew, runtime: /opt/homebrew/Cellar/openjdk@17/17.0.19/libexec/openjdk.jdk/Contents/Home
Default locale: en_US, platform encoding: UTF-8
OS name: "mac os x", version: "26.6.2", arch: "aarch64", family: "mac"
```

There is no Maven on the PATH; `./mvnw` is the Maven Wrapper and it resolved 3.9.9 out of
`~/.m2/wrapper`, as the `Maven home:` line shows.

```
$ docker version
Client:
 Version:           29.2.1
 API version:       1.53
 Go version:        go1.25.6
 Git commit:        a5c7197
 Built:             Mon Feb  2 17:16:37 2026
 OS/Arch:           darwin/arm64
 Context:           desktop-linux
Cannot connect to the Docker daemon at unix:///Users/ashwinthankachan/.docker/run/docker.sock. Is the docker daemon running?
```

```
$ command -v redis-server
(no output; exit 1)
$ command -v redis-cli
(no output; exit 1)
```

```
$ python3 -c "import os; print('ANTHROPIC_API_KEY present in environment:', 'ANTHROPIC_API_KEY' in os.environ)"
ANTHROPIC_API_KEY present in environment: False
```

| Tool | Version | Verified how |
|---|---|---|
| macOS | 26.6.2 (Darwin 25.6.0, arm64) | `uname -msr`, `sw_vers` |
| Python | 3.9.6 at `/usr/bin/python3` | `python3 --version` |
| Java | OpenJDK 17.0.19 (Homebrew) | `java -version` |
| Maven | 3.9.9, from `~/.m2/wrapper` | `./mvnw --version` |
| Docker client | 29.2.1 | `docker version` |
| Docker daemon | **not running** | `docker version` server section |
| Redis | **not installed** | `command -v redis-server` → exit 1 |
| `ANTHROPIC_API_KEY` | **not set** | the Python check above |

Nothing else is needed. The agent, checker, gate and evaluation have no third-party runtime
dependencies (CONTRACT §0.2), and none was installed to run anything in this document.

---

## 3. From a fresh clone to a passing suite

```bash
git clone <repo> info-7375
cd info-7375/fall-2026/ashwin-t/final-project
python3 -m unittest
```

**The suite must be run from the project folder.** `python3 -m unittest` discovers from the current
directory, and the `tests/` package is only importable when the project folder is the start
directory. Run from the parent and you get a green result that tested nothing:

```
$ cd .../ashwin-t/final-project && python3 -m unittest
----------------------------------------------------------------------
Ran 539 tests in 1.371s

OK
(exit 0)

$ cd .. && python3 -m unittest
----------------------------------------------------------------------
Ran 0 tests in 0.000s

NO TESTS RAN
(exit 5)
```

**Check the count, not the word.** Earlier the same day the parent-directory case printed `OK` and
exited 0 on zero tests; that was fixed mid-session and now exits 5. On an older checkout you will
see the silent version, and `Ran 0 tests ... OK` is the signature of the wrong working directory,
not of a clean build.

`539` is the count at `2026-12-16T23:18:49Z`. The suite grew from 369 to 539 while this document was
being written, because another workstream was committing to the same project. See
[the note on measurements](evidence.md#0-how-to-read-this-and-one-caveat-about-the-count) in
`evidence.md` for the full time series, including one transient red run that is reported there
rather than dropped.

That is the whole installation. No virtualenv, no `pip install`, no key, no network, no Docker.

---

## 4. Running the agent

### 4.1 See the allow-list

```
$ python3 -m agent tools
query_traces   read_only=True  Read spans from traces/<trace_id>.json in a run folder.
read_deploys   read_only=True  Read deploy events from deploys/deploys.json in a run folder.
read_logs      read_only=True  Read JSONL log lines from logs/<service>.log in a run folder.
(exit 0)
```

### 4.2 Investigate one run folder

A "run folder" is a directory holding `logs/`, `traces/` and `deploys/` in the shapes CONTRACT §2.6
fixes. Three kinds exist in the repository: `tests/fixtures/run-stale-cache-01/` (the fixture the
hand-written transcript was written against), `faults/scenarios/<id>/` (18 synthetic scenarios), and
`service/samples/<id>/` (output from the real service).

```
$ python3 -m agent run \
    --run-dir tests/fixtures/run-stale-cache-01 \
    --scenario-id stale-cache-01 \
    --run-id packet-demo \
    --transcript stale-cache-01 \
    --evidence-root /tmp/.../out
{
  "run_id": "packet-demo",
  "scenario_id": "stale-cache-01",
  "started_at": "2026-12-16T23:05:05Z",
  "ended_at": "2026-12-16T23:05:05Z",
  "model_adapter": "replay",
  "runtime_model_calls": 0,
  "steps_used": 6,
  "step_budget": 12,
  "stop_reason": "supported",
  "tool_calls": [
    { "tool": "read_deploys", "args": {}, "allowed": true, "at": "2026-12-16T23:05:05Z" },
    { "tool": "read_logs", "args": {"service": "api", "level": "error"}, "allowed": true, "at": "2026-12-16T23:05:05Z" },
    { "tool": "read_logs", "args": {"service": "api", "contains": "cache hit"}, "allowed": true, "at": "2026-12-16T23:05:05Z" },
    { "tool": "query_traces", "args": {"trace_id": "9f3a1c77d2b44e01", "name_contains": "cache"}, "allowed": true, "at": "2026-12-16T23:05:05Z" },
    { "tool": "read_logs", "args": {"service": "worker", "contains": "invalidate"}, "allowed": true, "at": "2026-12-16T23:05:05Z" }
  ],
  "evidence_count": 8,
  "proposal_id": "pr-0001",
  "exit_code": 0
}
manifest: /tmp/.../out/runs/packet-demo/manifest.json
(exit 0)
```

(The `tool_calls` array is reflowed here for width; the key order and values are exactly as emitted.
`--evidence-root` is shown pointing at a scratch directory because these runs were made in a copy of
the tree; drop the flag and the run folder is written under `evidence/runs/`, which is where the gate
looks by default.)

`--transcript` may be omitted: `evidence/transcripts/` holds exactly one `.json` file and the replay
adapter uses it when there is exactly one. With several it refuses to guess and names none. Omitting
it produced the identical result (`stop_reason: supported`, 8 evidence records, exit 0).

The run folder it writes:

```
evidence/runs/packet-demo/
  manifest.json    the RunManifest (CONTRACT §2.5)
  evidence.json    the EvidenceRecord list (§2.1)
  claims.json      the Claim records (§2.2)
  draft.json       diagnosis + action + claim ids, the gate's input (C-002)
  steps.json       the per-step journal
  logs/ traces/ deploys/     a copy of the sources, so every locator still resolves
```

### 4.3 The gate

```
$ python3 -m agent.gate show packet-demo
{
  "proposal_id": "pr-0001",
  "run_id": "packet-demo",
  "diagnosis": "Deploy dp-0007 removed invalidate-on-write and raised the price cache TTL to 3600s, so checkout kept serving a price written before the update.",
  "claims": ["cl-001", "cl-002", "cl-003", "cl-004"],
  "action": {"name": "revert_deploy", "target": "dp-0007", "params": {"service": "api"}},
  "evidence_version": "739af07166eedbd9922724922cc41ee8c974761644b7efcff6c9b2e7dc3e3e6b",
  "world_version": "31dbf6dfdf6db0483ec453cf8326ae8ffd49573579d6bda03595d23069296207",
  "fingerprint": "d88aa6445f909085b7b268045dad601770ff009e4e340a6652cd510663762d93",
  "built_at": "2026-12-16T23:05:20Z"
}
(exit 0)
```

```
$ python3 -m agent.gate approve packet-demo
refused: approve needs an interactive terminal; stdin is not a tty (CONTRACT 3.4). Run it yourself in a shell.
(exit 2)
```

**`approve` is the one step that cannot be automated, and that is the point.** It must be run by a
person, by hand, in a real shell. It asks for a name, the first 12 characters of the fingerprint, a
statement, and the literal word `APPROVE`. Nothing in this packet was approved, because no person
approved it — see [What was not run](#7-what-was-not-run).

```
$ python3 -m agent.gate release packet-demo
refused: no approval on file for pr-0001; run `approve` at a terminal first
(exit 3)
```

### 4.4 Exit codes

CONTRACT §3.5, and every entry point uses these and only these.

| Code | Meaning | Observed on |
|---|---|---|
| 0 | success | `agent tools`, a supported run, `gate show` |
| 1 | partial — ran, no supported conclusion | an abstaining run; a run that hit the step budget |
| 2 | refused by policy or by the gate | a denied tool name; `gate approve` without a tty |
| 3 | not ready — a precondition is missing | a missing run folder; `gate release` with no approval |
| 4 | the checker rejected the result | `gate show` when a cited locator no longer matches |

All five were observed; the commands are in `evidence.md`.

---

## 5. What runs without an API key

**Everything.** There is no step in this document that needed one, and none was set.

The adapter resolution is explicit about it:

```
$ python3 -c 'from agent import model; print(model.resolve_adapter("anthropic"))'
('replay', 'ANTHROPIC_API_KEY is not set')
```

Asking for the live adapter with no key does not fail the run; it degrades and records the
degradation:

```
$ python3 -m agent run ... --adapter anthropic --transcript stale-cache-01 --run-id packet-nokey
(exit 0)
model_adapter: replay | runtime_model_calls: 0 | stop_reason: supported | exit: 0
```

The manifest says `replay`, not `anthropic`: it records what ran, not what was asked for.
`runtime_model_calls: 0` because replaying a recorded turn is not a model call.

### What would change with a key

Set `ANTHROPIC_API_KEY` and pass `--adapter anthropic` and the loop sends the prompt built by
`agent/loop.py::build_prompt` to `https://api.anthropic.com/v1/messages` (model
`claude-sonnet-4-5` unless `TRACECASE_MODEL` says otherwise, 30 s timeout). Then:

- the manifest's `model_adapter` reads `anthropic` and `runtime_model_calls` counts the calls;
- the run stops being deterministic, so none of the test suite may use it (CONTRACT §0.5);
- a failed call — DNS, timeout, HTTP error, no text block — degrades to `replay` for that step and
  the manifest records `replay`. `complete()` never raises and never hangs.

**This has never been done** — *as written on 2026-12-16, and still true of the `anthropic` adapter
specifically.* No call has ever been made to `api.anthropic.com` by this project; the key was never
set, and [../docs/DATA-POLICY.md](../docs/DATA-POLICY.md) §1 is why.

> **Corrected 2026-12-19.** The second sentence — *"`runtime_model_calls` is `0` in every manifest
> in the repository"* — is no longer true, and the first sentence must not be read as covering live
> calls in general. The evaluation ran against a **local** model, `qwen2.5:7b`, through the `ollama`
> adapter added in [C-006](../docs/CONTRACT-CHANGES.md): no key, no network beyond loopback, and no
> evidence content leaving the machine. Manifests under `evidence/runs/` record non-zero call counts
> for those runs. The distinction the paragraph above draws is unchanged: a prompt sent to a hosted
> API is a different data-boundary question from a prompt sent to `localhost:11434`, and only the
> second one ever happened.

---

## 6. What runs without Docker, and what needs it

### Without Docker — the whole agent side

The test suite, every `python3 -m agent` command, the checker, the gate, the fault generator, the
evaluation harness and the baseline all ran with the daemon down. So did the Java build and the
service's evidence self-check:

```
$ cd service && rm -rf target && ./mvnw -q -DskipTests package
(no output; exit 0)

$ ls -lT target/service-0.0.1-SNAPSHOT.jar
-rw-r--r--@ 1 ashwinthankachan  wheel  58685533 Dec 16 18:08:23 2026 target/service-0.0.1-SNAPSHOT.jar
```

58,685,533 bytes, 242 entries, 19 compiled classes. The clean build took 1.8 s wall clock **with a
warm `~/.m2`**; a genuinely cold first run also downloads the Maven distribution into
`~/.m2/wrapper` and every dependency, and will take far longer.

The self-check writes a §2.6-shaped run folder with no database, no Redis and no container:

```
$ cd service && ./mvnw -q exec:java -Dexec.args="/tmp/.../selfcheck"
run folder: /tmp/.../selfcheck
  logs/api.log      10 lines
  logs/worker.log   4 lines
  traces/           4 files
  deploys/deploys.json written
(exit 0)
```

```
$ TRACECASE_SAMPLE_DIR=/tmp/.../selfcheck python3 -m unittest tests.test_service_shapes -q
----------------------------------------------------------------------
Ran 23 tests in 0.012s

OK
(exit 0)
```

### With Docker down — the refusal is clean

*Captured 2026-12-16, when the daemon was down. Kept because the clean refusal is the thing being
demonstrated and it is still what happens with Docker stopped. The stack itself has since been run:
see [the live run](#needs-docker--the-live-service) below.*

```
$ ./scripts/service-up.sh
The Docker daemon is not running, so Postgres and Redis cannot start.

  Start Docker Desktop (or 'colima start'), wait for it to say it is running,
  then run this script again.

  Nothing has been started, and nothing has been changed.
  To check:  docker info
(exit 1)

$ ./scripts/service-down.sh
==> the Docker daemon is not running, so there are no containers to stop
    (any processes above were stopped)
(exit 0)

$ cd service && docker compose up -d
unable to get image 'postgres:16-alpine': Cannot connect to the Docker daemon at unix:///Users/ashwinthankachan/.docker/run/docker.sock. Is the docker daemon running?
(exit 1)
```

### Needs Docker — the live service

**Run on 2026-12-19.** Until then this section held a table of seven things that had never been
executed, because the daemon was never running and there was no Redis on the machine. All seven
have now been run. The full account is in
[docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md); the short version:

| Was unverified | What happened |
|---|---|
| `docker compose up` starting Postgres and Redis, health checks passing | both healthy in under 5 s |
| `scripts/service-up.sh` past the daemon check | ran end to end; API answered `/actuator/health` with `db: PostgreSQL` |
| Any Redis path at all — cache hit, cache fill, invalidation, queue push, queue pop | all five exercised |
| The worker role — `PriceWorker` has never run | ran; dequeued and applied updates |
| `GET /price/{id}` returning 200 | repeatedly |
| Faults 1, 2, 3 and 5 producing the evidence described | 1, 2 and 5 as documented. **Fault 3 produced nothing** — the injected latency held no connection, so a pool of one could not be starved. Fixed; the recipe now yields 19 failures of 20 |
| The exact `CannotGetJdbcConnectionException` text under pool exhaustion | reproduced after that fix: `tracecase-pool - Connection is not available, request timed out after 251ms (total=1, active=1, idle=0, waiting=13)` |

Two further defects surfaced in the same run: the worker logged an ERROR every two seconds against
a healthy Redis, and the bad-config deploy record was written twice under two different ids. Both
are fixed and both are described in the document linked above.

What **was** verified against a real JVM, by the service workstream and re-verified here where the
command was cheap: the jar builds, the Maven Wrapper works with no Maven installed, the emitters
write §2.6 shapes, and the agent's three tools read that output. `service/README.md` lists the rest,
including a Spring run against a local Homebrew Postgres on port 55432.

If you have Docker, the sequence is `./scripts/service-up.sh`, then the curl recipes in
`service/README.md`, then `./scripts/service-down.sh`. **Those recipes are read off the code, not off
a run.** Anyone who gets them working should correct `service/README.md` where it is wrong.

---

## 7. What was not run

### 7a. What was not run, as written on 2026-12-16

Preserved exactly as it stood. **Every one of these five statements is now out of date**, and §7b
says what each one reads today. The original is kept rather than rewritten because this document's
whole premise is that it shows a dated run, and a "what was not run" list that silently becomes a
"what was run" list is the same dishonesty in the other direction.

> Stated plainly, because a reader must not infer these from silence.
>
> 1. **No live model call, ever.** Every agent run in this packet replays
>    `evidence/transcripts/stale-cache-01.json`, which the file itself labels hand-written. No number
>    in this packet is a measurement of a model.
> 2. **No human approval, ever.** `evidence/approvals/` contains only `gate-log.jsonl`, and that log
>    holds exactly one event — a `show` on 2026-12-14. There is no `ap-0001.json` in the repository, so
>    `gate release` has never succeeded for any run. The gate's refusal behaviour is demonstrated in
>    `evidence.md` by the recomputation the gate itself performs and by the named tests that cover the
>    end-to-end path; the `approve` step itself is left to a person, by design.
> 3. **Nothing involving Redis, the worker role, or a container.** See the table above.
> 4. **No claim-support scoring.** `eval/labels/` contains `TEMPLATE.label.json` and
>    `_HOW-TO-SCORE.md` and nothing else, so every claim in the system is `unscored`. The harness says
>    so, loudly, and `unscored` is not a pass.
> 5. **The `tracecase` package named in CONTRACT §0.1 and §6 does not exist.** The entry points are
>    `python3 -m agent` and `python3 -m agent.gate`. `agent/__main__.py` flags the divergence in its
>    own docstring rather than resolving it unilaterally. In particular
>    `python3 -m tracecase change-demo <run_id>` — the contract's named trigger for the controlled
>    failure — is not implemented anywhere in the repository; `evidence.md` plants the change by hand
>    instead and says so.

### 7b. Current status, 2026-12-19 — reconciliation, statement by statement

| # | Said on 2026-12-16 | Status today | The command that settles it |
|---|---|---|---|
| 1 | No live model call, ever | **False now.** All 18 scenarios ran against `qwen2.5:7b` through the `ollama` adapter ([C-006](../docs/CONTRACT-CHANGES.md)), in both experiment arms, temperature 0.0, seed 0. Still true that no call ever went to a hosted API, and still true that **every run shown in §4 of this document** replays the hand-written transcript | `cat ../eval/FINAL-RESULTS.md` |
| 2 | No human approval, ever; one log event; no `ap-0001.json` | **False now.** `evidence/approvals/` holds `ap-0001.json`, `gate-log.jsonl` (**30 entries: 15 `show`, 1 `approve`, 14 `refused`**), a provenance file and a signed review note. Ashwin granted one approval on `dev-stale-cache-01-live-06` on 2026-12-18, the world was then moved underneath it, and release refused `fingerprint_changed` and then `approval_spent` | `wc -l evidence/approvals/gate-log.jsonl` |
| 3 | Nothing involving Redis, the worker role, or a container | **False now.** Postgres and Redis ran in Docker on 2026-12-19, API and worker on the host, all five faults exercised; three defects only a live run could surface were found and fixed | `cat ../docs/LIVE-SERVICE-VERIFICATION.md` |
| 4 | No claim-support scoring; `eval/labels/` holds two files | **False now.** `eval/labels/` holds 85 files and both human passes are closed: **35 of 35** applicable claims labelled, **30 of 30** applicable diagnosis verdicts recorded | `python3 scripts/scoring_progress.py` |
| 5 | The `tracecase` package does not exist; `change-demo` is not implemented | **False now.** `tracecase/` exists with `__main__.py` and `changedemo.py`, and `python3 -m tracecase change-demo <run_id>` is the contract's named trigger, implemented with `--restore` and `--status` | `python3 -m tracecase --help` |

**Four of the five closed well and one did not.** Statement 1 closed into a **poor** result, not a
good one: 1 correct diagnosis of 22 on dev and 0 of 14 held out. The list above records that these
things now happened, not that they succeeded.

### 7c. What is still not run, on 2026-12-19

Stated plainly, for the same reason §7a was.

1. **No call has ever gone to a hosted model API.** The `anthropic` adapter is implemented, tested
   and has never been used; `ANTHROPIC_API_KEY` was never set on this machine.
2. **The agent has never read evidence a real service produced.** The 18 scenarios in
   `faults/catalogue.json` are generated. The live service run on 2026-12-19 wrote its evidence to a
   temporary folder outside the repository and nothing was scored against it.
3. **Most of this has run on only one machine.** One Mac, one Homebrew Python, one Docker.
   *(As written before 2026-12-20: "Nothing here has run on a second machine... [the stranger run]
   is the only thing that can speak to it, and at the time of writing it has not happened.")* It
   has now happened -- [../STRANGER-RUN.md](../STRANGER-RUN.md) §4, 2026-12-20 -- and it covered
   the **offline half only**: the Python suite, `claimcheck.py` and the frontend, on a second Mac.
   Docker, the live service, Ollama and the human gate have still run on exactly one machine.
4. **The scoring has one rater and no inter-rater agreement.** Both human passes were Ashwin's
   alone.
