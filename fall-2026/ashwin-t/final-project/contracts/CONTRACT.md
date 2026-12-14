# TraceCase — build contract

**Status:** v1, written 2026-12-14, before implementation. Every module below is built against this
file. If a module needs a change here, it is proposed to the supervisor and recorded in
`docs/CONTRACT-CHANGES.md` with the reason — never changed silently.

**What TraceCase is.** An agent that investigates a failure in a small demo service using its logs,
traces and deploy history, proposes one fix, and releases nothing until a person approves that exact
proposal. It never applies a fix on its own and never touches anything outside the demo.

---

## 0. Non-negotiables

1. **Offline by default.** `python3 -m tracecase ...` and the whole test suite run with **no API key
   and no network**. A missing key degrades to the `replay` model adapter; it never crashes.
2. **Python standard library only** for the agent, checker, gate and evaluation. No third-party
   runtime dependencies. (The demo service is separate and may use its own stack.)
3. **No fabricated anything.** No invented runs, approvals, timestamps, citations or test results.
   Every number that appears in a document must be reproducible from a file in `evidence/` or
   `results/`.
4. **Read-only against the service.** The agent may read logs, traces and deploy history. It may not
   write to the service, run shell commands, or call any endpoint not on the allow-list.
5. **Deterministic tests.** No test may depend on wall-clock time, network, or a model call.

---

## 1. Directory layout

```
final-project/
  agent/            the investigating agent (stdlib only)
    tools/          one module per allowed tool
  service/          the demo service that breaks (own stack)
  faults/           the fault catalogue and injectors
  eval/             evaluation harness, label sets, results
  contracts/        this file and the JSON schemas
  evidence/         raw outputs: run folders, saved traces, approval log
  results/          computed results a document cites
  packet/           the ten documents
  docs/             supporting notes
  scripts/          one-shot helpers
  tests/            the test suite
  sandbox/          scratch; never cited by a document
```

---

## 2. Data formats

All records are JSON, UTF-8, keys in the order given. Timestamps are UTC ISO-8601 with `Z`
(`2026-12-14T18:30:00Z`). All ids are lowercase hex or kebab-case.

### 2.1 EvidenceRecord — one thing the agent read

```json
{
  "evidence_id": "ev-0007",
  "kind": "log_line | trace_span | deploy_event",
  "source": "service/api",
  "locator": {"file": "logs/api.log", "line": 4821},
  "observed_at": "2026-12-14T18:30:02Z",
  "content": "the exact bytes read, verbatim, never summarised",
  "sha256": "sha256 of content"
}
```

`locator` is the **only** way a claim may point at evidence. For a span it is
`{"trace_id": "...", "span_id": "..."}`; for a deploy, `{"deploy_id": "..."}`.

### 2.2 Claim — one assertion the agent makes

```json
{
  "claim_id": "cl-003",
  "text": "the cache returned a value written before the price update",
  "cites": ["ev-0007", "ev-0011"],
  "citation_status": "verified | missing | mismatched",
  "support_label": null
}
```

`citation_status` is set **by the checker, in code**: does the cited locator still resolve to the
same bytes (`sha256` match)? `support_label` is **never set by code** — it is scored by a human
against a rubric fixed before the run. This split is the project's central honesty claim; see §5.

### 2.3 Proposal — what goes to the gate

```json
{
  "proposal_id": "pr-0001",
  "run_id": "2026-12-14T18-30-00Z-live",
  "diagnosis": "one sentence",
  "claims": ["cl-001", "cl-003"],
  "action": {"name": "restart_worker", "target": "worker-1", "params": {}},
  "evidence_version": "sha256 over the sorted evidence_ids and their sha256s",
  "fingerprint": "sha256 over diagnosis + action + evidence_version",
  "built_at": "2026-12-14T18:31:00Z"
}
```

### 2.4 Approval

```json
{
  "approval_id": "ap-0001",
  "proposal_id": "pr-0001",
  "fingerprint": "the fingerprint approved, in full",
  "approver": "typed by the person",
  "statement": "typed by the person",
  "approved_at": "2026-12-14T18:33:00Z",
  "window_expires_at": "2026-12-14T19:03:00Z"
}
```

**Invalidation rule.** Release recomputes the fingerprint from live state. If it differs from the
approved fingerprint for any reason — the action changed, a cited line changed, a new deploy landed —
release is **refused** and a fresh approval is required. This is the controlled failure in §6.

### 2.5 RunManifest — `evidence/runs/<run_id>/manifest.json`

```json
{
  "run_id": "2026-12-14T18-30-00Z-live",
  "scenario_id": "stale-cache-01",
  "started_at": "...", "ended_at": "...",
  "model_adapter": "replay | anthropic",
  "runtime_model_calls": 0,
  "steps_used": 7, "step_budget": 12,
  "stop_reason": "supported | insufficient_evidence | step_budget | time_budget | tool_error",
  "tool_calls": [{"tool": "read_logs", "args": {}, "allowed": true, "at": "..."}],
  "evidence_count": 14,
  "proposal_id": "pr-0001",
  "exit_code": 0
}
```

### 2.6 On-disk evidence the service emits

These shapes are fixed here so the agent and the service can be built in parallel. A run folder the
agent reads contains exactly:

```
logs/<service>.log          JSONL, one object per line:
                            {"ts","level","service","msg","fields":{}}
traces/<trace_id>.json      {"trace_id", "spans":[
                              {"span_id","parent_id","name","start","duration_ms","attrs":{}}]}
deploys/deploys.json        [{"deploy_id","ts","service","change","version"}]
```

A log line's `locator` is `{"file":"logs/api.log","line":N}` with `N` **1-based**. Until the service
exists, every module is built and tested against fixtures in `tests/fixtures/` that match these
shapes byte-for-byte.

---

## 3. Module interfaces

### 3.1 Model adapter — `agent/model.py`

```python
def complete(prompt: str, *, adapter: str, max_tokens: int = 1024) -> dict:
    """Returns {"text": str, "adapter": str, "calls": int}. Never raises on a missing key:
    falls back to 'replay' and records that in the manifest."""
```

Adapters: `replay` (reads a recorded transcript from `evidence/transcripts/`, the offline default),
`anthropic` (live; requires `ANTHROPIC_API_KEY`). Adding a third is a contract change.

### 3.2 Tools — `agent/tools/*.py`

Every tool is a module exposing exactly:

```python
NAME: str            # e.g. "read_logs"
READ_ONLY: bool      # must be True for every tool in v1
def call(**kwargs) -> list[EvidenceRecord]: ...
```

The dispatcher refuses any name not in the allow-list in `agent/policy.py`. **The allow-list is data,
the refusal is code, and there is a test that a denied tool stays denied.**

Allowed in v1: `read_logs`, `query_traces`, `read_deploys`. Nothing else. No shell, ever.

### 3.3 Checker — `agent/checker.py`

```python
def verify(claims: list[dict], evidence: list[dict]) -> list[dict]:
    """Sets citation_status on each claim by re-reading the locator and comparing sha256.
    Never sets support_label. Pure; no network."""
```

### 3.4 Gate — `agent/gate.py`

```python
def show(run_id) -> Proposal          # builds + fingerprints, opens a 30-minute window
def approve(run_id) -> Approval       # interactive terminal only; refuses without a tty
def release(run_id) -> dict           # recomputes fingerprint; refuses on any difference
```

### 3.5 Exit codes (every entry point)

`0` success · `1` partial · `2` refused (policy or gate) · `3` not ready · `4` check failed

---

## 4. Fault catalogue — `faults/catalogue.json`

```json
{
  "scenario_id": "stale-cache-01",
  "title": "Redis returns a price written before the update",
  "family": "stale-cache",
  "injector": "faults/inject_stale_cache.py",
  "true_cause": "the one-sentence ground truth, written BEFORE any agent run",
  "answerable": true,
  "split": "dev | held-out",
  "deliberate_failure": false
}
```

Rules: ground truth is written **before** the first agent run on that scenario. `split` is assigned
before any tuning and never changed. At least **5** scenarios carry `deliberate_failure: true` —
cases designed to make the agent wrong or over-confident. At least **3** carry `answerable: false` —
the evidence genuinely does not identify a cause, and the correct output is "I don't know yet".

---

## 5. What gets measured

Three numbers, reported separately and never merged:

| Number | Who decides | How |
|---|---|---|
| **citation validity** | code | the checker: does every cited locator resolve to the same bytes |
| **claim support** | a person | scored against `eval/RUBRIC.md`, fixed before the run |
| **diagnosis accuracy** | ground truth | compared with `true_cause` for that scenario |

Also recorded: refused actions, steps used, and abstentions. **"I don't know" counts as correct only
on scenarios labelled `answerable: false` before tuning.** Abstaining on an answerable scenario is
reported separately and never counted as a correct diagnosis.

**Baseline.** The same model, given the same logs, traces and deploy history in one prompt, with no
loop, no tools and no checker. This compares the whole agent workflow against a single-prompt read of
the same evidence. It does **not** isolate the loop alone, and no document may claim it does.

---

## 6. The controlled failure

Predicted in `packet/premortem.md` before it is built: **a person approves fix A, the evidence under
it changes, and the system must refuse to release.** Triggered on purpose by
`python3 -m tracecase change-demo <run_id>`, which plants a change in a cited log line inside a copy
of the run. The independent check is the fingerprint recomputation in `gate.release`. Recovery is a
fresh collection, a fresh proposal and a fresh approval, all recorded.

---

## 7. Definition of done, per module

A module is done when: it matches this contract; it has tests that run offline and deterministically;
every artifact it writes is under `evidence/` or `results/`; and `python3 -m unittest` passes from a
clean checkout with no key set.
