# The plan of operation

How TraceCase proceeds from a run folder to an authorised action: the steps, what each one depends
on, the evidence that sits on each edge, and every way the system can stop or refuse.

This is the system's plan, not a project schedule. Every step, condition and exit code below is read
out of `agent/loop.py`, `agent/policy.py`, `agent/checker.py` and `agent/gate.py` as they stand, and
every "demonstrated by" points at a command and its real output in
[`evidence.md`](evidence.md). The code was read, and the commands were run, on 2026-12-16 between
23:04Z and 23:19Z; another workstream was editing the same files throughout, and every digest and
exit code cited here was re-verified at 23:18Z against the changed code.

---

## 1. The steps

```
  (0) a run folder exists:  logs/  traces/  deploys/        CONTRACT §2.6
        |
        v
  (1) LOOP                  agent/loop.py::run
        observe -> decide -> act -> record, under two budgets
        |  writes evidence.json, claims.json, steps.json, manifest.json
        |  and draft.json only if it stopped at "supported"
        |  and a copy of logs/ traces/ deploys/ into the run folder
        v
  (2) CHECK                 agent/checker.py::verify
        re-read every cited locator, compare sha256, set citation_status
        |
        v
  (3) SHOW                  agent/gate.py::show
        refuse if any cited claim is not verified      -> exit 4
        else fingerprint over diagnosis + action
                            + evidence_version + world_version
        write proposal.json, open a 30-minute window
        |
        v
  (4) APPROVE               agent/gate.py::approve        A PERSON, AT A TERMINAL
        name, 12 fingerprint characters, a statement, the word APPROVE
        write ap-NNNN.json, open a second 30-minute window
        |
        v
  (5) RELEASE               agent/gate.py::release
        recompute the fingerprint from live state
        differs for any reason                          -> exit 2, nothing released
        else write release.json with "applied": false
```

Step 5 **authorises**; it never acts. v1's tools are read-only and there is no shell (CONTRACT
§0.4, §3.2), so applying the fix is a human's job and the release record says so in its own `note`
field.

---

## 2. Dependencies, and the evidence on each edge

Every edge carries something checkable. That is the design: a step may only proceed on an artifact
the previous step actually wrote, never on an assertion that it ran.

| Edge | What must exist | What is checked on it | If the check fails |
|---|---|---|---|
| 0 → 1 | `--run-dir` is a directory | `os.path.isdir` in `agent/__main__.py` | exit 3, nothing written |
| 1 → 1 | a tool name from the model | `policy.check_tool` — name is a key of `ALLOW_LIST`, and the entry is `read_only` | refusal recorded in `tool_calls` with `allowed: false`; loop continues; run will exit 2 |
| 1 → 1 | an allowed tool actually dispatched | `tools.load_module` re-checks the module's own `NAME` and `READ_ONLY` after import | `ToolRefused`, same handling |
| 1 → 2 | a `conclude` from the model | `loop.supported(claims, evidence)` — ≥1 claim, ≥2 distinct evidence records, every claim has text, every claim cites, every cited id was collected **by this run** | conclusion rejected, reason journalled, loop continues |
| 1 → 3 | `draft.json`, `claims.json`, `evidence.json` | `gate._state` reads all three and requires `diagnosis`, `action`, `claims` on the draft | exit 3 if a file is missing, exit 4 if it is malformed |
| 2 → 3 | claims and evidence | `checker.verify` re-resolves every cited locator from disk and compares sha256 | exit 4 — the person is never shown a proposal whose citations are already broken |
| 3 → 4 | `proposal.json` with a fingerprint | `built_at + 30 minutes` has not passed; the typed 12 characters match | exit 2 |
| 4 → 5 | `ap-NNNN.json` for this `run_id` and `proposal_id` | the approval exists; its own window has not closed | exit 3 if no approval, exit 2 if expired |
| 5 | live state | fingerprint recomputed from disk equals the approved fingerprint | exit 2, `release.json` not written, refusal logged |

Two things never cross these edges:

- **`support_label` never comes from code.** The loop writes it as `null`, the checker copies it
  through untouched, and `eval/harness.py` reads it from `eval/labels/`. If a claim has no human
  label it is reported `unscored`, which is not a pass.
- **Nothing is cached across the gate.** `show` and `release` both call the same `_recompute`, which
  re-reads the files every time. A value sitting in `proposal.json` is never trusted — which is why
  editing `proposal.json` does not help (`tests.test_gate.ReleaseTests.test_editing_proposal_json_does_not_help`).

---

## 3. The stop paths

`agent/loop.py::STOP_REASONS` is a closed set of exactly five, asserted against the manifest before
it is written. There is no sixth, and no `None`.

| Stop reason | When | Exit | Demonstrated by |
|---|---|---|---|
| `supported` | the model proposed a conclusion **and** `supported()` agreed | 0 | [evidence.md §3](evidence.md#3-a-full-agent-run-on-a-real-scenario) — 6 steps, 8 records, exit 0 |
| `insufficient_evidence` | the model returned `{"abstain": {...}}` | 1 | [§3](evidence.md#claim-abstention-is-a-legitimate-outcome) — `proposal_id: null`, exit 1 |
| `step_budget` | `steps_used >= step_budget` at the top of an iteration | 1 | [§3](evidence.md#claim-the-model-does-not-get-to-say-the-run-is-over-agentlooppy-rule-1) — 5 of 5, exit 1 |
| `time_budget` | `clock() - started >= time_budget_s` at the top of an iteration | 1 | not triggered in this packet; the budget is 60 s and every run finished in well under a second |
| `tool_error` | `tool_errors >= max_tool_errors` (default 2) | 1 | one tool error observed in `demo-integration` ([§8](evidence.md#also-fixture-output-incidentally)); the threshold was never reached |

Three properties of this set worth stating plainly.

**Both budgets are checked before the step is spent, not after.** The two `if` statements sit at the
top of the `while True`, so the loop cannot overrun by one step while discovering that it is over.

**`supported` is the only stop that produces a proposal.** Every other reason leaves
`proposal_id: null` in the manifest and writes no `draft.json`. The gate therefore has nothing to
read, and `gate show` exits 3. There is no path from an abstention or a budget exhaustion to a
proposal.

**The model cannot select a stop reason.** It can propose `conclude` or `abstain`; `conclude` is
accepted only if `supported()` — plain code, no model, no I/O — agrees. The demonstration is a
transcript that says "done" on every turn and still ends at `step_budget` with five recorded
rejections.

**Exit code precedence** (`loop._exit_code`): a refusal dominates everything. If the agent reached
for a denied tool at any point, the run exits 2 even if it went on to conclude successfully, because
that is the thing an operator most needs to see and a 0 would bury it. Otherwise `supported` → 0,
everything else → 1.

---

## 4. The refusal paths

### 4.1 Policy refusals — `agent/policy.py`, exit 2

`check_tool(name)` is the single door. There is no `if name == ...` chain anywhere; the decision
reads the data.

| Refusal | Condition |
|---|---|
| name not in the allow-list | `name` is not exactly a key of `ALLOW_LIST`. No case folding, no stripping, no prefix matching — `"read_logs "` and `"Read_Logs"` and `"agent.tools.read_logs"` are all denied |
| non-string name | `is_allowed` requires `isinstance(name, str)` |
| entry is not read-only | an allow-list entry with `read_only: False` is refused even though it is listed. v1 requires `READ_ONLY` on every tool |
| module identity mismatch | after import, the module's `NAME` must equal the allow-list key |
| module is not `READ_ONLY` | after import, `module.READ_ONLY` must be exactly `True` |

The allow-list is three names — `read_logs`, `query_traces`, `read_deploys` — and nothing else. No
shell, ever. Demonstrated in [evidence.md §2](evidence.md#2-the-allow-list-refusal): `run_shell`,
`write_logs` and `'read_logs '` each exit 2 with the reason naming the three allowed tools.

A refused tool call does **not** abort the run. It is appended to `tool_calls` with
`allowed: false`, journalled back into the next prompt, and the loop carries on with the tools it
has. The refusal survives in the manifest and in the exit code.

### 4.2 Gate refusals — `agent/gate.py`

Every one of these writes a `refused` event to `evidence/approvals/gate-log.jsonl` before raising.
The log is append-only and opened in `"a"` mode; refusals are logged as loudly as successes, because
a gate whose log shows only the happy path is useless as evidence.

| Step | Refusal | Exit | Demonstrated by |
|---|---|---|---|
| `show` | a cited claim is not `verified` | 4 | [§6.1](evidence.md#61-a-cited-log-line-changes--the-citation-fails-and-the-fingerprint-moves) — `cl-003=mismatched` |
| `show` | the proposal names a claim not in `claims.json` | 4 | `tests.test_gate` |
| any | `draft.json` / `evidence.json` / `claims.json` missing | 3 | [§5](evidence.md#5-the-gate-building-a-fingerprint) — `draft.json not found` |
| any | `run_id` is not a single path component | 2 | `tests.test_gate` |
| `approve` | **stdin is not a tty** | 2 | [§5](evidence.md#claim-approve-refuses-without-an-interactive-terminal) — both a pipe and `/dev/null` |
| `approve` | more than 30 minutes since `built_at` | 2 | `tests.test_gate.ApproveTests.test_refuses_after_the_show_window_closes` |
| `approve` | empty name | 2 | `test_an_empty_name_is_refused` |
| `approve` | the typed 12 characters are not this proposal's prefix | 2 | `test_wrong_fingerprint_prefix_is_refused`, `test_another_proposals_prefix_is_refused`, `test_a_prefix_one_character_short_is_refused` |
| `approve` | empty statement | 2 | `test_an_empty_statement_is_refused` |
| `approve` | the word typed is not exactly `APPROVE` | 2 | `test_the_word_must_be_typed_exactly` |
| `approve` | EOF before an answer | 2 | `test_closed_input_is_refused` |
| `release` | no approval on file for this proposal | 3 | [§5](evidence.md#claim-approve-refuses-without-an-interactive-terminal) — `no approval on file for pr-0001` |
| `release` | the approval's own window has closed | 2 | `test_refuses_after_the_approval_window_expires` |
| `release` | **the recomputed fingerprint differs, for any reason** | 2 | [§6](evidence.md#6-the-invalidation-demonstration) |

**The tty check is on the channel, not on the caller.** A script, a CI job, or the agent itself
piping `APPROVE` into the command is exactly the failure the gate exists to prevent, and an
unattended pipe is indistinguishable from that. There is no flag, no environment variable and no
`--yes` to get past it. This packet does not demonstrate the happy path of `approve` for precisely
that reason, and says so.

**"For any reason" is taken at its word.** `release` does not classify the difference or decide that
some differences are benign. Being unable to explain *why* the fingerprint moved is not grounds for
letting it through.

### 4.3 What the fingerprint covers, and what it does not

```
evidence_version = sha256 over the sorted (evidence_id, live sha256) pairs of the CITED evidence
world_version    = sha256 over the ordered list of EVERY deploy_id in deploys/deploys.json
fingerprint      = sha256 over diagnosis + action + evidence_version + world_version
```

Both versions are computed from the bytes on disk *now*, never from the values frozen in
`evidence.json` — otherwise a changed log line would leave the fingerprint untouched and the whole
invalidation rule would be decorative. A cited locator that no longer resolves contributes a
`MISSING` sentinel, so a citation disappearing moves the fingerprint as loudly as one changing.

The asymmetry between the two is deliberate (C-001). Cited evidence only: a log line nothing cites
may churn freely, because a live service appends constantly and a gate that expired on every line
would teach people to route around it. The whole deploy list: deploys are rare, discrete and
causally decisive, and one that lands after the proposal was built was never cited and so has no
evidence id at all.

| Change | `evidence_version` | `world_version` | Release | Observed |
|---|---|---|---|---|
| a cited log line edited | moves | — | refused | [§6.1](evidence.md#61-a-cited-log-line-changes--the-citation-fails-and-the-fingerprint-moves) |
| a new, uncited deploy appended | — | moves | refused | [§6.2](evidence.md#62-c-001-requirement-1--a-deploy-nobody-cited-still-invalidates) |
| an uncited log line appended | — | — | allowed | [§6.3](evidence.md#63-c-001-requirement-2--ordinary-log-noise-does-not) |
| the diagnosis or the action edited | — | — | refused (hashed directly) | `tests.test_gate` |
| a configuration change outside the deploy log | — | — | **passes unnoticed** | not covered; recorded as a gap |

The last row is a real hole. C-001 narrowed the gap rather than closing it, and both
`agent/fingerprint.py` and `docs/CONTRACT-CHANGES.md` say so in the same words. A feature flag
flipped or an environment variable edited in place moves neither version.

---

## 5. Recovery

The contract's prescribed recovery from a refused release is a fresh collection, a fresh proposal
and a fresh approval, all recorded. Mechanically:

1. `release` refuses (exit 2) and logs `fingerprint_changed` with the approved and current values of
   both versions and a `changed` field naming which one moved.
2. Run the loop again against the current run folder. A new run id, new evidence, new claims.
3. `gate show` again. The citation check runs first, so if the planted change made a citation
   mismatch, the new run must have collected the new bytes before `show` will proceed at all.
4. `gate approve` again, at a terminal, by a person, against the new fingerprint. The old approval
   cannot be transplanted: the approval record pins the full fingerprint, and
   `_latest_approval` filters on both `run_id` and `proposal_id`.
5. `gate release`.

The stale approval is not deleted — the log is append-only — it is superseded. `_latest_approval`
takes the last matching record in sorted id order, so a fresh approval after a refusal wins without
anything being rewritten. Covered by
`tests.test_gate.ControlledFailureTests.test_recovery_is_a_fresh_proposal_and_a_fresh_approval`.

---

## 6. Where this plan has not been exercised

Stated here rather than left to be inferred, because a plan that only describes the paths it has
walked is a description of a wish.

**Written 2026-12-16; reconciled 2026-12-19.** Three of these five have closed, one has changed
shape, and one is unchanged. Each original is preserved under its own heading and the current
status is stated beneath it.

1. **~~Step 4 has never run successfully, anywhere in this project.~~** **It has.** Ashwin approved
   `dev-stale-cache-01-live-06` at a real terminal at 2026-12-17T17:10:24Z; `ap-0001.json` is on
   disk; the gate log holds 30 entries. Step 5 then ran and **refused**, twice — `fingerprint_changed`
   at 17:11:38Z and `approval_spent` at 2026-12-18T01:38:11Z — which is the chain
   1 → 2 → 3 → 4 → 5 completed by a person and ending exactly where the contract says it should.
   `release` has still never *succeeded*: no `"applied": true` record exists anywhere, by design.

   > *Written 2026-12-16:* `evidence/approvals/` holds `gate-log.jsonl` and nothing else, and that
   > log holds exactly one event — a `show` on 2026-12-14. There is no `ap-*.json`. Therefore step 5
   > has never run successfully either, and the end-to-end chain 1 → 2 → 3 → 4 → 5 has never been
   > completed by a person. The refusal behaviour at the edge 4 → 5 is demonstrated through the
   > gate's own recomputation and through `tests.test_gate`, and that is a weaker thing than a real
   > approval followed by a real refusal.

2. **~~Step 1 has only ever run on a hand-written transcript.~~** **A model has made these
   decisions.** All 18 scenarios ran against `qwen2.5:7b` through the `ollama` adapter
   ([../docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-006), both experiment arms,
   temperature 0.0, seed 0 — 61 run folders under `evidence/runs/`, with the baseline arms recorded
   separately under `results/`. The replay transcript is still
   the offline default and is still hand-written; it is no longer where the reported numbers come
   from. The guess in the original — that none of this document's structure would change — held:
   it did not.

   > *Written 2026-12-16:* The decide phase is a replay of
   > `evidence/transcripts/stale-cache-01.json`, whose own `note` says it is not a recording of a
   > live model. The plan above describes a loop whose decisions come from a model; no model has
   > ever made one. With `--adapter anthropic` and a key the same loop would run, the same checks
   > would apply, and none of this document's structure would change — but nothing here is evidence
   > about how a model behaves inside it.

3. **Step 0 has still only ever been fed fixtures and synthetic scenarios** — but the parenthesis
   is now wrong. `tests/fixtures/`, `faults/scenarios/` (synthetic, by `faults/generate.py`) and
   `service/samples/run-selfcheck/`. That last was described as *"real JVM output, but from a
   self-check with no database, no Redis and no container"*; the service has since run with all
   three ([../docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md)), writing
   its evidence to a temporary folder outside the repository. **No run folder in this repository
   still came from a service that was actually failing**, and connecting the two is future work.

4. **`time_budget` has never fired.** Unchanged for the runs in this packet. Note that the live
   evaluation runs used a far longer per-call deadline
   ([../docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-017 §4) and are not covered by this
   sentence; the 60-second budget path is still only reached by `tests.test_loop` with an injected
   clock.

5. **~~CONTRACT §6's trigger does not exist.~~** **It exists.** `python3 -m tracecase change-demo
   <run_id>` is implemented in `tracecase/changedemo.py`, with `--restore` and `--status`.
   [evidence.md §6](evidence.md#6-the-invalidation-demonstration) records the demonstration as it
   was done on 2026-12-16, by hand, before the entry point existed.

   > *Written 2026-12-16:* `python3 -m tracecase change-demo <run_id>` is named in
   > the contract and implemented nowhere; there is no `tracecase` package. The change was planted by
   > hand for [evidence.md §6](evidence.md#6-the-invalidation-demonstration), which does what the
   > contract describes, but the named entry point is missing and the contract has not been amended to
   > say so.
