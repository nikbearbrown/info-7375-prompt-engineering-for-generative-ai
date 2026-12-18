# FRICTIONAL — what actually happened

Ashwin Thankachan · INFO 7375 · TraceCase final project.

**How to read this file.** Claude Code assembled the dated record below from commits, command output
and the build workstreams' reports. Every number in it is reproducible from a file in this repository.
**My own reflections are not written yet** — the sections marked *Ashwin, pending* are mine to fill and
nobody may fill them for me. My decisions and predictions as I made them are in
[MY-WORDS.md](MY-WORDS.md), which is a separate file on purpose.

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

The scenario contains three deploys: `dp-0001`, `dp-0002`, `dp-0003`. There is no `dp-0007`. The real
cause is `dp-0002`. The agent proposed reverting a deploy that does not exist — **and the gate built a
complete, fingerprinted proposal for it, with all four citations verified.**

Every component was correct within its own terms. The checker verified that cited locators resolved;
they did. Nothing in the system had ever asked whether the thing being acted on exists. Citation
validity was carrying more weight than it can bear.

The run is preserved at
[evidence/runs/demo-integration/FAILED-RUN.md](evidence/runs/demo-integration/FAILED-RUN.md) rather than
deleted. C-004 added an existence check in the gate; the refusal it now produces names the target, every
source searched, and what each source does contain — including `dp-0002`, so it points a person at the
right thing instead of only saying no.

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

## What I took from Claude, and what I did not

*Ashwin, pending.*

## What I would do differently

*Ashwin, pending.*
