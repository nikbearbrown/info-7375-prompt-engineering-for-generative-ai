# FRICTIONAL — what actually happened

Ashwin Thankachan · INFO 7375 · TraceCase final project.

**How to read this file.** Claude Code assembled the dated record below from commits, command output
and the build workstreams' reports. Every number in it is reproducible from a file in this repository.
**My own reflections are written, 2026-12-19**, in the last two sections. They were the last thing in
this file to be filled and nobody filled them for me; the line above them says which words are mine.
My decisions and predictions as I made them are in [MY-WORDS.md](MY-WORDS.md), which is a separate
file on purpose.

---

## 2026-12-14 — the contract came first, then five workstreams at once

I decided to write the interfaces down before any code, because five things were going to be built in
parallel and they had to agree about what an EvidenceRecord was. `contracts/CONTRACT.md` fixed the data
formats, the module interfaces, the exit codes and the three-number evaluation rule. Then five
workstreams built against it: the agent loop and tools, the checker and gate, the fault catalogue, the
evaluation harness, and the Spring Boot service.

It worked better than I expected. What it did not do was make the contract right.

**Traceability weakness, recorded rather than hidden.** The contract and the first implementation landed
in the same commit (`59f58b24`), so git does not independently prove the contract came first. The
evidence is the file's own header and the workstreams' reports. That is weaker than it should be, and it
is the reason [MY-WORDS.md](MY-WORDS.md) is now committed on its own before any review it refers to.

## 2026-12-14 — the contract contradicted itself within hours

§2.4 said a new deploy must invalidate an approval. §2.3 defined the fingerprint over cited evidence
only — and a deploy nobody cited has no evidence id, so it could never move the fingerprint. The two
clauses could not both be satisfied.

The fix in [docs/CONTRACT-CHANGES.md](docs/CONTRACT-CHANGES.md) C-001 gives deploys their own
`world_version`. The design I rejected was hashing every backing file: a live service appends log lines
continuously, so every approval would expire the moment it was granted, and **a gate that always refuses
teaches people to bypass it.** That is the sentence I keep coming back to.

Demonstrated live, on a copy: an unrelated deploy moved the fingerprint from `3cb9bb24…` to `3c17ac8d…`
and the old approval was refused; an uncited log line appended afterwards left it untouched.

## 2026-12-14 — three failures that all looked like success

These are the ones worth the page.

**The run folder was not self-contained.** Citations resolved relative to the run folder, but the loop
left the source files where it had read them. Every citation in every run would have resolved to
nothing and the gate would have refused every proposal. Found by a cross-module test written to prove
something else.

**`python3 -m unittest` ran zero tests and printed `OK`.** `tests/__init__.py` was missing. Every
workstream was honestly reporting a green suite, and the command the contract tells a reader to type
checked nothing and exited 0.

**`canonical_json` was implemented twice.** Two modules needed the same JSON-to-bytes spelling and
happened to agree. A drift in either would have failed every trace and deploy citation system-wide — and
would have looked exactly like the agent fabricating references. Pinned by `tests/test_canon.py`, which
I then broke three ways to check it actually bites.

All three share one shape. **The dangerous failure is not the one that errors, it is the one that
reports success.** I built a system whose entire purpose is telling a real citation from a fabricated
one, and produced three pieces of accidentally fabricated evidence about the system itself.

## 2026-12-16 — a test that passed on Monday failed on Wednesday

`gate.main()` was the one entry point of four without an injectable clock, so a fixture with fixed
timestamps ran against the real wall clock. It passed for thirty minutes after it was written and had
been a time bomb since. On 2026-12-20, the grading date, a grader would have seen a red suite and no
explanation.

Fixed, and the whole suite is now verified clean at +0, +4, +90 and +1825 days, and under five
timezones from Kiritimati to Niue.

## 2026-12-16 — the reviewer finding that cost me the most

My independent reviewer looked at `evidence/runs/demo-integration` and asked why the proposal targeted
`dp-0007`.

The scenario contains three deploys: `dp-0001`, `dp-0002`, `dp-0003`. There is no `dp-0007`. The
deploy the evidence actually names is `dp-0002`, "price cache ttl 60s -> 3600s" — the change that
*prolonged* the stale read. The underlying cause is the missing Redis cache eviction after the
database write; reverting `dp-0002` is a temporary mitigation that shortens the stale window from an
hour to a minute, not a fix. The agent proposed reverting a deploy that does not exist — **and the gate built a
complete, fingerprinted proposal for it, with all four citations verified.**

Every component was correct within its own terms. The checker verified that cited locators resolved;
they did. Nothing in the system had ever asked whether the thing being acted on exists. Citation
validity was carrying more weight than it can bear.

The run is preserved at
[evidence/runs/demo-integration/FAILED-RUN.md](evidence/runs/demo-integration/FAILED-RUN.md) rather than
deleted. C-004 added an existence check in the gate; the refusal it now produces names the target, every
source searched, and what each source does contain — including `dp-0002`, the deploy the evidence
does name — so it points a person at something real instead of only saying no.

## 2026-12-16 — Claude fabricated a predictions table, and I caught it

Claude drafted `packet/audit-note.md` with four items under the heading *"Predictions, written before
the critique"*, formatted as predictions-versus-outcome. No such record existed. They had been composed
after the findings were known, by a model that had already read them.

My reviewer caught it before submission. The items are relabelled as retrospective observations, the
false framing is described in audit-note §1 rather than deleted, and nothing was backdated.

This is the project's own thesis landing on its own paperwork, and it is the second time: the first was
a suite that reported OK having run nothing. A claim that *looks* supported and is not is exactly what
TraceCase exists to catch, and it was produced twice, inside the project, by the tooling building it.

**What changed because of it:** predictions are now written down and committed on their own, before the
review they describe. [MY-WORDS.md](MY-WORDS.md) at commit `8cc9816c` is the first one.

## 2026-12-16 — model access, finally

Unresolved since the November film, where B18 said on screen that my university seat covers the
assistant and not API calls from code. Claude asked three times; I did not answer, because I did not
have an answer.

Resolved by installing Ollama and running `qwen2.5:7b` locally — free, offline, no account, and
reproducible by anyone without credits. Verified responding before anything was built on it.

Why this matters for the evaluation: until now the agent replayed a **hand-written** transcript. Scoring
eighteen scenarios against one hand-written script would have measured the script. No accuracy number
appears anywhere in this packet, and `eval/harness.py` has a test that fails the build if a headline
percentage ever appears in its output.

## 2026-12-16 — the first run driven by a real model, and it failed

Preserved at `evidence/runs/dev-stale-cache-01-live`. `stop_reason: tool_error`, three steps, exit 1,
no proposal.

```
step 1  read_logs    service='service_name'   -> no log file for service 'service_name'
step 3  query_traces 'tp-0001'                -> no trace 'tp-0001' in this run
```

`service_name` is the **literal placeholder from the prompt's own schema example**. `tp-0001` is
invented; real trace ids are sixteen hex characters. The model made up plausible identifiers — the
same failure class as the `dp-0007` proposal, now reproduced with a real model rather than a
hand-written transcript.

**Claude's diagnosis was wrong, and I caught it.** It concluded the agent had no way to discover what
the run contained, and proposed adding a fourth tool or an inventory. I checked the tools myself:
`read_deploys` accepts empty arguments, `query_traces` discovers traces without an id, and `read_logs`
defaults to `api`. All three already worked with no arguments. Claude verified this and withdrew the
diagnosis.

So the defect was never a missing capability. **The prompt hid three affordances the system already
had, and its own example taught the model to pass a placeholder.** The fix is to describe the tools
honestly and add an inventory of what the run contains — not to build anything.

**I also stopped Claude marking my prediction P-R2 as confirmed by this run.** P-R2 is about telling
similar symptoms apart and knowing when to abstain. This run tested neither; it is a tool-use failure.
A prediction scored against evidence that does not bear on it is worse than no prediction, and this is
the second time in this project a pre-registration nearly got credited against the wrong thing — the
first being the predictions table that was written after the fact.

---

## 2026-12-17 — the second live run, and a cause asserted before it was tested

The second live run (`evidence/runs/dev-stale-cache-01-live-02`, preserved) fixed the tool-use failure
and replaced it with a worse one. 116 evidence records, twelve steps, **68.3 minutes**, no proposal.
One step took **2904 seconds** on its own.

Claude's account of it was that the prompt had overflowed the context window, that the truncated
instruction block explained the five `noop` steps and the truncated journal explained the four
identical `read_deploys` calls. The arithmetic behind that is measured and I accept it. **The
attribution is not, and I did not accept it.**

Steps 2, 3 and 4 were already repeats, and at that point the prompt held a handful of records — it was
nowhere near any ceiling. Whatever caused those repeats, truncation did not. Claude had taken two
symptoms, found one mechanism that could plausibly produce both, and written it up as the cause. That
is the third time in this project a plausible story has been offered to me as a finding: first the
predictions table composed after the fact, then the diagnosis that the agent had no way to discover
what the run contained, now this. The pattern is not carelessness about facts — the measurements have
been sound every time. It is that the *explanation* gets stated with the same confidence as the
*measurement*, and nothing in the write-up distinguishes them.

So I asked for the experiment: reconstruct the actual prompts from the preserved evidence, send them,
and find out. It is in `evidence/context/truncation-experiment.md`, and C-009 now carries a correction
saying which of its paragraphs were hypothesis.

**The 2904-second step is the one that bothers me most**, and it is a different kind of failure. The
timeout was set to 300 seconds. The call ran for nearly ten times that and raised nothing. We had
agreed a 900-second budget and I assumed it meant something; one call exceeded the entire budget while
the code that checks the budget sat waiting for the step to end. A budget that is only consulted
between steps is not a budget, it is a hope. I asked for it to be verified rather than patched, and
the measurement is in `evidence/timing/call-timeout-experiment.md`.

### What I decided

Options 1 and 3 from C-009: budget the prompt, cut the step budget to 8. Not option 2 — raising
`num_ctx` postpones the overflow instead of fixing it and breaks parity with the baseline arm, which is
under the same ceiling. Not option 4 — the sample stays at 18. The time comes out of doing the same
work four times, not out of the evaluation.

I also said what the budget has to preserve: instructions, tools, history, and references to evidence
it cannot quote. Dropping an evidence record from a prompt is a real cost and I want it visible per
step, not averaged away. And I want the raw evidence kept on disk whatever the prompt shows, so that
for any failed run we can check whether the answer was in the part the agent was never shown.

**P-R2 stays pending.** Still nothing has tested whether the model can tell similar symptoms apart or
abstain when it should. Two live runs, two infrastructure failures. That prediction will be scored
against the development scenarios or not at all.

---

## 2026-12-17 — the gate review, and a contract sentence I could not follow honestly

Two things happened on the same proposal, and they pull in opposite directions.

**The review found what the agent missed.** I read `dev-stale-cache-01-live-06` myself — the
proposal, then the evidence behind both claims. Both claims hold. The cache hit is real, the TTL
change is real. But the strongest evidence in the whole run is `ev-0057`, the `order.persist` span
carrying `catalog_item.price: "24.50"` beside `price.charged: "19.99"`. It is the only record that
shows the price was *wrong* rather than merely *old*. The agent collected it and built its
proposal from two weaker records instead. It also never read a single one of the 39 `warn` lines
sitting in the two source logs; all 50 log records it collected are `info`.

So the citations are valid and the claims are supported and the diagnosis is still incomplete.
Reverting dp-0002 cuts the stale window from an hour to a minute. It does not explain why
`price:SKU-4821` was never invalidated when `price:SKU-9043` was — `ev-0020` shows the
write-through invalidation mechanism exists and fires. A mitigation, not a fix. That distinction is
the whole reason claim support and diagnosis accuracy are two numbers and not one; this is the
first run where keeping them apart actually changed the verdict.

I also caught a precision error the checker cannot see: the diagnosis says "the last deploy", and
the last deploy is dp-0003 (worker, 09:06:00). The TTL moved in dp-0002 (api, 09:02:30). The action
targets dp-0002 and is right; the sentence describing it is wrong. A reader who trusted the
sentence would revert the wrong service. No automated check in this project catches that, and I do
not think one could.

**The contract sentence I could not follow.** CONTRACT §6 says `change-demo` "plants a change in a
cited log line inside a copy of the run." I built it and found the wording unbuildable without
forging something: release matches an approval by run_id, so a copy has no approval and refuses for
the wrong reason. The only way to make the literal sentence work is to write an approval record
with a real name on it for a decision nobody made. I amended the contract instead (C-013) — the
change goes into the live run, the pristine original is copied aside, and `--restore` is byte
exact. Writing C-013 took longer than writing the tool.

Also: `dev-stale-cache-01-live-06` cites no log line at all. "A cited log line" was written into
the contract months before any run existed to check it against, and the first real run it met does
not have one.

## 2026-12-18 — the recovery sequence, and the one state the console could not describe

Ashwin restored the planted evidence at his own terminal and re-tested the gate. Claude wrote the
command sheet (`docs/CONTROLLED-FAILURE-RECOVERY.md`) and ran none of it.

All four files came back byte for byte — every `sha256` in
`evidence/controlled-failure/dev-stale-cache-01-live-06/history.jsonl` matches its pre-plant value,
`mismatched: []`. The live fingerprint returned to `1840cf232a7c3086…`, identical to the approved
one, and `ev-0055` and `ev-0052` both verify again. Then `gate release` refused anyway, exit 2.

**His words, kept in full in [MY-WORDS.md](MY-WORDS.md):**

> My takeaway is that restoring the original evidence and restoring authorization are two separate
> things. Once the system detects a change after approval, I want that approval to remain invalid
> even if the original evidence is restored. Otherwise, the requirement for fresh human review
> could be bypassed.

### The two refusals are not the same refusal

| entry | at | reason |
|---|---|---|
| 22 | 2026-12-17T17:11:38Z | `fingerprint_changed` |
| 23 | 2026-12-18T01:38:11Z | `approval_spent`, `spent_by: ["2026-12-17T17:11:38Z"]` |

Both are in the append-only log and both stay. The second one is the interesting one: by the time
it was written the fingerprint matched, so `fingerprint_changed` was no longer true and the gate
had to refuse on a different ground. It refused on the approval's own history — naming the
timestamp of the first refusal as what killed it. C-015 is derived from the log, not stored, and
this is the first evidence that the derivation holds when the evidence underneath it moves back.

### What this exposed in the console

Until tonight, `spent` and `fingerprint_matches: true` had never been true at the same time, and
the console had quietly taken advantage of that. The approvals page described a spent approval as
*"The evidence moved after approval"* — true of every spent approval that had ever existed, and
false from 01:37:57Z onward. A sentence that was accurate for as long as a state was unreachable
is not a sentence that was ever checked.

Nothing about the gate was wrong. The description of it was, and only a state nobody had produced
yet could show that. C-018.

---

## Still unresolved, as of 2026-12-17

*Preserved exactly as written on 2026-12-17. Four of these bullets are no longer true and one
of them was already wrong on the day it was written; the reconciliation immediately below says
which, and why none of them were edited here.*

- No live evaluation has run yet. Development scenarios first, then prompts, model config, scoring rules
  and code are frozen, then the seven held-out cases. Nothing may be tuned after the freeze.
- Two live runs so far, both failed, both preserved. Neither tested the agent's reasoning; both failed
  on infrastructure before reaching the question.
- A citation to an evidence record the agent collected but was never shown in any prompt still passes
  the checker. Declared in C-010, not fixed.
- ~~No human has approved or refused a real proposal. One `gate show` is recorded.~~
  Resolved 2026-12-17/18: `ap-0001` approved at a terminal, then two release refusals
  driven by hand — `fingerprint_changed`, and after restoring the evidence,
  `approval_spent`. Gate log entries 21, 22 and 23.
- Every Redis path and the worker role have never executed — no Redis on the build machine.
- ~~`python3 -m tracecase change-demo` is named in CONTRACT §6 and does not exist.~~ Built
  2026-12-17; the contract's wording had to be amended to build it honestly (C-013).
- The agent collected `ev-0057` and did not cite it, and read no `warn` lines at all. Whether
  that is a prompt problem, a tool-surface problem or a 7B problem is untested.
- Nothing in the project checks a diagnosis *sentence* against the action it justifies. "The
  last deploy" naming the wrong deploy passed every automated check there is.
- Release re-checks the fingerprint but not action groundedness, so a service that vanishes between
  approval and release is not covered by any version.

---

## 2026-12-19 — factual reconciliation of the list above

**Nothing above this line was edited.** The list dated 2026-12-17 is left exactly as it was written,
including the parts of it that are now wrong, because a progress list that gets quietly rewritten when
the work moves is not a record. This section is the correction, assembled by Claude Code on 2026-12-19
from commits, command output and the files named. Every claim in it points at something in the
repository that can be checked. **No reflection in this section is Ashwin's**; his two sections are
below and are still his to write.

### The four bullets that are no longer true

| the bullet, as written 2026-12-17 | status on 2026-12-19 | where to check |
|---|---|---|
| "No live evaluation has run yet." | **Done.** Both splits, both arms, both experiments, under `freeze-1-2026-12-18`. Four reports: `results/{dev,held-out}-{A,B}-scored.json`. Both human passes closed — 35 of 35 claims, 30 of 30 verdicts. | [eval/FINAL-RESULTS.md](eval/FINAL-RESULTS.md), commit `4dc4eb32`; `python3 scripts/scoring_progress.py` |
| "Two live runs so far, both failed." | **61 run folders** are now on disk under `evidence/runs/`; 60 record `model_adapter: "ollama"`. The two failures named above are still among them, preserved and still reported. | `ls evidence/runs \| wc -l`; `eval/RUN-MANIFEST.json` |
| "Every Redis path and the worker role have never executed — no Redis on the build machine." | **Executed 2026-12-19.** Postgres and Redis in containers, API and worker on the host, all five fault recipes exercised. The run found three defects in the service, all fixed. Re-run a second time on isolated ports (`55432`, `56379`) after the review patch. | [docs/LIVE-SERVICE-VERIFICATION.md](docs/LIVE-SERVICE-VERIFICATION.md), commits `74873909` and `6ba5799b` |
| "Release re-checks the fingerprint but not action groundedness, so a service that vanishes between approval and release is not covered by any version." | **Was already false when the list was written.** C-008 put the re-grounding into `gate.release` on 2026-12-16, commit `000bdcbe` — a day before this list is dated. The bullet is a statement of the *gap* that survived into the list after the gap was closed. The second half of the sentence is still true and is the reason the check exists: no fingerprint version covers a vanished service. | `agent/gate.py` line 1124 (`stage="release"`); `tests/test_gate.py::ReleaseRegroundingTests` — two tests, one of which demonstrates that the fingerprint alone would not have caught it |

### The bullets that still stand, unchanged

- A citation to an evidence record the agent collected but was never shown in any prompt still passes
  the checker. Declared in C-010, not fixed, and `agent/checker.py` is inside the freeze.
- The agent collected `ev-0057` and did not cite it, and read no `warn` lines at all. Still untested
  whether that is a prompt problem, a tool-surface problem or a 7B problem.
- Nothing in the project checks a diagnosis *sentence* against the action it justifies. "The last
  deploy" naming the wrong deploy still passes every automated check there is.

### The record, event by event

Fifteen episodes, each with what happened, who found it, what changed and where to verify it. Eight
of them are the project's own thesis — a claim that looked supported and was not — landing on the
project's own paperwork.

| # | episode | found by | what changed | commit · test · command |
|---|---|---|---|---|
| 1 | **A suite that ran zero tests and printed `OK`.** `tests/__init__.py` was missing on 2026-12-14; the command the contract tells a reader to type checked nothing and exited 0. A guard was added — and Ashwin's reviewer pointed out that the guard lived inside the suite it protects, so it could not fire for the one cause that had actually happened. | the gap by a cross-module check; the guard's flaw by Ashwin's independent reviewer | An **external verifier outside the suite**: `scripts/verify_suite.py` runs the suite as a subprocess, reads the count out of the real output, and fails on zero, missing or below a floor of 200. Its docstring records, in Ashwin's words, that a floor of 200 against 1,047 tests is weak: *"would still allow a substantial reduction."* The ratchet is deliberately deferred until after the held-out run. | `a9fd8000` · `tests/test_suite_is_discoverable.py` · `python3 scripts/verify_suite.py` → OK, 2 invocations, 1051 bare + 1051 discover |
| 2 | **A predictions table composed after the fact.** Claude drafted `packet/audit-note.md` with four items headed *"Predictions, written before the critique"*, formatted as prediction-versus-outcome. No such record existed; they were written by a model that had already read the findings. | Ashwin's independent reviewer, before submission | Relabelled as retrospective observations, the false framing described in audit-note §1 rather than deleted, nothing backdated. Predictions are now committed on their own *before* the review they describe. | `a9fd8000`; [MY-WORDS.md](MY-WORDS.md) at `8cc9816c` is the first pre-registered set |
| 3 | **The agent proposed reverting a deploy that does not exist.** `dp-0007`, in a scenario containing `dp-0001`–`dp-0003`. The gate built a complete, fingerprinted proposal for it with all four citations verified. Every component was correct within its own terms; nothing had ever asked whether the thing being acted on exists. | Ashwin's reviewer, reading `evidence/runs/demo-integration` | C-004 added an existence check in the gate. The refusal names the target, every source searched, and what each source does contain — including `dp-0002`, the deploy the evidence does name. The run is preserved, not deleted. | `a9fd8000` · [evidence/runs/demo-integration/FAILED-RUN.md](evidence/runs/demo-integration/FAILED-RUN.md) · C-004 |
| 4 | **The citation placeholder.** `agent/loop.py` initialised every Claim with `citation_status: "missing"` — not a neutral default but one of the three verdicts §2.2 reserves for the checker. `claims.json` read four `missing` for a run whose four citations all verify, and the harness reported **0 of 4 verified**. Quoting the evaluation would have published a citation-validity figure produced by a placeholder rather than by any check. | the packet-evidence workstream, 2026-12-16, after the harness and the checker disagreed about the same run | C-005: the loop writes `null`, the harness treats `null` as unchecked and runs the checker itself, and neither may treat absence as a pass. | `983a0798` · C-005 · round-trip test loop → checker → harness |
| 5 | **Release-time target validation.** C-004 had put the existence check in `gate.show` only. A deploy that disappears moves `world_version`; a **service** that disappears moves nothing, so the gate would have released an action aimed at something no longer there. Ashwin's ruling: *"I want the target validated again at release. If it disappears or becomes invalid, refuse release and require fresh approval."* He also drew the narrower line on type-matching: *"A rollback should reference an actual deployment ID. Whether rolling back that deployment is the correct decision remains my responsibility."* | Ashwin, ruling on a gap the gate/checker workstream reported | C-008. `gate.release` re-runs the groundedness check against live state after the fingerprint comparison; refusal exits 2 and says a fresh approval is required, not that the run can be retried. Change 2 **reverses** part of C-004, and the two entries say so to each other. | `000bdcbe` · `tests/test_gate.py::ReleaseRegroundingTests` |
| 6 | **Inference latency that was actually a sleeping laptop.** Two separate write-ups attributed machine sleep to model performance: first a "68.3 min → 43.6 s" improvement that compared the wrong run against a wall clock containing an hour of sleep, then a held-out report claiming "a median of 1022 seconds per model call" and a "42× slowdown", blamed on CPU contention from an unrelated automation. 1022 s was wall clock divided by call count — it averaged calls that completed with calls that never did, and reported the quotient as a latency. | Ashwin, both times: *"Verify the timings and correct any comparisons. Separate machine sleep from actual inference performance."* | Every instrumented run records per-call latency, so sleep and inference can be told apart instead of guessed at. The honest figure is ~7 min of inference down to ~2, about **3.4×**, not 95×. `pmset -g log` showed the Mac entering Clamshell Sleep and cycling thirteen times; successful calls ran at a **23.51 s median**, slightly faster than development. | C-011 at `166b893d`, corrected in `17fa5f6a`; `58a63b92` · [evidence/timing/call-timeout-experiment.md](evidence/timing/call-timeout-experiment.md) · [eval/HELD-OUT-ATTEMPT-1.md](eval/HELD-OUT-ATTEMPT-1.md) |
| 7 | **The first held-out attempt, and a complete rerun.** 2026-12-18, 14:59–19:56. The machine was asleep for 93% of the run; nine calls raised `DeadlineExceeded` with recorded durations up to 1012 s against a 240 s deadline. The run is invalid as a measurement of the agent. | Ashwin | The attempt is committed untouched in `a61e925e`, **before any rerun procedure existed**, and reported in full. The rerun was complete, not selective: no scenario was retried on its own, nothing was tuned, and there was no third attempt. Attempt 2 is clean — 0 s asleep, 42 live calls, 0 failed calls. | `a61e925e` then `2c0ecd35` · [eval/HELD-OUT-ATTEMPT-1.md](eval/HELD-OUT-ATTEMPT-1.md) · [eval/RUN-POLICY.md](eval/RUN-POLICY.md) RM-1 at `4382061a` · freeze `b2fa1420` |
| 8 | **Restoring the evidence restored the authorization.** After the planted change was reverted byte for byte and the fingerprint returned to its approved value, `fingerprint_changed` was no longer true — and the gate had to refuse on a different ground or not at all. | Ashwin, at his own terminal: *"Once the system detects a change after approval, I want that approval to remain invalid even if the original evidence is restored. Otherwise, the requirement for fresh human review could be bypassed."* | C-015: a mismatch spends the approval **permanently**, derived from the append-only log rather than stored. Gate-log entry 23 refuses with `approval_spent`, naming entry 22's timestamp as what killed it. C-018 then fixed the console, which had described every spent approval as *"The evidence moved after approval"* — true for as long as the state was unreachable, false from 01:37:57Z onward. | `95e3a33a` (C-015), `143b42b0` (C-018) · [docs/CONTROLLED-FAILURE-RECOVERY.md](docs/CONTROLLED-FAILURE-RECOVERY.md) · gate-log entries 21, 22, 23 |
| 9 | **Four baseline diagnoses nobody was asked to judge.** `results/held-out-B-corrected.json` reported four unscored baseline diagnoses. All four were `answerable: true`, none abstained, each produced a confident diagnosis; under CONTRACT §5 they are judged by the same rule as the agent arm. They were simply never put in front of a person — `--emit-labels` had been run without `--baseline`, so it loaded the **development** baselines and found their labels already present. | Ashwin, reading the report by hand while Claude Code was preparing to declare the passes complete: *"Appendix A requires both arms to be scored under the same rules. Please investigate why these were excluded."* | C-026. Scoring is **manifest-first**: a run named in the manifest with no label file at all is now counted as outstanding rather than invisible. `scripts/scoring_progress.py` prints it. | `dc34f144` · `python3 scripts/scoring_progress.py` → 35 of 35 claims, 30 of 30 verdicts |
| 10 | **Three numbers, never merged.** Citation validity is computed in code by `agent.checker.verify()`. Claim support is a human judgement against `eval/RUBRIC.md` with the true cause hidden. Diagnosis accuracy is a human judgement against the catalogue's `true_cause`. They are reported separately and the harness has a test that fails the build if a headline percentage appears in its output. | the contract, before any code — and vindicated on `dev-stale-cache-01-live-06`, the first run where keeping them apart changed the verdict: valid citations, supported claims, incomplete diagnosis | The result is poor and is reported as such. Citations: **35 of 35 Claim records verify, 92 references, 0 mismatched**. Claim support, held-out: **2 supported, 3 partial, 6 unsupported**. Diagnosis: **1 correct of 22 dev, 0 of 14 held out** — of which a person judged five and none was right. The baseline ended one ahead on each split; exact McNemar, two-sided, **p = 1.00** on both, one discordant pair each, which establishes nothing. | [eval/FINAL-RESULTS.md](eval/FINAL-RESULTS.md) · [eval/RUBRIC.md](eval/RUBRIC.md) · `4dc4eb32` |
| 11 | **Seven gate-log entries written by a tool.** Verifying that the README's gate walkthrough prints the exit codes it claims ran `gate evidence`, `gate show` and `gate approve` against the project's **real** evidence tree. Seven entries arrived in the append-only log on 2026-12-19 between 19:21:41Z and 19:22:07Z. No approval was created and none could have been — `gate.py` refuses `not_a_tty`. But `/api/gate-log` had been reporting `total_genuine 26`, and 26 counted a tool as a reviewer. | Claude Code, unprompted, while checking that the API still reported honestly | C-025. Nothing deleted: all 30 entries stay on disk and in `counts_all`. `evidence/approvals/gate-log-provenance.json` names the seven, `api/reader.py` reports the kinds separately, and `total_genuine` went 26 → 19. The honest conclusion is recorded with it: **the gate log cannot tell who drove it.** The only entry whose humanity the mechanism establishes is the single `approve`. Isolation came next — `scripts/gate_sandbox.py` runs every walkthrough on a temporary copy, and the README's commands now point at it. | `2171d87f` (C-025), `08bf611e` (sandbox) · `tests/test_gate_log_integrity.py` · gate-log sha256 `418af619…`, 30 entries, unchanged since |
| 12 | **Two independent reviews of the frontend and the packet.** The first could not launch Chrome at all and shipped five e2e tests it had verified by hand but never run. The second arrived as a 27-file patch. | external reviewers | Accepted, modified and rejected individually — the factual table is below. | `3ab248c8`, `6ba5799b` |
| 13 | **Three defects that needed a running stack to see.** `service/README.md` had said since it was written that the containers had never been started, because Docker was not running on the machine that built them; the independent review of 2026-12-19 hit the same wall. Docker runs on this machine, so the stack was started. Fault 1 is the one worth looking at: the API served `27.00` from cache while Postgres held `99.99`, with zero errors, normal latency and every health check green. | Claude Code, running the service for the first time | (1) An idle worker logged an ERROR every two seconds against a healthy Redis — the blocking pop and the Lettuce timeout were both 2 s, so the client won the race; 17 of the first 27 lines of a live `worker.log` were that, in a file the agent reads as evidence. (2) The exhausted-pool fault could not fire: the injected latency was a bare `Thread.sleep` running before any connection was borrowed, and a slow query that holds no connection cannot starve a pool. (3) The bad-config deploy record was written twice, same text, same timestamp, because both processes shared the run folder — a duplicated deploy id is a citation a reader cannot resolve, indistinguishable from the fabrication this system exists to detect. All three fixed, then pinned by **Java integration tests that boot the real app against real Postgres and Redis** — no mocks. Each test was verified by reverting its fix and watching it fail. | `74873909` (defects), `0b87807d` (tests) · `service/src/test/java/edu/neu/tracecase/service/LiveDefectRegressionTest.java` · `cd service && ./mvnw test` → Tests run: 3, Failures: 0, Errors: 0, **Skipped: 0** |
| 14 | **A test that waited for a human, found by a stranger on day one.** `tests/test_gate.py::ApproveTests::test_cli_refuses_without_a_tty_with_exit_code_two` drove the gate's `approve` CLI against the **real** `sys.stdin`, on an assumption written into a comment: *"under the test runner [stdin] is not a terminal."* True under a pipe, which is how every run on the build machine had ever been launched, and false in a shell. Pavithra Prasad ran `python3 -m unittest` from a terminal on her own Mac on 2026-12-20. It printed the proposal, stopped at `Your name:`, and waited. She pressed Enter and it finished `OK` in 76 seconds. **Pressing Enter sends an empty approver, which the gate refuses as `no_approver` — also exit 2.** The test asserted only the exit code, so it had been reporting success while never once reaching the `not_a_tty` branch it is named after. | **Pavithra Prasad**, a person who had not seen the project, on the first command in the README | Reproduced here under a real pty before anything was changed. `agent/gate.py` is inside `freeze-1-2026-12-18` and was **not touched** — the gate was right both times; the test was wrong. The test now injects a non-tty stdin and **asserts the logged refusal reason**; a companion test exhibits the `no_approver` path with a fake tty to show that exit 2 alone establishes nothing; and a new source ratchet forbids the whole class. Her run also produced three documentation failures and, indirectly, a red Python 3.9 suite the README claimed was green. | `162f529e` · `tests/test_suite_never_reads_the_real_stdin.py` (3 tests, negative-controlled against the pre-fix file) · whole suite under a real pty → **1051 tests, OK, 10.8 s, no prompt** · [STRANGER-RUN.md](STRANGER-RUN.md) §4 |
| 15 | **A rehearsal wrote into preserved evidence, and no check was watching.** An independent review on 2026-12-20 found `evidence/controlled-failure/dev-stale-cache-01-live-06/history.jsonl` at four entries where the ruling of 2026-12-18 describes two. The new pair -- `planted` 20:16:12Z, `restored` 20:16:15Z, three seconds apart -- was written by `change-demo`; the fingerprint shown on camera is stamped 20:15:06Z, sixty-six seconds earlier, which is the whole basis for calling it the recording session -- the file records no user, host or terminal, so this is two clocks agreeing, not an attribution (**G7** again, on a second file). `--status`, which is what the kept footage shows, cannot write: only `plant()` and `restore()` append. | the independent review of 2026-12-20; not me, and not Claude Code | **The two entries were kept.** `history.jsonl` is append-only and the ruling's own Preservation list says so; deleting two truthful lines to match a sentence written two days earlier is the exact failure this project was built to detect. Nothing else moved -- the evidence files hash to their approved values, `planted : no`, live fingerprint == approved fingerprint, gate log still 30 entries at `418af619...`, still 61 run folders, scored reports still 4 of 4. What it exposed is that `scripts/gate_sandbox.py` protects the **gate** from demonstrations and nothing protects `change-demo`: the protocol relies on the operator typing `--status`. The recording checklist and the rehearsal step both verify the gate log and the run count, and both passed. **Not fixed** -- a code change on the demonstration path with no time to test it -- and recorded as **G8** instead. | [docs/EVIDENCE-APPEND-2026-12-20.md](docs/EVIDENCE-APPEND-2026-12-20.md) · [packet/audit-note.md](packet/audit-note.md) G8 · `evidence/controlled-failure/dev-stale-cache-01-live-06/RULING.md` (unedited) |

### What was accepted, modified and rejected from Claude and from the reviewers — the factual record

This table is the evidence, not the judgement. **Ashwin's own account is the section below**, and it is
not written yet.

| proposal | source | outcome |
|---|---|---|
| "The agent has no way to discover what the run contained" — add a fourth tool or an inventory | Claude Code, diagnosing the first live model run | **Rejected after checking.** Ashwin read the tools himself: `read_deploys` accepts empty arguments, `query_traces` discovers traces without an id, `read_logs` defaults to `api`. All three already worked. Claude verified this and withdrew the diagnosis. The real defect was a prompt that hid three affordances and an example that taught the model to pass a placeholder. |
| Mark prediction P-R2 confirmed by the first live run | Claude Code | **Rejected.** P-R2 is about telling similar symptoms apart and knowing when to abstain; a tool-use failure tests neither. **P-R2 stays pending**, and will be scored against the development scenarios or not at all. |
| Context-window overflow explains both the `noop` steps and the repeated `read_deploys` calls | Claude Code, on `-live-02` | **Measurement accepted, attribution rejected.** Steps 2–4 were already repeats while the prompt held a handful of records. Ashwin asked for the experiment instead of the story: `evidence/context/truncation-experiment.md`, and C-009 now carries a correction saying which of its paragraphs were hypothesis. |
| C-009 option 2: raise `num_ctx` | Claude Code | **Rejected.** It postpones the overflow and breaks parity with the baseline arm, which is under the same ceiling. Options 1 and 3 taken; option 4 (shrink the sample) rejected — the sample stays at 18. |
| CONTRACT §6 as literally written: `change-demo` "plants a change in a cited log line inside a copy of the run" | the contract, written months before any run existed | **Modified, and the amendment written down.** The literal sentence is unbuildable without forging an approval record with a real name on it for a decision nobody made. C-013 changes the run itself, copies the pristine original aside, and makes `--restore` byte exact. Writing C-013 took longer than writing the tool. |
| First frontend review patch: rename "Not measured" to "Coverage and review status"; drop "unscored is not a pass"; replace the concrete admission that experiment A's baseline truncated on every run with "check each experiment for truncation"; delete the docstrings recording why the report is chosen by rule and never by date | external reviewer | **Modified: the functional fixes taken, every softening rejected.** Taken as supplied: the structural report validator, the split/experiment selector, `playwright.config.ts` honouring `TRACECASE_UI`, relative `/api` URLs, the `data?.provenance?.note` crash, `claims.unscored` instead of `claims_total`, real baseline diagnosis counts. One defect in the patch was fixed rather than carried: held-out status read "reported" as soon as both experiments had a run folder, which would have published a clean-sounding state over a comparison that does not hold. |
| Second review patch (27 files): `scrub_home` regex, "genuine" → "unflagged" across the console, database isolation on ports 55432/56379, portable sanitising, README gate commands via the sandbox, resource cleanup, an unsigned `SIGNOFF.md`, Canvas packaging with the recording | external reviewer | **Accepted, with two stale sub-labels in `Overview.tsx` replaced and the SOURCES.md assistance paragraph restructured.** The patch's claim about how the scoring responses were drafted is marked in `SOURCES.md` for Ashwin to confirm, because the repository cannot verify it either way. `SIGNOFF.md` is an unsigned draft and grants no release authority. |
| Delete the seven tool-written gate-log entries | the obvious tidy-up | **Rejected.** The log is append-only; a log that gets tidied when its contents are inconvenient is worth nothing. Settled in C-012 and unchanged because the entries are Claude Code's own. |

### Traceability, stated plainly

| what | where |
|---|---|
| contract deviations, each with the rejected alternative | [docs/CONTRACT-CHANGES.md](docs/CONTRACT-CHANGES.md), C-001 … C-028 |
| pre-registered predictions, committed before the review they describe | [MY-WORDS.md](MY-WORDS.md), `8cc9816c` |
| the frozen system | `eval/freeze.json`, 19 files, `6984cef2b30e…` — `python3 scripts/verify_freeze.py` reports UNCHANGED |
| every run, including the failures | `evidence/runs/`, 61 folders; `eval/RUN-MANIFEST.json` names which one counts and why each other is excluded |
| the gate's whole history | `evidence/approvals/gate-log.jsonl`, 30 entries, append-only, 15 `show` · 1 `approve` · 14 `refused` |
| the suites | `python3 -m unittest -q` → 1047 OK · `cd service && ./mvnw test` → 3 OK, 0 skipped · `cd web && npx vitest run` → 38 · `npx playwright test` → 70, 0 skipped |
| that the links mean what they say | `python3 scripts/claimcheck.py` → 643 links, 0 broken |

### What is still unresolved, as of 2026-12-19

- **The agent is not good at this.** One correct diagnosis in twenty-two development runs, none in
  fourteen held-out runs. That is the result, it is reported as the result, and no part of the packet
  claims otherwise.
- **The citation/claim/diagnosis gap is the finding, not a defect to be fixed before submission.**
  Every citation the agent made resolves. Most of the claims built on them are partial or unsupported.
  Almost none of the diagnoses are right. A system can be perfectly honest about its evidence and still
  be wrong about what the evidence means.
- A citation to a record the agent collected but was never shown still passes the checker (C-010).
- No automated check compares a diagnosis *sentence* against the action it justifies.
- `verify_suite.py`'s floor of 200 is a collapse detector, not a completeness check. The ratchet —
  per-module counts, or the count pinned at the freeze — is designed and deliberately not built.
- P-R2 is unscored and will stay unscored unless it is scored against the development scenarios.
- The gate log cannot tell who drove it. The provenance file annotates what is known; it does not make
  the log able to authenticate a person.
- Whether the `ev-0057` miss and the unread `warn` lines are a prompt problem, a tool-surface problem
  or a 7B problem is untested.

---

## What I took from Claude, and what I did not

**Ashwin, 2026-12-19. My own words.**

I decided to use Ollama locally because I wanted to evaluate the project against a real model without
depending on paid API access. I also accepted the recommendation to repeat the complete held-out
evaluation after identifying the laptop sleep issue. I required the original attempt to remain
preserved, prohibited selective retries and kept the frozen configuration unchanged.

I modified the approval mechanism because I was uncomfortable with validating an action only when it
was proposed. I required validation again at release, including whether the target still existed and
matched the intended action type. I also decided that restoring evidence should never automatically
restore an invalidated approval.

I rejected the recommendation to introduce another discovery tool because the existing tools already
supported discovery. I also questioned the reported performance improvement and required machine sleep
to be separated from actual inference time before accepting any performance conclusion.

One thing I learned was that an explanation can sound convincing even when the evidence behind it is
incomplete. I became more careful about distinguishing observations, assumptions and verified
conclusions.

My rule going forward is to delegate repetitive implementation and verification tasks while retaining
responsibility for defining success, interpreting evidence, evaluating risks and authorizing
consequential actions.

### The evidence behind each of those, for a reader who wants to check

*Added by Claude Code. Not his words — the commits, tests and files his paragraphs refer to.*

| what he says | where it is |
|---|---|
| **Took:** ollama locally, no paid API | C-006, `734aba17`. The `anthropic` adapter is implemented and tested and **has never been called**; `ANTHROPIC_API_KEY` was never set on this machine |
| **Took:** the complete held-out rerun, original preserved, no selective retries, freeze unchanged | attempt 1 committed untouched in `a61e925e` **before any rerun procedure existed**, reported in full at [eval/HELD-OUT-ATTEMPT-1.md](eval/HELD-OUT-ATTEMPT-1.md); attempt 2 at `2c0ecd35`; `python3 scripts/verify_freeze.py` reports UNCHANGED across both |
| **Modified:** validate the target again at release, and type-match it | C-008, `000bdcbe`. `agent/gate.py:1124` with `stage="release"`; `tests/test_gate.py::ReleaseRegroundingTests`, whose second test shows the fingerprint alone would not have caught it. Change 2 **reverses** part of C-004 and both entries say so |
| **Modified:** restored evidence never restores an approval | C-015, `95e3a33a`. Gate-log entry 23, `approval_spent`, naming entry 22's timestamp as what killed it. C-018 (`143b42b0`) then fixed the console sentence that only this state could falsify |
| **Rejected:** a fourth discovery tool | `f135668c` then `e7009d69` — *"Record Ashwin's evaluation rulings and correct my diagnosis."* `read_deploys` accepts empty arguments, `query_traces` discovers traces without an id, `read_logs` defaults to `api` |
| **Rejected:** the performance claim until sleep was separated from inference | C-011 corrected in `17fa5f6a`; `58a63b92`. `pmset -g log` showed thirteen sleep cycles; successful calls ran at a 23.51 s median. **~7 min of inference down to ~2, about 3.4×, not 95×** |
| **Learned:** an explanation can sound convincing on incomplete evidence | three instances on record — the predictions table composed after the fact (`a9fd8000`), the "no way to discover the run" diagnosis (`e7009d69`), and the truncation attribution (`17fa5f6a`). In all three the **measurement** was sound and the **explanation** was not, and nothing in the write-up distinguished them |

## What I would do differently

**Ashwin, 2026-12-19. My own words.**

If I started this project again, I would establish independent verification mechanisms earlier. I would
test the documented commands from a clean environment before expanding the implementation, especially
after discovering that a successful test command could execute zero tests.

I would also design the evaluation around explicit run manifests, measurement units, timeout handling
and failure classifications from the beginning. Several corrections became necessary because the
reporting machinery itself made assumptions that had not been tested.

I would introduce adversarial integration tests earlier, particularly for approval invalidation,
evidence changes, missing action targets and the distinction between citation validity and claim
support.

I would involve a second independent human evaluator and establish acceptance thresholds before running
future experiments. I would also test a wider range of incident mechanisms and model configurations
before considering broader deployment.

The most important change I would make is spending more time testing situations where the system
appears successful despite being wrong. Those were the failures that challenged my confidence in the
system most.

### Which of those are already started, and which are not

*Added by Claude Code, so the section records a distance rather than an intention. Not his words.*

| what he would do differently | state today |
|---|---|
| independent verification earlier | **partly done, late.** `scripts/verify_suite.py` exists and runs the suite as a subprocess from outside it — built *after* his reviewer pointed out that the first guard lived inside the suite it protected. Its own docstring records that its floor of 200 against 1,047 tests is a collapse detector, not a ratchet |
| clean-environment testing of the documented commands | **done, late.** A fresh clone under a different project root and `HOME` passes; `claimcheck.py` resolves **91 command paths** out of 108 fenced blocks. Another machine is **Gap Account G6**: **narrowed on 2026-12-20**, when Pavithra Prasad ran the suite, claimcheck and the frontend on her own Mac and the suite stopped and waited for her input. Still open for Docker, the live service, Ollama and the gate |
| explicit run manifests, units, timeouts, failure classes from the start | **all four retrofitted, each as a contract change.** Manifest: RM-1, `4382061a`. Units: `1fb6f5e6` *"Say which unit the citation numbers are in."* Timeouts: C-010 and C-011. Failure classes: C-019, C-020, C-021 |
| adversarial integration tests earlier | **the four he names all exist now.** Approval invalidation: `tests/test_gate.py::ControlledFailureTests`. Evidence changes: C-013 `change-demo` with byte-exact `--restore`. Missing action targets: C-004 and C-008. Citation validity vs claim support: the two are computed by different parties and `eval/harness.py` fails the build if a headline percentage appears |
| a second evaluator, and thresholds set before the experiment | **neither done.** One rater, no inter-rater agreement — Gap Account **G2**, and the first of the five conditions in his R4 decision |
| wider incident mechanisms and model configurations | **not done.** 18 scenarios, one model (`qwen2.5:7b`), one machine. Only the prompt was varied, in the optional P2 comparison |
| test where the system *appears* successful | **the project's own finding, not yet a practice.** Three instances are on record — a suite printing `OK` having run nothing, a `citation_status: "missing"` placeholder that made four verified citations read as failures, and the `dp-0007` proposal that passed every check the system had. Nothing in this repository systematically hunts that class; `verify_suite.py` is the single piece built on the principle |

---

## Where each Frictional criterion is answered in this file

*An index, added 2026-12-19 by Claude Code so a reader does not have to hunt. It claims nothing the
sections above do not already say.*

| criterion | where | what is there |
|---|---|---|
| **1. Specific, honest accounts of what I tried and what happened (8)** | the fifteen dated entries, 2026-12-14 to 2026-12-20 | Every one is an unsuccessful attempt or a correction, reported as such: three failures that looked like success, a test that passed on Monday and failed on Wednesday, two live runs that both failed before reaching the question, a 2,904-second step, a proposal for a deploy that does not exist, and a held-out attempt lost to a sleeping laptop |
| **2. What I checked, changed, learned, and what is unresolved (8)** | the dated entries, plus *Still unresolved, as of 2026-12-17* preserved intact, plus the 2026-12-19 reconciliation that corrects four of its bullets without editing it, plus *What is still unresolved, as of 2026-12-19* | The unresolved list is current and leads with the result itself: 1 correct diagnosis of 22 on dev, 0 of 14 held out |
| **3. What I accepted, modified or rejected from Claude (5)** | *What I took from Claude, and what I did not* — **Ashwin's words**, with an evidence table beside it; and the accept/modify/reject table in the reconciliation | Six specific decisions with commits: ollama and the complete rerun taken; release-time re-validation and permanent approval spending added against Claude's design; a fourth discovery tool and a performance claim rejected |
| **4. Traceability to commits, prompts and tests (4)** | throughout, and the traceability table in the reconciliation | Twenty-one commit hashes, each checked against `git log`; the frozen manifest and its fingerprint; the 30-entry gate log; the four suites and the commands that run them |

**What this file does not do.** It does not claim the premortem document predated the code — only the
prediction did, and [packet/premortem.md](packet/premortem.md) §1 and §6 set out exactly what git
proves and what it does not. It does not count an unsuccessful attempt as a success. And it does not
present any explanation as a measurement; where the two were confused, the correction is in the file
rather than the original being quietly replaced.

