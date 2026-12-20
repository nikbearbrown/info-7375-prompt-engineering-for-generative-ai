# R8 — the recording: the operational plan

> **R8 is done.** The recording was made on 2026-12-20: 3:21, narrated by Ashwin, verified against
> both its picture and its audio. Its filename, byte count, SHA-256 and the commit it was recorded
> against are in [RECORDING.md](RECORDING.md). This plan is kept as the document it was -- what was
> intended before the thing existed -- and has not been rewritten to match the result.

**Ashwin records this. Claude cannot and must not.** Written 2026-12-19, **revised the same day
after Ashwin found five errors in the first version** — see §8. Every command below was executed
from the project root on 2026-12-19 and the outputs quoted are what came back.

**Target 4:30, hard ceiling 5:00.** The 30-second buffer is deliberate: `package_canvas.py` rejects
anything over 300.0 seconds measured by `ffprobe`, and a take that lands at 4:58 leaves no room for
a sentence you want to add.

**Two files.** [DEMO-SCRIPT.md](DEMO-SCRIPT.md) is the narrative — why each beat exists. **This file
is what to do.** If they disagree about a command, this one was executed.

---

## 1. Applications and tabs, before anything else

| open | what |
|---|---|
| **Terminal**, one window, one tab | at the project root, prompt short enough to not wrap. Nothing else running in it |
| **Browser**, one window, **three tabs** | ① `http://localhost:5173/` ② `http://localhost:5173/evaluation` ③ `http://localhost:5173/audit` |
| **Nothing else** | no file manager, no editor, no mail, no chat. Do Not Disturb **on** |

`localhost`, **not** `127.0.0.1` — Vite binds IPv6 only here and `127.0.0.1:5173` returns nothing.
Terminal and browser side by side. Load all three tabs once before recording so none of them is
fetching on camera.

### Setup commands — run these, do not record them

```bash
cd ~/Desktop/College/CSYE7375/info-7375-prompt-engineering-for-generative-ai/fall-2026/ashwin-t/final-project
```

```bash
python3 scripts/verify_freeze.py
```

```bash
python3 -m unittest
```

```bash
python3 -m api.server --port 8787 &
```

```bash
npm --prefix web run dev
```

```bash
git status --porcelain
```

Expect `UNCHANGED.`, `Ran 1051 tests … OK`, and **no output at all** from `git status`. If
`git status` prints anything, a rehearsal left something behind — clear it before you record.

---

## 2. Every terminal command, in execution order

Nine commands. Nothing else is typed on camera.

**Beat 2 — the agent, offline.**

```bash
python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 --scenario-id stale-cache-01 --evidence-root /tmp/tracecase-demo
```

```bash
python3 -m agent tools --call rm_rf --args '{}'
```

**Beat 3 — the gate.**

```bash
python3 scripts/gate_sandbox.py show demo-integration
```

```bash
python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06
```

```bash
python3 scripts/gate_sandbox.py release dev-stale-cache-01-live-06
```

```bash
python3 scripts/gate_sandbox.py approve dev-stale-cache-01-live-06 < /dev/null
```

**Beat 5 — the controlled failure, as it is recorded.**

```bash
python3 -c "import json; [print(i, e['at'], e['event'], e.get('reason','')) for i, e in ((i, json.loads(l)) for i, l in enumerate(open('evidence/approvals/gate-log.jsonl'), 1)) if i in (21, 22, 23)]"
```

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --status
```

### Four things that will cost you the take

1. **`--evidence-root /tmp/tracecase-demo` is not optional.** Without it, `agent run` writes a new
   folder into `evidence/runs/` — submitted evidence. The count goes 61 → 62, the harness reports an
   unaccounted run under `RUN-POLICY.md` rule 4, and `git status` stops being clean. **Verified:**
   with the flag the count stays at **61**.
2. **`change-demo` requires a `run_id`.** Bare `python3 -m tracecase change-demo` is an argparse
   usage error and plants nothing.
3. **Never run the bare harness before packaging.** `python3 eval/harness.py …` writes
   `results/eval-all.json`, which is **not** in `.gitignore`, and `package_canvas.py` refuses while
   `git status --porcelain` is non-empty.
4. **Everything gate-related goes through `gate_sandbox.py`.** It runs the real `agent/gate.py` by
   symlink against a throwaway copy and exits **5** if the real log moves. The real log stays at
   **30 entries**, `418af619…`.

---

## 3. The frontend: which tabs, what to click, what to point at

Seven screens exist; the recording uses **three**. The routes are the real ones in
`web/src/App.tsx` — note `/audit`, **not** `/audit-history`.

| tab | route | click order | point at |
|---|---|---|---|
| ① Overview | `/` | scroll to **Not measured** | the section itself — what the project does not know gets the same space as what it does |
| ② Evaluation | `/evaluation` | Split → **Held-out**. Experiment → **A**. Version → **Frozen original** → **Corrected · C-023** → **Scored · human passes**. **Stay on Scored.** Then Experiment → **B**, still on Scored | on Corrected: the model-call count **108 → 42**. On Scored: the three number panels |
| ③ Audit history | `/audit` | nothing — it is already loaded | **11 of 30** entries annotated as not human-driven, nothing deleted |

**Not in the recording:** `/runs`, `/runs/:runId`, `/evidence`, `/approvals`. They work and they are
screenshotted in `docs/screenshots/`. A tour costs 40 seconds and earns nothing.

**Why both held-out experiments, and in that order.** A is the experiment whose **baseline arm**
truncated on all seven runs — so that arm is not `reportable_as_clean`, while A's agent arm is; B is the only one with a baseline that
survived. Showing A then B is what makes "held-out reads partial" a fact a viewer can see rather
than a caveat they have to take on trust. **Ending on Scored** matters because Scored is the report
the submission's numbers come from — leaving the screen on Frozen would show a report that still
says claims are unjudged.

---

## 4. The walkthrough, step by step, with narration

~200 seconds of narration inside a 270-second target. **Say it in your own words.**

### 0:00 – 0:30 · What it is, and the one claim

Terminal visible, nothing running.

> TraceCase investigates a failure from logs, traces and deploy history, proposes one fix, and
> releases nothing until a person approves that exact proposal. The claim I am defending is narrow:
> every reference the agent gives you resolves to bytes that are still there — and whether those
> bytes **support** what it said is a separate number that no machine in this project computes.

### 0:30 – 1:15 · The agent, offline — and a proposal the gate will not take

Run `agent run`. Point at `evidence_count: 8`, `proposal_id: pr-0001`, `exit_code: 0`.

> That is a replay run against a test fixture — no model call, deterministic, eight evidence
> records. It proposes reverting **dp-0007**, and in that fixture dp-0007 is a real deploy.

Run the refused tool.

> Three read-only tools. The allow-list is checked in code, not asked of the model. Exit 2.

### 1:15 – 2:30 · The gate — the centre of the demonstration

**Say the sandbox disclosure before the first gate command.**

> These run the real gate against a temporary copy of the evidence — same code, same exit codes,
> nothing stubbed. I use the copy because the real command appends to the audit log I am about to
> submit, and this project caught itself doing that seven times. Those seven entries are still in
> the log, annotated rather than deleted.

Run `show demo-integration`.

> Same deploy id, a different run, and the opposite outcome. This one is preserved from early in
> the project: the agent proposed reverting dp-0007 in a scenario whose deploys are dp-0001 to
> dp-0003. **There is no dp-0007 here.** Every citation in that proposal verified — the references
> all resolved — and the thing it wanted to act on did not exist. The gate names the target, every
> source it searched and what each one actually contains. That refusal is why there is a separate
> existence check at all.

Run `show dev-stale-cache-01-live-06`.

> This is the live investigation — a real model, a real run. It proposes reverting **dp-0002**,
> the deploy that raised the price-cache TTL from sixty seconds to an hour. Be precise here:
> **dp-0002 is not the root cause.** The cause is that the cache is never evicted after the
> database is written; the TTL increase only made the stale price last an hour instead of a
> minute. So reverting dp-0002 is a **temporary mitigation**, which is exactly what I approved it
> as — and the agent never explained the missing eviction. The fingerprint is `1840cf23…`: a hash
> of the diagnosis, the action, the evidence cited, and the deploy history the agent saw.

Run `release`.

> Refused. I approved this on the seventeenth. The evidence under it then changed, so the release
> was refused — and when I put the evidence back byte for byte and tried again, it refused a second
> time for a different reason. **Restoring evidence is not restoring authorization.**

Run `approve < /dev/null`.

> A script piping the word APPROVE is the failure this gate exists to prevent, so the check is on
> the channel. It blocks the pipe. **It cannot prove who is at the keyboard** — that is gap seven in
> my Gap Account, and I signed it as a limitation.

### 2:30 – 3:50 · The console, and the result

**Tab ① Overview**, scroll to Not measured:

> What this project doesn't know gets the same space as what it does. Both human passes closed —
> 35 of 35 claims, 30 of 30 verdicts.

**Tab ② Evaluation.** Split → Held-out. Experiment → A. Version → Frozen, Corrected, Scored.

> Twelve reports: two splits, two experiments, three versions each. The harness is frozen, so two
> reporting defects I found in it were fixed in a companion file, never in place — that is the
> model-call count going 108 to 42. The frozen original still says what it said on the eighteenth.
> The scored report is the same runs again: no model re-ran, a person judged them.

Experiment → B, still on Scored.

> Experiment A's baseline truncated on all seven held-out runs, so A has no comparison to make. B is
> the only one whose baseline survived. That is why held-out reads partial.

The three panels. **Say this unsoftened.**

> Citation validity, computed: 35 of 35 claim records, 92 references, every one resolving to the
> bytes it names. Claim support, judged by me: 2 of 11 on held-out. Diagnosis accuracy, judged by
> me: **zero correct out of fourteen.**
>
> Seven were wrong. Five abstained — two of those correctly, on scenarios the evidence cannot
> answer. Two produced no answer at all. And on one scenario per split the plain single-prompt
> baseline named a cause the agent didn't, while the reverse never happened. One scenario each
> proves nothing statistically — and the tools still bought no visible advantage.

**Tab ③ `/audit`**, two seconds:

> Thirty gate events. Eleven are annotated as not human-driven. None were deleted.

### 3:50 – 4:15 · The failure that was predicted, and the one that was not

Run the three-entry log command.

> Entry 21, my approval. Entry 22, a minute later, refused — `fingerprint_changed`. Entry 23, eight
> hours later after I restored the evidence, refused again — `approval_spent`. That arc is the
> controlled failure, and it is in an append-only log, not re-staged for the camera.

Run `change-demo … --status`.

> Today both fingerprints match and both cited records verify, and the approval is still dead. That
> is the point of entry 23.

> I predicted this failure before the system existed — approve fix A, the evidence changes, the
> release goes out against something nobody looked at. **The prediction is in a commit from October,
> 62 days before the first line of TraceCase code.** What git does *not* show is that the contract
> preceded the implementation: they landed in the same December commit, and I say so in the
> premortem.

Then the honest half:

> What I didn't predict: hashing the cited evidence wasn't enough, because an uncited deploy still
> changes the world. And when I first ran the demo service it had three defects of its own.

### 4:15 – 4:30 · Close

> I signed this off as **narrow**: supervised investigation, evidence verification and proposal
> review — not autonomous remediation, and not production. The agent didn't diagnose well. Every
> number saying so is in the repo, the console and the README, because a system built to stop you
> shipping an unverified claim is worthless if I exempt my own results from it.

---

## 5. Expected output, and recovery

| command | expect | if it does not |
|---|---|---|
| `verify_freeze.py` | `UNCHANGED.` | **Stop.** Find it with `git status` and `git diff`. Do not record |
| `python3 -m unittest` | `Ran 1051 tests … OK` | **Stop.** Never record over a red suite |
| `agent run … --evidence-root …` | JSON ending `"evidence_count": 8, "proposal_id": "pr-0001", "exit_code": 0`; the draft action is `revert_deploy dp-0007` | If a folder appeared in `evidence/runs/` you forgot the flag. `rm -rf` it and check the count is 61 |
| `agent tools --call rm_rf` | `REFUSED: tool 'rm_rf' refused: not in the v1 allow-list ('query_traces', 'read_deploys', 'read_logs')`, **exit 2** | Cannot fail; the allow-list is data in `agent/policy.py` |
| `gate_sandbox.py show demo-integration` | `refused: action target 'dp-0007' was not found in anything this run observed. Searched deploys/deploys.json (deploy_id): dp-0001, dp-0002, dp-0003; …` | — |
| `gate_sandbox.py show dev-stale-cache-01-live-06` | JSON with `"target": "dp-0002"`, `fingerprint 1840cf232a7c…`, `evidence_version e782d565…`, `world_version af68632e…` | A different fingerprint means the evidence moved. `git status` and stop |
| `gate_sandbox.py release …` | `refused: approval ap-0001 was already refused for a changed fingerprint and cannot be used again, even though the state now matches.` then `30 in the real tree (+1 written here, 0 written there)` | **Exit 5 means the real log moved.** Stop; check `shasum -a 256 evidence/approvals/gate-log.jsonl` against `418af619…` |
| `gate_sandbox.py approve < /dev/null` | `refused: approve needs an interactive terminal; stdin is not a tty (CONTRACT 3.4).` | — |
| the three-entry log command | `21 2026-12-17T17:10:24Z approve` · `22 2026-12-17T17:11:38Z refused fingerprint_changed` · `23 2026-12-18T01:38:11Z refused approval_spent` | — |
| `change-demo … --status` | `planted : no`, both fingerprints `1840cf232a7c…`, `match : yes`, `ev-0055 trace_span verified`, `ev-0052 deploy_event verified` | `planted : yes` means a rehearsal left the plant in. Run `--restore` (§7) |

**Console will not load:** the adapter does not hot-reload — restart `python3 -m api.server --port
8787`. A blank page is almost always `127.0.0.1` instead of `localhost`.

**Overrunning:** cut `show demo-integration` and its narration (−20s), then the `/audit` tab (−8s).
**Never** cut the three numbers.

**A command misbehaves on the day:** say so on camera in one sentence and continue. Do not
re-record to hide it.

---

## 6. The checklist before the file leaves your machine

**Audio** — a real audio track (`package_canvas.py` rejects a silent video by name); narration
audible throughout; Do Not Disturb on.

**Duration** — `ffprobe -v error -show_entries format=duration -of csv=p=0 <file>` ≤ **300.0**,
target **≤ 275**. The `Duration` row in `RECORDING.md` is **M:SS** rounded from that number and the
packaging script compares them.

**Privacy** — no other project's terminal, no file manager, no mail or chat; no path under your home
directory except this repository. The repository's output is scrubbed (`api/reader.py` rewrites
`/Users/<anyone>` to `~`, `privacy_check.py` reports CLEAN over 1,225 tracked files) — **your shell
prompt is not**.

**Metadata** — fill all six fields in [RECORDING.md](RECORDING.md) and **commit them before the
push**: `git archive` reads the commit, not the working tree. Filename exactly; size as an integer
from `ls -l`; `shasum -a 256`; M:SS; a link beginning **`https://`**, checked in a private window;
the **full 40-character** commit, an ancestor of `HEAD`.

```bash
python3 scripts/package_canvas.py ~/Desktop/tracecase-demo.mp4
```

**Verified 2026-12-19:** a correct table is accepted; a wrong hash, wrong size, wrong duration, an
`http://` link, a short commit, an unknown commit, a left-in placeholder and a silent video are each
rejected by name.

---

## 7. Rehearsal, touching nothing

1. **The gate goes through the sandbox.** It verifies the real log by sha256 on the way out and
   exits 5 if it moved. Every rehearsal leaves the log at **30 entries**, `418af619…`.
2. **The agent writes elsewhere.** Always `--evidence-root /tmp/tracecase-demo`.
3. **To rehearse the real plant, do it on a copy.**

```bash
rm -rf /tmp/cd-root && mkdir -p /tmp/cd-root && cp -R evidence /tmp/cd-root/evidence && ln -s "$PWD/agent" /tmp/cd-root/agent
```

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --root /tmp/cd-root
```

**Verified:** that reproduces the real behaviour — live fingerprint `21b4146f54ff7bde…` against
approved `1840cf232a7c3086…` — while the real tree still reports `planted : no, match : yes`. If you
ever plant in the real tree by accident, `--restore` is byte exact.

### After every rehearsal, three commands

```bash
git status --porcelain
```

```bash
shasum -a 256 evidence/approvals/gate-log.jsonl
```

```bash
ls evidence/runs | wc -l
```

Expect **no output**, `418af61901de9c55ff9cf39f2761b1140b07e6fb9a9bab9e1e23b9864a48e236`, and **61**.

---

## 8. Every step checked against the rubric, and the five corrections

### Each beat against the assignment's own words

| beat | rubric text it answers | points |
|---|---|---|
| all of it | *"the recording shows what it claims"* | **15**, A6, shared with the stranger run |
| 2 — `agent run`, refused tool | *"loop with exits and a budget, tools with an enforced permission policy"* | A1, 40 |
| 3 — both `show`s, `release`, `approve` | *"the human gate bound to what the approver saw"* | A3, 30 |
| 4 — three versions, both experiments, three numbers | *"honest limits, claims no stronger than the evidence"* | A2, 30 |
| 5 — the three log entries | *"predicted first, triggered, caught by an independent check, recovered with review"* | A4, 20 |
| close — narrow | *"an evidence-based ship / narrow / defer / stop decision"* | A5, 15 |
| not in the recording | *"the recording's link, filename, and checksum"* | 7, GitHub posting — [RECORDING.md](RECORDING.md) |

### The five errors Ashwin found in the first version of this plan, 2026-12-19

| # | what the first version did | corrected |
|---|---|---|
| 1 | Treated the offline replay and the live investigation as one story. They propose **different** targets for **different** reasons — the replay proposes `dp-0007`, which is real in `tests/fixtures/run-stale-cache-01` (deploys `dp-0005`, `dp-0006`, `dp-0007`); the preserved `demo-integration` run proposes `dp-0007` against a scenario holding `dp-0001`–`dp-0003`, and the gate refuses it; the live run proposes `dp-0002`, the TTL deploy | beats 2 and 3 say which is which, and the transition is narrated |
| 2 | Version order Corrected → Scored → **back to Frozen**, one experiment | **Frozen → Corrected → Scored, ending on Scored**, then **both held-out experiments**, A then B |
| 3 | *"Five were real answers I marked wrong, four wrong by rule, two produced nothing, two correct abstentions"* — a mix of two different breakdowns | the scored JSON: **0 correct, 7 incorrect, 5 abstentions (2 correct, 3 incorrect), 2 no answer** = 14 |
| 4 | `/audit-history` | **`/audit`**, which is what `web/src/App.tsx:22` routes |
| 5 | *"Show `contracts/CONTRACT.md` §5. Say it was written before the code."* **Git does not prove that** — the contract, the implementation and the tests landed together in `59f58b24` | the claim is dropped. What is dated earlier is **the prediction**, in `814c7d20` (2026-10-13) and `c997c6ec` (2026-11-23), neither containing TraceCase code. The narration says what git does not show |

**Also corrected:** `--status` alone shows only the restored state. The recording now shows the
whole arc from the append-only log — entry 21 approve, entry 22 `fingerprint_changed`, entry 23
`approval_spent` — and then `--status` to show that the fingerprints match *today* and the approval
is dead anyway, which is what makes entry 23 the interesting one. The arc is shown as **recorded
history**, not re-staged, because it happened on 2026-12-17 and 2026-12-18.

### The sixth error Ashwin found, 2026-12-19

| # | what the second version did | corrected |
|---|---|---|
| 6 | Described `dp-0002` as *"the actual cause"* and *"the real cause"* in beat 3, the transition sentence and the correction table | **`dp-0002` is not the root cause.** The underlying cause is the **missing Redis cache eviction after the database update**; the TTL increase in `dp-0002` **prolonged** the stale data. Reverting `dp-0002` is a **temporary mitigation**, consistent with the approval statement in [evidence/approvals/ap-0001.json](../evidence/approvals/ap-0001.json) and with Ashwin's own gate review, which already said *"That bounds the damage; it does not stop it."* The narration now says this on camera |

The same contradiction was corrected in [DEMO-SCRIPT.md](DEMO-SCRIPT.md) (two places),
[FRICTIONAL.md](../FRICTIONAL.md) (three places) and [CONTRACT-CHANGES.md](CONTRACT-CHANGES.md)
C-004 (preserving the original wording as a quoted correction). Two further occurrences were
**left alone deliberately**: `agent/gate.py` is inside `freeze-1-2026-12-18`, and its line is a
docstring about type-matching that says the *human* decides "whether reverting dp-0002 is the
*right* call" — not a cause claim; and `evidence/runs/demo-integration/FAILED-RUN.md:40` is
preserved evidence.

**Also corrected:** `docs/DEMO-SCRIPT.md` gave the `agent run` command without
`--evidence-root /tmp/tracecase-demo`, which would have written a 62nd folder into
`evidence/runs/` during the recording. The plan already had the flag; the script now does too.

---

## 9. The cheat sheet — print this page

```
TARGET 4:30   CEILING 5:00   DND ON   3 TABS: /  /evaluation  /audit
PRE: verify_freeze -> UNCHANGED | unittest -> 1047 OK | git status -> silent

0:00  claim: references resolve; whether they SUPPORT is a separate number
0:30  agent run --evidence-root /tmp/tracecase-demo   -> 8 evidence, pr-0001, exit 0
      "replay, no model call. proposes dp-0007, real in this fixture"
      agent tools --call rm_rf                        -> REFUSED, exit 2
1:15  SAY THE SANDBOX LINE FIRST
      gate_sandbox show demo-integration              -> no dp-0007 here, refused
      gate_sandbox show dev-stale-cache-01-live-06    -> dp-0002, fp 1840cf23
             "dp-0002 = TTL, NOT the cause. cause = no cache evict on write.
              revert = temporary mitigation, which is what I approved"
      gate_sandbox release  ...                       -> approval_spent
      gate_sandbox approve ... < /dev/null            -> not a tty; not an identity
2:30  TAB 1  Overview -> Not measured. 35/35 claims, 30/30 verdicts
      TAB 2  Evaluation: Held-out | Exp A | Frozen > Corrected (108->42) > SCORED
             then Exp B, STAY ON SCORED
             35/35 cites 92 refs | 2 of 11 claims | 0 of 14 diagnoses
             7 incorrect, 5 abstained (2 right), 2 no answer
      TAB 3  /audit  -> 30 events, 11 annotated, none deleted
3:50  log entries 21/22/23 -> approve, fingerprint_changed, approval_spent
      change-demo ... --status -> match yes, approval still dead
      "prediction dated October, 62 days before any code.
       git does NOT show the contract preceded implementation"
4:15  SIGNED NARROW. the agent didn't diagnose well. every number is in the repo

CUT IF LONG: show demo-integration (-20s), then /audit (-8s). NEVER the numbers.
AFTER: git status silent | gate log 418af619 30 entries | evidence/runs = 61
```
