# Action surface map

Claude Code drafted this map from the implementation. The review decision is in [transfer-reflection.md](transfer-reflection.md) §3.

Everything the system can read, everything it can write, everything it can
send, and the authority each needs.

Every row links to the code that does the thing. A row with no link is not in
this document.

---

## 1. The read surface

v1 allows exactly three tools. They are listed as **data** in
[agent/policy.py:28-47](../agent/policy.py); the refusal that consults that data
is [`check_tool`](../agent/policy.py) at
[agent/policy.py:87-99](../agent/policy.py). The contract requires that split:
"The allow-list is data, the refusal is code, and there is a test that a denied
tool stays denied" ([contracts/CONTRACT.md:180-183](../contracts/CONTRACT.md)).

| Tool | Reads | Locator it produces | Authority needed | Implementation |
|---|---|---|---|---|
| `read_logs` | `<run folder>/logs/<service>.log`, JSONL, line by line | `{"file": "logs/api.log", "line": N}`, 1-based | filesystem read on the run folder | [agent/tools/read_logs.py:56-98](../agent/tools/read_logs.py) |
| `query_traces` | `<run folder>/traces/<trace_id>.json`, span by span | `{"trace_id", "span_id"}` | same | [agent/tools/query_traces.py:49-94](../agent/tools/query_traces.py) |
| `read_deploys` | `<run folder>/deploys/deploys.json`, event by event | `{"deploy_id"}` | same | [agent/tools/read_deploys.py:44-82](../agent/tools/read_deploys.py) |

Properties of the read surface that are enforced in code, not asserted:

| Property | Where it is enforced |
|---|---|
| Every tool declares `READ_ONLY = True` | [read_logs.py:20](../agent/tools/read_logs.py), [query_traces.py:24](../agent/tools/query_traces.py), [read_deploys.py:18](../agent/tools/read_deploys.py) |
| Dispatch re-checks the module's own `NAME` and `READ_ONLY` before calling it | [agent/tools/__init__.py:105-112](../agent/tools/__init__.py) |
| An unknown name never reaches `importlib` | [agent/tools/__init__.py:98-106](../agent/tools/__init__.py) |
| Every call is capped at 200 records | [read_logs.py:24](../agent/tools/read_logs.py), [query_traces.py:26](../agent/tools/query_traces.py), [read_deploys.py:20](../agent/tools/read_deploys.py) |
| A missing run folder is `FileNotFoundError` (exit 3, "not ready"), never a policy refusal (exit 2) | [agent/tools/__init__.py:126-138](../agent/tools/__init__.py) |
| Locators are relative to the run folder; an absolute path or one climbing out with `..` is refused when re-read | [agent/checker.py:78-79](../agent/checker.py) |
| A `trace_id` must be a single filename component, not a path | [agent/checker.py:125-126](../agent/checker.py) |

The agent's read surface is therefore **one directory tree**. It has no
database client, no Redis client, no HTTP reader and no shell. Three readers
exist in the checker for re-resolving a locator, and they are the same three
kinds ([agent/checker.py:151-155](../agent/checker.py)).

### Reads outside the agent

| Component | Reads | Authority |
|---|---|---|
| `eval/harness.py` | `faults/catalogue.json`, `evidence/runs/<run_id>/`, `eval/labels/`, `results/baseline/` | filesystem read |
| `eval/baseline.py` | one run folder's `logs/`, `traces/`, `deploys/`, up to 200,000 characters | filesystem read, [eval/baseline.py:81-109](../eval/baseline.py) |
| `agent/model.py` replay adapter | `evidence/transcripts/*.json` | filesystem read, [agent/model.py:159-193](../agent/model.py) |
| the demo service | Postgres over JDBC, Redis over TCP, both local | network to `POSTGRES_URL` and `REDIS_HOST` ([service/README.md:328-330](../service/README.md)) |

---

## 2. The write surface

Nothing the agent can call writes. Writing happens in three places, and all
three are outside the tool dispatcher.

### 2.1 The loop's run folder

[`_write_run`](../agent/loop.py) at
[agent/loop.py:533-585](../agent/loop.py) writes exactly five files, plus a
snapshot:

| File | Content | Line |
|---|---|---|
| `manifest.json` | the RunManifest, [contracts/CONTRACT.md:120-136](../contracts/CONTRACT.md) | [agent/loop.py:567](../agent/loop.py) |
| `evidence.json` | the EvidenceRecord list | [agent/loop.py:568](../agent/loop.py) |
| `claims.json` | the Claim records | [agent/loop.py:569](../agent/loop.py) |
| `steps.json` | the per-step journal | [agent/loop.py:570](../agent/loop.py) |
| `draft.json` | written **only** when the run reached a supported conclusion | [agent/loop.py:571-584](../agent/loop.py) |
| `logs/`, `traces/`, `deploys/` | a `shutil.copy2` snapshot of the source folder | [agent/loop.py:622-633](../agent/loop.py) |

Two constraints hold here. The loop must **not** write `proposal.json` or
`release.json` — those belong to the gate
([agent/loop.py:64-65](../agent/loop.py), [docs/CONTRACT-CHANGES.md:56-62](../docs/CONTRACT-CHANGES.md)).
And the snapshot copies whole directories rather than only cited files, because
`world_version` hashes every `deploy_id` and a partial copy would silently
change it ([agent/loop.py:611-614](../agent/loop.py)).

The snapshot is the reason the write surface exists at all: the checker and the
gate re-resolve every locator *inside the run folder*, so without the copy every
citation in every run would resolve to nothing
([agent/loop.py:594-603](../agent/loop.py)).

### 2.2 The gate

| File | Written by | Mode | Line |
|---|---|---|---|
| `evidence/runs/<run_id>/proposal.json` | `gate show` | overwrite | [agent/gate.py:395-396](../agent/gate.py) |
| `evidence/approvals/ap-NNNN.json` | `gate approve` | new file, id incremented | [agent/gate.py:585](../agent/gate.py) |
| `evidence/runs/<run_id>/release.json` | `gate release` | overwrite | [agent/gate.py:745](../agent/gate.py) |
| `evidence/approvals/gate-log.jsonl` | every command, success **and** refusal | **append-only** (`"a"`) | [agent/gate.py:192-207](../agent/gate.py) |

The gate log is the one write the project treats as evidence in its own right:
"Append-only, one JSON object per line, opened in `"a"` mode and never
rewritten ... Refusals are logged as loudly as successes"
([agent/gate.py:195-199](../agent/gate.py)). `tests/test_gate.py` asserts that
earlier entries are never rewritten
([tests/test_gate.py:689](../tests/test_gate.py)).

### 2.3 The service's evidence emitters

| Emitter | Writes | How | Line |
|---|---|---|---|
| `JsonLogger` | `logs/<service>.log` | opens the file per line, holds a lock, appends with an explicit `'\n'` | [JsonLogger.java:101-115](../service/src/main/java/edu/neu/tracecase/service/evidence/JsonLogger.java) |
| `FileSpanExporter` | `traces/<trace_id>.json` | reads the file back, merges by `span_id`, rewrites it whole on every export | [FileSpanExporter.java:86-123](../service/src/main/java/edu/neu/tracecase/service/evidence/FileSpanExporter.java) |
| `DeployLog` | `deploys/deploys.json` | reads the array, appends `dp-NNNN`, rewrites the whole file | [DeployLog.java:51-77](../service/src/main/java/edu/neu/tracecase/service/evidence/DeployLog.java) |
| `RunDir.resolve` | creates `logs/`, `traces/`, `deploys/` | `Files.createDirectories` | [RunDir.java:47-58](../service/src/main/java/edu/neu/tracecase/service/evidence/RunDir.java) |

The per-line lock in `JsonLogger` is a control, not an optimisation: "A corrupt
or blank line would shift every line number after it, and a log locator is
`{"file", "line"}` with `line` 1-based — citations already made would quietly
resolve to the wrong bytes" ([service/README.md:441-445](../service/README.md)).

### 2.4 Other writers

| Writer | Writes | Line |
|---|---|---|
| `eval/harness.py` | `results/eval-<split>.json` | [eval/harness.py:1158](../eval/harness.py) |
| `eval/baseline.py` | `results/baseline/<run_id>.json` | [eval/baseline.py:335](../eval/baseline.py) |
| `faults/generate.py` | `faults/scenarios/<id>/**`, `rmtree` first | [faults/generate.py:1288-1300](../faults/generate.py) |
| `service/src/.../AdminController` | appends a deploy record when `bad_config` is armed | [service/README.md:249-252](../service/README.md) |

---

## 3. The send surface

**The send surface is not empty.** The brief for this document assumed it was;
the code says otherwise, and the honest answer is the one that matters.

### 3.1 How this was verified

Three checks, each repeatable:

1. `grep -rn "urllib\|socket\|requests\|http\.client\|smtplib\|subprocess\|os\.system\|popen"` over every `.py` file outside `tests/`. The only hits in non-test code are in [agent/model.py:241-268](../agent/model.py). (One further hit is the string `"http.client"` used as a span *name* in [faults/generate.py:1093](../faults/generate.py), which is data, not a call.)
2. `grep -rn "HttpClient\|RestTemplate\|WebClient\|URL(\|HttpURLConnection\|Socket("` over [service/src/main/java/](../service/src/main/java/edu/neu/tracecase/service). No matches. The service makes no outbound HTTP call.
3. Reading the three tool modules end to end. None of them opens a socket, starts a process, or writes a byte; each returns a list of dicts ([read_logs.py:67-98](../agent/tools/read_logs.py), [query_traces.py:60-94](../agent/tools/query_traces.py), [read_deploys.py:57-82](../agent/tools/read_deploys.py)).

### 3.2 What can actually be sent

| Sender | Destination | Payload | Authority required | Reached when |
|---|---|---|---|---|
| `agent/model.py::_call_anthropic` | `https://api.anthropic.com/v1/messages` ([agent/model.py:44](../agent/model.py)) | the prompt built by `loop.build_prompt`, which embeds every collected EvidenceRecord's `content` truncated to 400 characters ([agent/loop.py:220-236](../agent/loop.py)) | `ANTHROPIC_API_KEY` in the environment | `--adapter anthropic` **and** a key is set ([agent/model.py:83-85](../agent/model.py), [agent/model.py:121-126](../agent/model.py)) |
| `eval/baseline.py` via the same adapter | same URL | the whole evidence bundle: logs, traces and deploys in one prompt, up to 200,000 characters ([eval/baseline.py:36](../eval/baseline.py), [eval/baseline.py:222-229](../eval/baseline.py)) | same | `--adapter anthropic` and a key ([eval/baseline.py:334](../eval/baseline.py)) |
| the demo service | local Postgres, local Redis | SQL and Redis commands | `POSTGRES_URL`, `REDIS_HOST` | the service is started |
| `scripts/service-up.sh` | Docker Hub, via `docker compose` | image pulls | a running Docker daemon | **executed end to end on 2026-12-19** ([docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md)); this row read "never executed past the daemon check" until that date |

**Two rows added 2026-12-19.** The table above was written on 2026-12-16 and did not cover the
`ollama` adapter, which was added the next day under
[docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-006 — and which is the only send surface
in this table that has ever actually carried evidence content. A send-surface map that omits the
one surface that was used is the map's own failure mode, so it is stated here rather than folded
into the rows above:

| Sender | Destination | Payload | Authority required | Reached when |
|---|---|---|---|---|
| `agent/model.py::call_ollama` | `http://localhost:11434` — **loopback only; nothing leaves the machine** ([agent/model.py:72](../agent/model.py)) | the same prompt `loop.build_prompt` builds, evidence `content` truncated to 400 characters | none. **No key, no account, no credential** — only a running local daemon | `--adapter ollama`. **Reached, repeatedly:** 60 of the 61 manifests under `evidence/runs/` record `"model_adapter": "ollama"` |
| `eval/baseline.py` via the same adapter | same loopback URL | the whole evidence bundle in one prompt, bounded by `num_ctx` rather than by a character cap ([eval/baseline.py:1283](../eval/baseline.py)) | none, as above | the baseline arm of any live run |

The authority column is the part worth reading twice. The `anthropic` rows need a secret and send
to a third party; the `ollama` rows need neither and send nowhere. **Every live model call this
project has made is in the second pair of rows**, and no committed manifest records `"anthropic"`.

### 3.3 What is nevertheless true, and worth saying precisely

- **The agent cannot send anything to the service it is investigating.** There
  is no write tool, no shell, and no endpoint call. The contract's
  "Read-only against the service" ([contracts/CONTRACT.md:22-23](../contracts/CONTRACT.md))
  holds, and the Java grep in §3.1 confirms there is no inbound path from the
  agent either.
- **The default path sends nothing.** `resolve_adapter` degrades to `replay`
  when the adapter is unknown or the key is missing
  ([agent/model.py:79-85](../agent/model.py)), and `urllib` is imported lazily
  inside `_call_anthropic` so the offline path never loads the HTTP stack
  ([agent/model.py:237-242](../agent/model.py)).
- **Every committed run was offline.** The only committed manifest records
  `"model_adapter": "replay"` and `"runtime_model_calls": 0`
  ([evidence/runs/demo-integration/manifest.json](../evidence/runs/demo-integration/manifest.json)).
  Replay returns `calls: 0` deliberately, so an offline run cannot claim model
  usage it never had ([agent/model.py:104-108](../agent/model.py)).
- **The claim "no network" in `eval/baseline.py`'s docstring is narrower than it
  reads.** It says "No network of its own"
  ([eval/baseline.py:18](../eval/baseline.py)), and that is literally true —
  the socket is opened by `agent/model.py`, which `baseline.py` imports
  ([eval/baseline.py:278-293](../eval/baseline.py)). A reader skimming could
  take it to mean the baseline never sends evidence anywhere. It can.

**Unverified:** whether the `anthropic` path has ever been executed. Nothing in
the repository records a live call. Absence of a record is not proof of
absence.

---

## 4. What the system must never do

Grounded in enforcement. The right-hand column names the code that refuses, not
the intention.

| Must never | Enforced by | What actually happens |
|---|---|---|
| Call a tool that is not `read_logs`, `query_traces` or `read_deploys` | [agent/policy.py:87-93](../agent/policy.py) | `ToolRefused`, exit 2 |
| Match a tool name loosely — `"read_logs "`, `"Read_Logs"`, `"agent.tools.read_logs"` | [agent/policy.py:69-77](../agent/policy.py): "no normalisation, no case folding, no stripping, no prefix matching" | denied; the 16 denied names are enumerated in [tests/test_policy.py:87-102](../tests/test_policy.py) |
| Call a tool that is allow-listed but not read-only | [agent/policy.py:95-98](../agent/policy.py) and again at [agent/tools/__init__.py:110-111](../agent/tools/__init__.py) | refused by the same path that refuses an unknown name |
| Run a shell command | nothing imports `subprocess` or `os.system` outside the test suite (§3.1, check 1) | no such code path exists |
| Write to the service | no write tool exists; the gate's release record carries `"applied": false` | [agent/gate.py:740-742](../agent/gate.py) |
| Apply a fix after approval | [agent/gate.py:728-744](../agent/gate.py): "Authorisation, not execution" | `release.json` says `"released": true, "applied": false` |
| Let code set `support_label` | [agent/checker.py:288-289](../agent/checker.py): the key is created as `null` only when absent, and no branch assigns a value | asserted directly by `tests/test_checker.py` ([agent/checker.py:16-17](../agent/checker.py)) |
| Let the model declare the run finished | [agent/loop.py:408-429](../agent/loop.py): a conclusion is accepted only if `supported()` agrees | rejection is journalled and the loop continues |
| Release a proposal whose underlying state moved | [agent/gate.py:685-726](../agent/gate.py) | exit 2, nothing written, both fingerprints logged |
| Approve without a tty | [agent/gate.py:472-479](../agent/gate.py) | exit 2, logged as `not_a_tty` |
| Show a proposal whose citations already fail | [agent/gate.py:350-374](../agent/gate.py) | exit 4, before a person sees anything |
| Invent an exit code | [agent/policy.py:14-20](../agent/policy.py) is the only definition; the gate mirrors it at [agent/gate.py:61-66](../agent/gate.py) | five codes, [contracts/CONTRACT.md:203](../contracts/CONTRACT.md) |
| Mint a proposal id for a run that concluded nothing | [agent/loop.py:469](../agent/loop.py) | `null`, "never a made-up id" |
| Reach outside the run folder through a locator | [agent/checker.py:78-79](../agent/checker.py), [agent/checker.py:125-126](../agent/checker.py) | `LocatorError` |
| Accept a non-loopback caller on the service's admin endpoint | [AdminController.java:122-124](../service/src/main/java/edu/neu/tracecase/service/api/AdminController.java), which reads the socket's own remote address and ignores `X-Forwarded-For` | `403` |
| Depend on wall-clock time, the network, or a model call in a test | [contracts/CONTRACT.md:24](../contracts/CONTRACT.md); clocks are injected at [agent/gate.py:144-154](../agent/gate.py) and [agent/loop.py:283-284](../agent/loop.py) | tests pass offline with no key |

### Four things this table does not cover

1. **A refusal does not abort the run.** When the model reaches for a denied
   tool, the refusal is recorded, fed back, and the loop carries on; the run's
   exit code becomes 2 because a refusal dominates
   ([agent/loop.py:353-367](../agent/loop.py),
   [agent/loop.py:519-530](../agent/loop.py)).
2. **An unknown keyword argument to a tool is ignored, not refused.** A
   hallucinated argument costs a step rather than crashing the run; an unknown
   *tool* is a different matter ([agent/tools/read_logs.py:51-54](../agent/tools/read_logs.py)).
3. **`python3 -m tracecase change-demo <run_id>`, named in
   [contracts/CONTRACT.md:252-253](../contracts/CONTRACT.md) as the trigger for
   the controlled failure, is not implemented.** There is no `tracecase`
   package in this repository, and `python3 -m agent` offers only `run` and
   `tools` ([agent/__main__.py:41-60](../agent/__main__.py)). The module name
   discrepancy is flagged in the source itself
   ([agent/__main__.py:12-17](../agent/__main__.py)). The invalidation
   behaviour it would demonstrate is exercised instead by
   `tests/test_gate.py::ControlledFailureTests`
   ([tests/test_gate.py:516-662](../tests/test_gate.py)).
4. **The service's admin endpoint can change behaviour and write deploy
   records** ([service/README.md:294-315](../service/README.md)). It is not
   part of the agent's action surface — the agent has no way to call it — but it
   is an action surface of the demo, and a person with loopback access to a
   running service has it.
