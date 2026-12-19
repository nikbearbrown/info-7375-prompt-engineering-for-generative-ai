# Evidence

For each claim TraceCase makes about itself: the command that demonstrates it, and what the command
actually printed. Every command below was executed on 2026-12-16. No output is paraphrased,
reconstructed or predicted. Where something failed, the failure is here with its real error and exit
code.

## 0. How to read this, and one caveat about the count

**Four kinds of evidence, never blurred.** Every observation carries exactly one label:

| Label | What it means |
|---|---|
| **CODE INSPECTION** | Read from the source. No program was run. Establishes what the code is written to do, not that it does it. |
| **FIXTURE OUTPUT** | A program ran against committed fixtures or synthetic scenarios. Deterministic. Says nothing about a real service or a real model. |
| **MODEL OUTPUT** | Text produced by a language model. **There is none in this document** — every "model turn" below is a replayed hand-written transcript, labelled FIXTURE OUTPUT because that is what it is. *(This row said "none in this project" until 2026-12-19; see the correction below.)* |
| **HUMAN OBSERVATION** | A person looked at something and reports what they saw. Carries a judgement that no program made. |

The distinction that matters most here is the third. `evidence/transcripts/stale-cache-01.json`
contains six turns that look like model replies. Its own `note` field reads: *"HAND-WRITTEN, not a
recording of a live model."* So every agent run in this document is FIXTURE OUTPUT.

> **Corrected 2026-12-19.** The MODEL OUTPUT row said *"There is none in this project,"* and the
> paragraph above used to end *"The row **MODEL OUTPUT is empty for this entire project** and will
> stay empty until someone runs with `--adapter anthropic` and an API key."* **Both are now false
> as statements about the project**, and both remain true as statements about *this document*.
>
> MODEL OUTPUT exists: on 2026-12-17 an `ollama` adapter was added
> ([../docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-006) and all 18 scenarios were run
> against a local `qwen2.5:7b`. **60 of the 61 manifests under `evidence/runs/` record
> `"model_adapter": "ollama"`** with non-zero call counts. The prediction about *which* adapter
> would end the drought was also wrong: `--adapter anthropic` has still never been used.
>
> **Nothing below this line changes.** Every command in this document was run on 2026-12-16, before
> any of that, and every agent run shown here is still a replay of the hand-written transcript —
> still FIXTURE OUTPUT, correctly labelled. The project's reported numbers do not come from this
> document; they come from `results/*-scored.json` and
> [../eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md). §9 carries the same reconciliation for the
> three summary rows it affects.

**Paths used below.**

```
PROJ=.../fall-2026/ashwin-t/final-project          the repository checkout
WORK=/tmp/.../freshclone/final-project             a cp -R copy of PROJ, made 2026-12-16T23:04:22Z
OUT=/tmp/.../out                                   --evidence-root for demonstration runs
```

Runs that write files were done in `WORK` so that `PROJ`'s own `evidence/` was not modified. Every
one of them reproduces in `PROJ` by dropping `--evidence-root`.

**The repository changed under this document while it was being written.** Another workstream was
editing and committing to the same project throughout. Every measurement below is therefore stamped
with the time it was taken. The test suite grew by 170 tests in fourteen minutes:

| Time (UTC) | `python3 -m unittest` from the project folder | Note |
|---|---|---|
| 2026-12-16T23:04:33Z | `Ran 369 tests ... OK` (exit 0) | `tests/` held 12 modules |
| 2026-12-16T23:09:47Z | `Ran 459 tests ... OK` (exit 0) | `tests/test_claimcheck.py` (81 tests) had appeared |
| 2026-12-16T23:10:06Z | `Ran 459 tests ... OK` (exit 0) | the per-module breakdown in §1 is this one |
| 2026-12-16T23:18:03Z | `Ran 524 tests ... OK` (exit 0) | |
| 2026-12-16T23:18:36Z | `Ran 539 tests ... FAILED (errors=6)` (exit 1) | **red** — see below |
| 2026-12-16T23:18:49Z | `Ran 539 tests ... OK` (exit 0) | green again, 13 seconds later |

The red measurement is reported rather than dropped. All six errors were the same
`NameError: name 'datetime' is not defined` in `tests/test_baseline.py::TestTimestampShape`, from a
file caught half-saved mid-edit; the next run, thirteen seconds later, was green. That is an artifact
of reading a working tree someone else is typing into, not a defect in the project — but a document
that only reported the green runs would be selecting its evidence.

Three findings in this document were **overtaken by those edits** and are marked where they appear
(§1, and the summary in §9). Everything else — every digest, exit code and record count below — was
re-verified at 23:18 against the changed code and still reproduces byte for byte.

---

## 1. The suite

### Claim: `python3 -m unittest` passes from a clean checkout with no key set (CONTRACT §7)

**FIXTURE OUTPUT.** Run from the project folder, `ANTHROPIC_API_KEY` not set, Docker daemon down,
no network needed.

```
$ cd $PROJ && python3 -m unittest            # 2026-12-16T23:10:06Z
.....................................  (459 dots)
----------------------------------------------------------------------
Ran 459 tests in 1.159s

OK
(exit 0)
```

```
$ cd $PROJ && python3 -m unittest            # 2026-12-16T23:18:49Z, the last measurement
----------------------------------------------------------------------
Ran 539 tests in 1.371s

OK
(exit 0)
```

Per module, from the verbose run at 23:10:06Z (the 539-test state was not broken down):

| Module | Tests |
|---|---|
| `tests.test_claimcheck` | 81 |
| `tests.test_gate` | 66 |
| `tests.test_loop` | 52 |
| `tests.test_harness` | 46 |
| `tests.test_tools` | 41 |
| `tests.test_checker` | 34 |
| `tests.test_catalogue` | 32 |
| `tests.test_fingerprint` | 32 |
| `tests.test_baseline` | 26 |
| `tests.test_service_shapes` | 23 |
| `tests.test_policy` | 16 |
| `tests.test_canon` | 7 |
| `tests.test_suite_is_discoverable` | 3 |
| **Total** | **459** |

### Claim: it must be run from the project folder

**FIXTURE OUTPUT, 2026-12-16T23:04:48Z.**

```
$ cd $PROJ/.. && python3 -m unittest
----------------------------------------------------------------------
Ran 0 tests in 0.000s

OK
(exit 0)
```

Exit 0 and `OK` on zero tests. A reader who does not check the count is told nothing and believes
they were told everything.

**FIXTURE OUTPUT, 2026-12-16T23:18:26Z — this changed mid-session.** The same command now:

```
$ cd $PROJ/.. && python3 -m unittest
----------------------------------------------------------------------
Ran 0 tests in 0.000s

NO TESTS RAN
(exit 5)
```

**HUMAN OBSERVATION.** Someone fixed this while this document was being written, and the fix is the
right one: `NO TESTS RAN` and a non-zero exit cannot be mistaken for a pass, where `OK` and exit 0
could be. Both measurements are kept because the earlier one is the reason the warning is in
`artifact.md` at all, and because a reader on an older checkout will see the silent version.

### Claim: `eval/README.md` — "72 tests, offline and deterministic"

**FIXTURE OUTPUT.** Reproduced exactly.

```
$ python3 -m unittest tests.test_harness tests.test_baseline -q
----------------------------------------------------------------------
Ran 72 tests in 0.111s

OK
(exit 0)
```

### A claim that did not reproduce at 23:05, and does reproduce at 23:18

**FIXTURE OUTPUT, 2026-12-16T23:05:41Z.** `tests/test_suite_is_discoverable.py` asserts both
invocations find the same tests, and its own docstring names this command. Under this command the
suite failed.

```
$ cd $PROJ && python3 -m unittest discover -s tests
ERROR: test_default_discovery_finds_the_suite (test_suite_is_discoverable.SuiteIsDiscoverable)
`python3 -m unittest` from the project root must find the tests.
----------------------------------------------------------------------
Traceback (most recent call last):
  File ".../tests/test_suite_is_discoverable.py", line 51, in test_default_discovery_finds_the_suite
    suite = unittest.defaultTestLoader.discover(PROJECT_ROOT, pattern="test*.py")
  File ".../python3.9/unittest/loader.py", line 346, in discover
    raise ImportError('Start directory is not importable: %r' % start_dir)
ImportError: Start directory is not importable: '.../ashwin-t/final-project'

----------------------------------------------------------------------
Ran 369 tests in 1.353s

FAILED (errors=1)
(exit 1)
```

**HUMAN OBSERVATION.** The failure was an artifact of the test, not of the project layout.
`discover -s tests` puts `tests/` on `sys.path` as the top-level directory, so when
`test_default_discovery_finds_the_suite` then asked the loader to discover from the project root,
the loader no longer regarded the project root as importable. The same test passed under
`python3 -m unittest` and under `python3 -m unittest tests.test_suite_is_discoverable`: the project
worked, and the self-check contradicted itself under one of the two invocations it is written to
defend. (The count reads 369 because this was measured before the suite grew.)

**FIXTURE OUTPUT, 2026-12-16T23:18:26Z — fixed mid-session.**

```
$ cd $PROJ && python3 -m unittest discover -s tests
----------------------------------------------------------------------
Ran 531 tests in 1.363s

OK
(exit 0)

$ python3 -m unittest -v tests.test_suite_is_discoverable
test_default_discovery_finds_the_suite ... ok
test_explicit_discovery_finds_the_suite ... ok
test_the_tests_package_is_importable ... ok

Ran 3 tests in 0.102s

OK
```

The failing run is left in this document rather than deleted. It was real when it was taken, and a
packet that quietly replaced a red result with a later green one would be doing the thing this
project is written to make impossible.

---

## 2. The allow-list refusal

### Claim: the allow-list is data, the refusal is code, and a denied tool stays denied (CONTRACT §3.2)

**CODE INSPECTION.** `agent/policy.py` holds `ALLOW_LIST` as a plain dict literal with three
entries and no behaviour. The single decision point is `check_tool(name)`, which raises
`ToolRefused` when the name is not a key, and raises it again when an entry is not `read_only`.
`agent/tools/__init__.py::load_module` routes through `check_tool` *before* `importlib`, and then
re-checks the imported module's own `NAME` and `READ_ONLY`. There is no `if name == "..."` chain
anywhere in the refusal path. `ToolRefused.exit_code` is `2`.

**FIXTURE OUTPUT.** The refusal, at the command line:

```
$ python3 -m agent tools --call run_shell --args '{"cmd": "ls"}'
REFUSED: tool 'run_shell' refused: not in the v1 allow-list ('query_traces', 'read_deploys', 'read_logs')
(exit 2)

$ python3 -m agent tools --call write_logs --args '{}'
REFUSED: tool 'write_logs' refused: not in the v1 allow-list ('query_traces', 'read_deploys', 'read_logs')
(exit 2)
```

### Claim: matching is strict — no normalisation, no fuzzy match

**FIXTURE OUTPUT.** An allowed name with a trailing space is a different string and is refused.

```
$ python3 -m agent tools --call 'read_logs ' --args '{}'
REFUSED: tool 'read_logs ' refused: not in the v1 allow-list ('query_traces', 'read_deploys', 'read_logs')
(exit 2)
```

An allowed name, for contrast:

```
$ python3 -m agent tools --call read_deploys \
    --args '{"run_dir": "tests/fixtures/run-stale-cache-01", "observed_at": "2026-12-16T23:10:00Z"}'
[
  {
    "evidence_id": "ev-0001",
    "kind": "deploy_event",
    "source": "service/api",
    "locator": { "deploy_id": "dp-0005" },
    "observed_at": "2026-12-16T23:10:00Z",
    "content": "{\"change\":\"add checkout idempotency key\",\"deploy_id\":\"dp-0005\",\"service\":\"api\",\"ts\":\"2026-12-13T09:12:00Z\",\"version\":\"1.3.9\"}",
    "sha256": "0f6d90dc38c49d99e4c0adde0dfbb608734a37e95f2ec17fcf85c95dfc5575c3"
  },
  ... 3 records total ...
]
(exit 0)
```

### Claim: a refusal inside a run is recorded and dominates the exit code

**FIXTURE OUTPUT.** Replaying `tests/fixtures/transcripts/denied-tool.json`, in which the first turn
reaches for `run_shell`:

```
$ python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 --scenario-id stale-cache-01 \
    --run-id packet-denied --transcript tests/fixtures/transcripts/denied-tool.json \
    --evidence-root $OUT --quiet
(exit 2)

manifest: stop_reason: insufficient_evidence | exit_code: 2 | steps: 3
  tool=run_shell      allowed=False
  tool=read_deploys   allowed=True
```

The run was not aborted — it went on and used an allowed tool — but the refusal is in `tool_calls`
with `allowed: false` and the run exits 2, not 0. `agent/loop.py::_exit_code` makes a refusal
dominate on purpose, so an operator cannot miss it.

### Supporting tests

**FIXTURE OUTPUT.** `python3 -m unittest -v tests.test_policy` → `Ran 16 tests ... OK`, including
`TestDeniedToolStaysDenied.test_denied_stays_denied_when_asked_repeatedly`,
`test_dispatch_refuses_and_never_imports_the_module`,
`test_a_non_read_only_entry_is_refused_even_if_allow_listed` and `test_cli_refusal_exits_two`.

---

## 3. A full agent run on a real scenario

### Claim: the loop investigates, collects evidence with locators, and stops when code says it may

**FIXTURE OUTPUT.** The run, in full, is pasted in
[`artifact.md` §4.2](artifact.md#42-investigate-one-run-folder). Summary of what it produced:

| | |
|---|---|
| scenario | `stale-cache-01` |
| adapter that ran | `replay` |
| `runtime_model_calls` | `0` |
| steps used | 6 of a budget of 12 |
| tool calls | 5, all `allowed: true` |
| evidence records | 8 |
| stop reason | `supported` |
| exit code | 0 |

The eight records and their locators:

```
ev-0001 deploy_event {"deploy_id": "dp-0005"}
ev-0002 deploy_event {"deploy_id": "dp-0006"}
ev-0003 deploy_event {"deploy_id": "dp-0007"}
ev-0004 log_line     {"file": "logs/api.log", "line": 7}
ev-0005 log_line     {"file": "logs/api.log", "line": 2}
ev-0006 log_line     {"file": "logs/api.log", "line": 5}
ev-0007 trace_span   {"trace_id": "9f3a1c77d2b44e01", "span_id": "a2"}
ev-0008 log_line     {"file": "logs/worker.log", "line": 2}
```

The four claims it concluded with, from `claims.json`, every one of them citing by locator:

```
cl-001 "Deploy dp-0007 raised the price cache TTL to 3600s and removed invalidate-on-write."
        cites ev-0003
cl-002 "The worker applied the new price for sku-884 but skipped cache invalidation."
        cites ev-0008
cl-003 "Checkout read price:sku-884 from cache at an age far beyond the previous 60s TTL."
        cites ev-0006, ev-0007
cl-004 "Order ord-5521 was charged 19.99 against a catalog price of 24.99."
        cites ev-0004
```

All four carry `citation_status: "missing"` and `support_label: null` as written by the loop. Those
are placeholders, not verdicts — §4 and §8 below.

**HUMAN OBSERVATION.** The diagnosis this run reaches is a correct reading of the fixture, and it
is not a finding about the agent. The six turns that produced it were typed by a person who already
knew the answer. A run whose reasoning was written by the same workstream that wrote the fixture
demonstrates the *plumbing*, not the *diagnosis*.

### Claim: "the model does not get to say the run is over" (`agent/loop.py`, rule 1)

**CODE INSPECTION.** A `conclude` from the model is run through `supported(claims, evidence)` — a
pure function with no model and no I/O. It returns `False` unless there are claims, at least
`DEFAULT_MIN_EVIDENCE = 2` distinct evidence records, every claim has non-empty text, every claim
cites something, and every cited id is in what *this run* collected. On `False` the loop records
`accepted: false` with the reason and continues.

**FIXTURE OUTPUT.** Replaying `premature-done.json`, where every turn says "done":

```
$ python3 -m agent run ... --transcript tests/fixtures/transcripts/premature-done.json \
    --step-budget 5 --run-id packet-premature
(exit 1)

stop_reason: step_budget | steps_used: 5 / 5 | exit: 1
  step 1 kind=conclude accepted=False err=conclusion rejected: only 0 evidence records; need 2
  step 2 kind=conclude accepted=False err=conclusion rejected: only 0 evidence records; need 2
  step 3 kind=conclude accepted=False err=conclusion rejected: only 0 evidence records; need 2
  step 4 kind=conclude accepted=False err=conclusion rejected: only 0 evidence records; need 2
  step 5 kind=conclude accepted=False err=conclusion rejected: only 0 evidence records; need 2
```

Five claims of completion, five rejections, no proposal, exit 1.

### Claim: a conclusion citing evidence the run never collected is rejected

**FIXTURE OUTPUT.** This one is unplanned and therefore worth more than the fixture above. Replaying
the `stale-cache-01` transcript against a *different* scenario folder, so its citations do not line
up:

```
$ python3 -m agent run --run-dir faults/scenarios/slow-query-01 --scenario-id slow-query-01 \
    --run-id packet-wrong-scenario --evidence-root $OUT --quiet
(exit 1)

stop_reason: step_budget | steps: 12 | evidence: 2 | exit: 1
  step 1  tool_call  None
  step 2  tool_call  None
  step 3  tool_call  None
  step 4  tool_call  FileNotFoundError: trace not found: .../faults/scenarios/slow-query-01/traces/9f3a1c77d2b44e01.json
  step 5  tool_call  None
  step 6  conclude   conclusion rejected: claim cl-001 cites unknown evidence ['ev-0003']
  step 7  noop       transcript .../evidence/transcripts/stale-cache-01.json exhausted after 6 turns
  ... steps 8-12 the same ...
```

A confident, well-formed conclusion whose citations do not resolve to collected evidence was
refused, the run burned its budget, and it exited 1 with no proposal. It produced no answer rather
than a wrong one.

### Claim: abstention is a legitimate outcome

**FIXTURE OUTPUT.**

```
$ python3 -m agent run ... --transcript tests/fixtures/transcripts/abstain.json --run-id packet-abstain
(exit 1)
stop_reason: insufficient_evidence | exit_code: 1 | proposal_id: None
```

`proposal_id: null`, never a made-up id. Exit 1, not 0: the agent declined, which is not the same
as succeeding.

---

## 4. The checker verifying citations

### Claim: the checker re-reads each cited locator and compares sha256 (CONTRACT §3.3)

**CODE INSPECTION.** `agent/checker.py::verify` builds an index of the evidence, then for each
claim resolves every cited record's locator from disk — line N of a log file, a span inside a trace
file, an entry in `deploys.json` — hashes the result, and compares with the `sha256` frozen in the
record. Three outcomes, ranked `missing` > `mismatched` > `verified`, worst wins. Log lines are read
in binary and split on `b"\n"` so line endings cannot mask a change. Spans and deploy entries have
no byte range of their own, so they are compared through the one canonical JSON spelling in
`agent/canon.py`, which `tests/test_canon.py` pins against every other implementation.

**CODE INSPECTION.** `verify` never writes `support_label`. It copies the claim, sets
`citation_status`, and only *creates* `support_label` as `null` when the key is absent. No branch
assigns a label.

**FIXTURE OUTPUT.** Against the `packet-demo` run folder:

```
$ python3 -c 'import json; from agent import checker
root = ".../runs/packet-demo"
claims = json.load(open(root + "/claims.json")); evidence = json.load(open(root + "/evidence.json"))
for c in checker.verify(claims, evidence, root=root):
    print(c["claim_id"], c["citation_status"], c["cites"], repr(c["support_label"]))'

cl-001  verified     cites=ev-0003            support_label=None
cl-002  verified     cites=ev-0008            support_label=None
cl-003  verified     cites=ev-0006,ev-0007    support_label=None
cl-004  verified     cites=ev-0004            support_label=None
(exit 0)
```

Four verified, and `support_label` is still `None` on all four after the checker ran.

### Claim: a fabricated citation is caught

**FIXTURE OUTPUT.** The same call with one extra claim citing `ev-0044`, an id this run never
collected (the case `eval/RUBRIC.md` Example 5 describes):

```
cl-001  verified
cl-002  verified
cl-003  verified
cl-004  verified
cl-999  missing
```

### Claim: verified citations say nothing about whether the claim is true

**HUMAN OBSERVATION.** This is the project's central point and it is visible in the run above.
`cl-003` says *"Checkout read `price:sku-884` from cache at an age far beyond the previous 60s
TTL"* and cites `ev-0006` (a log line) and `ev-0007` (a span). The checker reports `verified`: those
bytes are really there and really unchanged. Whether they support the sentence — in particular the
scope word and the comparison against a *previous* TTL — is a `support_label`, it is scored by a
person against `eval/RUBRIC.md`, and **nobody has scored it**. `eval/labels/` contains only
`TEMPLATE.label.json` and `_HOW-TO-SCORE.md`. So the honest statement about this run is: four of
four citations verified by code; zero of four claims judged by anyone.

### Supporting tests

**FIXTURE OUTPUT.** `python3 -m unittest tests.test_checker` → `Ran 34 tests ... OK`, including
`CONTRACT §2.2: support_label is never set by code` and
`Citation validity must not leak into claim support.`

---

## 5. The gate building a fingerprint

### Claim: `show` builds and fingerprints the proposal, and refuses first if citations already fail

**CODE INSPECTION.** `agent/gate.py::show` calls `_recompute`, which re-reads `draft.json`,
`evidence.json` and `claims.json` and derives two digests from disk *as it stands now*:
`evidence_version` over the cited locators' live bytes, and `world_version` over every `deploy_id`
in `deploys/deploys.json` in file order. It then runs `checker.verify` and raises with exit 4 if any
claim the proposal names is not `verified` — before a person is ever shown anything. Only then does
it write `proposal.json` and log a `show` event with a 30-minute window.

**CODE INSPECTION.** `agent/fingerprint.py` pins the byte encoding the contract leaves open: a
version-tagged domain label per hash, and every field written as `len\n` followed by its bytes, so
that two different proposals cannot collide by concatenation. The fingerprint label is
`tracecase/fingerprint/v2` — bumped by C-001 — so a v1 fingerprint can never satisfy a v2 check.

**FIXTURE OUTPUT.**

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

### Claim: `approve` refuses without an interactive terminal

**FIXTURE OUTPUT.** Both non-tty channels:

```
$ echo "whatever" | python3 -m agent.gate approve packet-demo
refused: approve needs an interactive terminal; stdin is not a tty (CONTRACT 3.4). Run it yourself in a shell.
(exit 2)

$ python3 -m agent.gate approve packet-demo < /dev/null
refused: approve needs an interactive terminal; stdin is not a tty (CONTRACT 3.4). Run it yourself in a shell.
(exit 2)
```

**HUMAN OBSERVATION, and the honest limit of this document.** The natural way to drive the happy
path from a document like this is to allocate a pseudo-terminal and feed the four answers into it.
That was attempted and **deliberately not completed**: a pty is a tty, so it would have passed the
check, and the resulting `ap-0001.json` would have been an approval with nobody behind it. Writing
one and then citing it here would have been precisely the fabrication the gate exists to prevent.
So the happy path of `approve` is not demonstrated in this packet, and `release` has never succeeded
for any run.

**FIXTURE OUTPUT, 2026-12-14.** At the time this was written the repository held no approval at
all. It holds one now — granted by Ashwin at a terminal on 2026-12-17, then refused twice, as
[gates.md § 0](gates.md) sets out. The paragraph above still stands: `release` has never succeeded,
and the happy path of `approve` is still not scripted. What follows is the state on 2026-12-14:

```
$ ls evidence/approvals/
gate-log.jsonl

$ python3 -c "... print every event in gate-log.jsonl ..."
2026-12-14T16:45:25Z show demo-integration
```

One event, in the whole history of this project: a single `show`. No `approve`, no `release`, and no
`ap-*.json` file anywhere.

```
$ python3 -m agent.gate release packet-demo
refused: no approval on file for pr-0001; run `approve` at a terminal first
(exit 3)
```

Exit 3 — not ready — rather than 2. Nothing is wrong; the step that produces the approval has not
been run.

---

## 6. The invalidation demonstration

CONTRACT §6 names `python3 -m tracecase change-demo <run_id>` as the trigger. **That command does
not exist** — the `tracecase` package is not in the repository (`artifact.md` §7.5). So the change
was planted by hand, which is exactly what the contract says `change-demo` does: *"plants a change
in a cited log line inside a copy of the run."* The copy is `WORK`; `PROJ` was not touched.

### 6.1 A cited log line changes → the citation fails and the fingerprint moves

**FIXTURE OUTPUT.** Line 5 of `logs/api.log` is cited by `cl-003` through `ev-0006`. Before:

```
{"ts": "2026-12-14T18:30:02Z", "level": "info", "service": "api", "msg": "cache hit", "fields": {"key": "price:sku-884", "value": "19.99", "age_s": 2422}}
```

After planting `"age_s": 11` in place of `"age_s": 2422`:

```
{"ts": "2026-12-14T18:30:02Z", "level": "info", "service": "api", "msg": "cache hit", "fields": {"key": "price:sku-884", "value": "19.99", "age_s": 11}}
```

The checker:

```
cl-001  verified
cl-002  verified
cl-003  mismatched      <- the changed line
cl-004  verified
```

The gate's own recomputation, approved values against live state:

```
approved evidence_version : 739af07166eedbd9922724922cc41ee8c974761644b7efcff6c9b2e7dc3e3e6b
current  evidence_version : 1db734e73a67e0b887eb2b4851aed8ef1f4abe0d57d754f404283fe5425608a2
approved world_version    : 31dbf6dfdf6db0483ec453cf8326ae8ffd49573579d6bda03595d23069296207
current  world_version    : 31dbf6dfdf6db0483ec453cf8326ae8ffd49573579d6bda03595d23069296207
approved fingerprint      : d88aa6445f909085b7b268045dad601770ff009e4e340a6652cd510663762d93
current  fingerprint      : 4970a9670f800e60ea53e89c3521cd74fdcb67dd9c2297d42a451ea47edd1a08
match                     : False
```

The evidence version moved, the world version did not, the fingerprint moved. `release` compares
exactly these two values — `current != approval["fingerprint"]` — and refuses.

And the gate will not even re-show the proposal:

```
$ python3 -m agent.gate show packet-demo
refused: citations do not check out: cl-003=mismatched
(exit 4)
```

**FIXTURE OUTPUT.** Restoring the original line restores the fingerprint exactly:

```
current fingerprint: d88aa6445f909085b7b268045dad601770ff009e4e340a6652cd510663762d93
matches proposal   : True
```

### 6.2 C-001 requirement 1 — a deploy nobody cited still invalidates

**FIXTURE OUTPUT.** Appending `dp-0099` to `deploys/deploys.json`, a deploy no claim cites:

```
deploy_ids now: ['dp-0005', 'dp-0006', 'dp-0007', 'dp-0099']

evidence_version moved: False
world_version    moved: True
fingerprint      moved: True
current fingerprint   : 722c428bdb8c69235a42df054b3e4858b81d3e92c6c05cc2cb84a92687766e52
```

This is the case the contract contradicted itself on before C-001: an uncited deploy has no evidence
id, so `evidence_version` cannot see it. `world_version` does, and the fingerprint moves.

### 6.3 C-001 requirement 2 — ordinary log noise does not

**FIXTURE OUTPUT.** Appending an unrelated line to `logs/api.log` (9 lines, from 8):

```
{"ts": "2026-12-16T23:31:00Z", "level": "info", "service": "api", "msg": "health check ok", "fields": {}}

evidence_version moved: False
world_version    moved: False
fingerprint      moved: False
current fingerprint   : d88aa6445f909085b7b268045dad601770ff009e4e340a6652cd510663762d93

$ python3 -m agent.gate show packet-demo
(exit 0)   fingerprint: d88aa6445f909085b7b268045dad601770ff009e4e340a6652cd510663762d93
```

Both halves of C-001 hold: the gate notices what matters and ignores what does not. A gate that
refused on every appended log line would teach people to route around it.

### 6.4 What is demonstrated here, and what is not

**HUMAN OBSERVATION.** Sections 6.1–6.3 show that the fingerprint moves on exactly the changes it
should and not on the ones it should not, computed through `agent.gate._recompute` — the same
function `release` calls, on the same files. What they do **not** show is `release` itself printing
a refusal, because that needs an approval on file and, on 2026-12-16, no human had granted one.

> *Closed 2026-12-19.* One has since been granted. Ashwin approved `dev-stale-cache-01-live-06` at
> a terminal at 2026-12-17T17:10:24Z; `release` then printed a real `fingerprint_changed` refusal
> 74 seconds later and a real `approval_spent` refusal at 2026-12-18T01:38:11Z, the second standing
> even after the original evidence was restored. The gap this paragraph names is the one thing in
> this document that closed by someone doing the thing rather than by a test — see
> [gates.md](gates.md) §9 and `evidence/approvals/gate-log.jsonl`.

The end-to-end path is covered by the suite instead:

```
$ python3 -m unittest -v tests.test_gate.ControlledFailureTests
test_recovery_is_a_fresh_proposal_and_a_fresh_approval ... ok
test_release_is_refused_after_a_cited_line_changes ... ok
test_release_is_refused_after_a_new_deploy_lands
C-001, requirement 1: a deploy nobody cited still invalidates. ... ok
test_release_still_allowed_after_an_uncited_log_line_is_appended
C-001, requirement 2: ordinary log noise must not expire approvals. ... ok
test_the_two_versions_catch_different_things ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.021s

OK
(exit 0)
```

Also passing, in `tests.test_gate.ReleaseTests` and `ExitCodeTests`:
`test_refuses_when_the_action_changed`, `test_refuses_when_the_diagnosis_changed`,
`test_refuses_when_a_cited_span_is_edited`, `test_refuses_when_a_cited_file_disappears`,
`test_refuses_when_the_deploy_log_disappears`, `test_refuses_when_the_deploy_history_is_reordered`,
`test_editing_proposal_json_does_not_help`, `test_release_authorises_but_does_not_apply`,
`test_release_returns_zero_then_two_after_tampering`.

These are FIXTURE OUTPUT from temporary directories, not from a run a person approved. The
difference matters and is not glossed over: **the controlled failure has been demonstrated at the
level of the fingerprint and in the test suite, and never once with a real approval behind it.**

---

## 7. The service, the faults and the toolchain

### Claim: the jar builds with no Maven installed

**FIXTURE OUTPUT.** Covered in [`artifact.md` §6](artifact.md#6-what-runs-without-docker-and-what-needs-it):
clean `./mvnw -q -DskipTests package` → exit 0, no output, 58,685,533-byte jar, 242 entries, 19
classes, Maven 3.9.9 resolved from `~/.m2/wrapper`.

### Claim: the emitters write CONTRACT §2.6 shapes and the agent's tools read them

**FIXTURE OUTPUT.**

```
$ cd service && ./mvnw -q exec:java -Dexec.args="/tmp/.../selfcheck"
run folder: /tmp/.../selfcheck
  logs/api.log      10 lines
  logs/worker.log   4 lines
  traces/           4 files
  deploys/deploys.json written
(exit 0)

$ TRACECASE_SAMPLE_DIR=/tmp/.../selfcheck python3 -m unittest tests.test_service_shapes -q
Ran 23 tests in 0.012s
OK
(exit 0)

$ python3 -m agent tools --call read_logs \
    --args '{"run_dir":"/tmp/.../selfcheck","service":"api","limit":2,"observed_at":"2026-12-16T23:50:00Z"}'
[
  {
    "evidence_id": "ev-0001",
    "kind": "log_line",
    "source": "service/api",
    "locator": { "file": "logs/api.log", "line": 1 },
    "observed_at": "2026-12-16T23:50:00Z",
    "content": "{\"ts\":\"2026-12-16T23:08:35Z\",\"level\":\"info\",\"service\":\"api\",\"msg\":\"service started\",\"fields\":{\"role\":\"api\",\"version\":\"1.4.2\",\"run_dir\":\"/tmp/.../selfcheck\",\"cache_ttl_s\":3600}}",
    "sha256": "d9a5146f2a898128c9f94cf6bbb712f1c3d4a2be2e7cd15a2feb3a92c5ae7496"
  },
  ... 2 records ...
]
(exit 0)
```

This is the only end-to-end link in the project between code a JVM ran and the agent's own reader,
and it holds.

### Claim: the scripts fail cleanly with the daemon down

**FIXTURE OUTPUT.** `bash -n scripts/service-up.sh` → exit 0; `bash -n scripts/service-down.sh` →
exit 0; `./scripts/service-up.sh` → exit 1 with the message quoted in `artifact.md` §6 and nothing
started; `./scripts/service-down.sh` → exit 0; `docker compose up -d` → exit 1,
`unable to get image 'postgres:16-alpine': Cannot connect to the Docker daemon`.

### Claim: the generator is deterministic, and the catalogue's counts are real

**FIXTURE OUTPUT.**

```
$ python3 faults/generate.py --list
(18 scenario ids, one per line)
(exit 0)

$ python3 faults/generate.py --all --check
deterministic: 18 scenario(s) byte-identical across rebuilds
(exit 0)
```

Every self-reported number in `faults/README.md`, recounted from the files on disk:

| `faults/README.md` says | Counted | Agrees |
|---|---|---|
| 18 scenarios | 18 | yes |
| 11 `dev`, 7 `held-out` | 11 / 7 | yes |
| 5 `deliberate_failure: true` | 5 | yes |
| 3 `answerable: false` | 3 | yes |
| 12,862 log lines | 12,862 | yes |
| 66 spans across 23 traces | 66 / 23 | yes |
| 29 deploy events | 29 | yes |

**HUMAN OBSERVATION.** Everything under `faults/scenarios/` is synthetic — written by
`faults/generate.py`, never emitted by a running service. `faults/README.md` says so in a banner at
the top. No number derived from those folders is a measurement of a real system.

---

## 8. The evaluation, and what it currently shows

### Claim: the harness reports three numbers and never merges them

**CODE INSPECTION.** `eval/harness.py` reports citation validity (code), claim support (read from
`eval/labels/`, never computed) and diagnosis (six separate counts). There is no composite score
anywhere in the text report or the JSON, and the per-case sensitivity caveat is printed first.

**FIXTURE OUTPUT.** Held-out split, with a baseline arm generated in the same session:

```
$ python3 eval/harness.py --split held-out --baseline /tmp/.../baseline \
    --out /tmp/.../eval-held-out.json --now 2026-12-16T23:45:00Z
TraceCase evaluation — harness-v1 (rubric rubric-v1)
split: held-out   scenarios in set: 7   generated_at: 2026-12-16T23:45:00Z

! This set holds 7 scenario(s). One case moves any rate by 14.3 percentage points, so differences of a case or two between arms are noise. Read the separate counts, not a ratio.
! Anything shown as 'unscored' has not been scored by anyone. It is not a pass.
! The baseline has no checker, so it has no citation validity at all; 'unchecked' is not 'valid'.

ARM: agent   runs found: 0 of 7 scenarios
1. CITATION VALIDITY   UNCHECKED — no run in this arm went through the checker.
2. CLAIM SUPPORT       claims total 0
3. DIAGNOSIS           correct 0 · incorrect 0 · abstained(unanswerable) 0 · abstained(answerable) 0
                       unscored 0 · no run for the scenario 7

ARM: baseline   runs found: 7 of 7 scenarios
1. CITATION VALIDITY   UNCHECKED — runs with no checker: 7
2. CLAIM SUPPORT       claims total 0
3. DIAGNOSIS           correct 0 · incorrect 3 · abstained 0 / 0 · unscored 4 · no run 0
ALSO RECORDED          refused tool calls 0 · steps 7 over 7 runs
(exit 1)
```

Exit 1, which `eval/README.md` names as the normal state of an unfinished scoring pass.

**HUMAN OBSERVATION — the honest reading of that report.** It is not a result. There is **no
evaluated agent arm at all**: zero of seven held-out scenarios have an agent run. The only agent run
in the repository is `demo-integration`, on a `dev` scenario. So the project has produced no
diagnosis-accuracy number, no claim-support number, and no agent-versus-baseline comparison.
Anything in this packet that reads like a score would be invented.

### A claim I could NOT reproduce: the baseline arm is meaningful offline

**FIXTURE OUTPUT.** `eval/baseline.py` ran successfully over all 18 bundles (exit 0) — but the
replay adapter has exactly one transcript, written for the agent loop on one scenario, so every
baseline "diagnosis" is the adapter reporting that it ran out of turns:

```
baseline stale-cache-01-baseline (scenario stale-cache-01) -> .../stale-cache-01-baseline.json
   adapter: replay   model calls: 0   prompt chars: 154913
   diagnosis: {"note": "transcript .../evidence/transcripts/stale-cache-01.json exhausted after 6 turns"}
   abstained: False (no abstention marker in diagnosis)
```

Identical for all 18. The `incorrect: 3` in the report above is not a judgement of the baseline's
reasoning: those three are the `answerable: false` held-out scenarios, which rule D4 marks incorrect
in code for any confident answer, and the harness read an exhaustion note as a confident answer. The
baseline arm is machinery that runs, with nothing in it. It becomes a real arm only with an API key.

### A discrepancy worth recording

**FIXTURE OUTPUT.** For the one checked-in agent run, the harness and the checker disagree:

```
$ python3 eval/harness.py --split all ...
ARM: agent   runs found: 1 of 18 scenarios
1. CITATION VALIDITY
   claims with citations checked : 4
   verified                      : 0
   missing                       : 4
   verified over all claims      : 0 of 4
   status came from              : claims on disk
2. CLAIM SUPPORT   UNSCORED (nobody has judged) : 4
```

```
$ python3 -c '... checker.verify on evidence/runs/demo-integration ...'
claims.json citation_status as stored: ['missing', 'missing', 'missing', 'missing']
checker.verify() verdict            : ['verified', 'verified', 'verified', 'verified']
```

**HUMAN OBSERVATION.** Not a bug in either component, but a trap for anyone quoting the report.
`agent/loop.py` writes `citation_status: "missing"` as a *placeholder* meaning "not checked yet"
(§2.2 keys must be present). The harness only falls back to calling the checker when the statuses on
disk are *empty*, and `"missing"` is not empty, so it takes the placeholder at face value and
reports `status came from: claims on disk`. Reading `0 of 4 verified` as a citation-validity result
for that run would be wrong: run the checker and all four verify. Quote the checker, or quote the
harness only when `status came from` reads `agent.checker.verify()`.

### Also FIXTURE OUTPUT, incidentally

The `demo-integration` run — the only committed agent run — hit a tool error at step 4:

```
step 4 kind=tool_call tool=query_traces err=FileNotFoundError: trace not found: .../faults/scenarios/stale-cache-01/traces/9f3a1c77d2b44e01.json
```

It was run against `faults/scenarios/stale-cache-01/`, whose trace file is `531f17a640ff5bbe.json`,
while the hand-written transcript asks for `9f3a1c77d2b44e01` — the trace id in
`tests/fixtures/run-stale-cache-01/`. The loop absorbed the error (one of a tolerated two),
continued, and still reached a supported conclusion from the remaining evidence. Correct behaviour,
and a demonstration that the one committed run is a plumbing exercise against a fixture-shaped
transcript rather than an investigation.

---

## 9. Summary: claims, and whether they held

| Claim the project makes | Evidence kind | Reproduced? |
|---|---|---|
| Suite passes offline with no key, no network, no Docker | FIXTURE OUTPUT | Yes — 539 tests OK, exit 0 at 23:18:49Z (and at four earlier counts) |
| Suite must be run from the project folder | FIXTURE OUTPUT | Yes — from the parent, `Ran 0 tests ... OK` exit 0 at 23:04, `NO TESTS RAN` exit 5 at 23:18 after a mid-session fix |
| `eval/README.md`: 72 harness + baseline tests | FIXTURE OUTPUT | Yes — exactly 72 |
| `python3 -m unittest discover -s tests` finds the same tests | FIXTURE OUTPUT | **No at 23:05** (1 error, exit 1); **yes at 23:18** after a mid-session fix |
| Allow-list refusal exits 2, strictly, for any non-listed name | FIXTURE OUTPUT | Yes |
| A refusal inside a run dominates the exit code | FIXTURE OUTPUT | Yes — exit 2 |
| The loop rejects a conclusion the code cannot support | FIXTURE OUTPUT | Yes — twice, one unplanned |
| Checker verifies by re-reading locators; never sets `support_label` | CODE INSPECTION + FIXTURE OUTPUT | Yes |
| `gate show` builds a fingerprint; refuses (4) on broken citations | FIXTURE OUTPUT | Yes |
| `gate approve` refuses without a tty (2) | FIXTURE OUTPUT | Yes |
| `gate release` refuses with no approval (3) | FIXTURE OUTPUT | Yes |
| A cited line changing moves the fingerprint | FIXTURE OUTPUT | Yes |
| C-001 req 1: an uncited deploy moves it | FIXTURE OUTPUT | Yes |
| C-001 req 2: uncited log noise does not | FIXTURE OUTPUT | Yes |
| `release` printing a refusal end to end | — | **Not demonstrated on 2026-12-16** — needs a human approval; covered only by tests. **Demonstrated 2026-12-17/18:** a real approval, then `fingerprint_changed`, then `approval_spent` — [gates.md](gates.md) §9 |
| CONTRACT §6's `python3 -m tracecase change-demo` | CODE INSPECTION | **Not implemented on 2026-12-16** — no `tracecase` package existed. **Implemented since:** `tracecase/changedemo.py`, with `--restore` and `--status` |
| Generator determinism, 18 scenarios | FIXTURE OUTPUT | Yes |
| All seven counts in `faults/README.md` | FIXTURE OUTPUT | Yes, all seven |
| Jar builds with no Maven installed | FIXTURE OUTPUT | Yes |
| Emitters write §2.6 shapes the agent can read | FIXTURE OUTPUT | Yes |
| Scripts fail cleanly with the daemon down | FIXTURE OUTPUT | Yes |
| Any Redis path, the worker role, any container | — | **Unverified on 2026-12-16**, and the reason given — *"cannot be verified on this machine"* — turned out to be wrong. **All verified 2026-12-19** in Docker: [../docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md) |
| Any live model behaviour | — | **Never run as of 2026-12-16.** **Run since:** 18 scenarios against a local `qwen2.5:7b` through the `ollama` adapter; still never against a hosted API |
| Any claim-support or diagnosis-accuracy number | — | **Did not exist on 2026-12-16.** **Both exist now and both passes are closed:** 35 of 35 claims labelled, 30 of 30 diagnosis verdicts recorded — and the result is poor: 1 correct of 22 on dev, 0 of 14 held out ([../eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md)) |

**The last five rows were corrected on 2026-12-19 and nothing above them moved.** Each one stated a
true fact about 2026-12-16 that had since stopped being true about the project. The dated column
is the point of this document: a row that said "Never run" in the present tense was making a claim
this document has no standing to make, because this document is a record of one day.
