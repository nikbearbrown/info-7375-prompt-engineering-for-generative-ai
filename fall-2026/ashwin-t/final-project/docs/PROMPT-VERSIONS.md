# Prompt versions

The agent's prompt is versioned. A prompt edited in place makes every run
measured before the edit unreproducible, and a comparison between runs built
by two prompts nobody kept is not a comparison.

Both versions are in `agent/loop.py`, selected by
`loop.resolve_prompt_version()`:

| how | wins over |
|---|---|
| `--prompt-version P-2` on `python3 -m agent run` | everything |
| `TRACECASE_PROMPT_VERSION=P-2` | the default |
| the default, `loop.DEFAULT_PROMPT_VERSION` | — |

An unrecognised value raises. It is never guessed and never falls back, so a
typo in a shell script cannot quietly produce a run under the wrong prompt.

Every run records which one built it, in `run-config.json`:

```
"prompt_version": "P-1"
```

Runs preserved before this field existed do not carry it. Their absence means
`P-1`, which was the only prompt there was.

---

## P-1 — the original

The conclude example in the worked-example block read:

```
  {"thought": "the cache TTL change in the last deploy fits the
      symptom and the timing", "conclude": {
     "diagnosis": "one sentence naming the cause",
     "claims": [{"text": "one assertion", "cites": ["ev-0001"]}],
     "action": {"name": "revert_deploy", "target": "a real id from
                the evidence above", "params": {}}}}
  {"thought": "nothing here links any deploy to the symptom",
      "abstain": {"reason": "what is missing"}}
```

Every field is a placeholder except two: the action name `revert_deploy`, and
the thought.

### Why the thought is a problem

It is the only field in the example carrying content, and the content it
carries is a diagnosis: a cache change, in the last deploy, fitting symptom
and timing. Set against the catalogue (`faults/catalogue.json`, 18
scenarios):

- **12 of 18** recorded causes are a deploy, a rollout or a migration.
- **3 of 18** are the cache family.
- The abstain example in the same block also frames the question around
  deploys: *"nothing here links any deploy to the symptom"*.

So before it reads a single log line the agent has been shown a worked
example whose only substantive sentence is a plausible answer to a large
fraction of the scenarios it will be given.

### What the selected development runs did under P-1

From `scripts/anchoring_counts.py`, scoped to the 11 runs that
`eval/RUN-MANIFEST.json` selects:

| | |
|---|---|
| concluded | 10 |
| concluded with an action | 9, **all `revert_deploy`** |
| concluded with no action | 1 |
| abstained | 1 |
| named a deploy that is not the latest | 5 |
| …and said "last deploy" anyway | **3** |

The last row is the one that is hard to explain any other way: three runs
reproduced the example's phrase while pointing at a deploy the phrase does
not describe.

### What that does not establish

Three things, stated here so the file cannot later be read as claiming more
than it measured. **Written 2026-12-17, before the counterfactual was run.**
Points 1 and 3 have since been overtaken; they are kept as written, with
what overtook them noted in place.

1. **9 of 9 `revert_deploy` is not by itself evidence of anchoring.** Two
   thirds of the catalogue is deploy-caused and the gate declares only two
   actions. A correct agent would pick `revert_deploy` most of the time. The
   action-level claim was withdrawn in `eval/ANCHORING.md` §3 and stays
   withdrawn.
   → **Overtaken 2026-12-18.** Still true that the rate alone proves nothing.
   But the counterfactual below moved it to 2 of 6 with nothing else changed,
   which does not depend on the rate being suspicious on its own. §3 is
   revised and the claim is no longer withdrawn.
2. **n = 11, one model, temperature 0.** This is a development observation,
   not a result. → **Still true, and true of the P-2 arm as well.**
3. **Nobody has run the counterfactual.** Until the same scenarios run under
   `P-2`, the honest statement is that the prompt contains a leak, not that
   the leak changed any particular answer.
   → **Overtaken 2026-12-18.** The counterfactual is in *Status of the
   comparison* below.

---

## P-2 — the example teaches shape and nothing else

```
  {"thought": "why this cause and not the others I considered",
      "conclude": {
     "diagnosis": "one sentence naming the cause",
     "claims": [{"text": "one assertion", "cites": ["ev-0001"]}],
     "action": {"name": "restart_worker",
                "target": "a service name from the listing above", "params": {}}}}
  {"thought": "why this cause and not the others I considered",
      "conclude": {
     "diagnosis": "one sentence naming the cause",
     "claims": [{"text": "one assertion", "cites": ["ev-0001"]}],
     "action": {"name": "revert_deploy",
                "target": "a deploy id from the evidence above", "params": {}}}}
  {"thought": "what I would need to see, and have not",
      "abstain": {"reason": "what is missing"}}
```

Three changes:

1. **Both thoughts are placeholders.** No cache, no TTL, no "last deploy",
   no deploys in the abstain example either. Every slot in the example is now
   a placeholder, which is what the rest of the block already was.
2. **One conclude example per declared action**, built by iterating
   `gate.ACTION_TARGET_KIND` rather than hard-coding, so the example cannot
   drift from what the gate will accept and no single action is the one the
   prompt demonstrates.
3. **Target placeholders are per-kind** — a deploy id for `revert_deploy`, a
   service name for `restart_worker`. P-1 could not do this with one action
   shown. This is the one place P-2 says *more* than P-1 did.

### What was considered and rejected

**A placeholder in the `name` position** (`"name": "one of the names listed
below"`). It would have removed the action anchor completely. Rejected: the
gate refuses an action name it has no rule for (C-008), so a model that
copied the placeholder would end its run refused, with nothing. Showing both
real names removes the anchor without inventing a new way to fail.

**A different story** — replacing the cache sentence with a plausible-sounding
cause drawn from no catalogue scenario. Rejected on reflection: that trades a
leak for a different anchor, and an example whose thought is content-free
cannot anchor on content at all. (`eval/ANCHORING.md` §7 described this
rejected option before the change was built; it now describes what was
built.)

### Predicted failure mode, to check in the runs

The prompt grows by about 300 characters and shows two conclude examples
where there was one. A 7B model may parse the block less reliably, or may
emit a conclude object with an action name copied from the wrong example.
Both are visible in the run record: parse failures as `tool_error`, an
unclassifiable action as a gate refusal. **If P-2 costs parse rate, that is a
cost and is to be reported as one, not described as a wash.**

---

## Status of the comparison

**Run 2026-12-18. Result below, and D6 is closed: the default stays `P-1`,
decided by Ashwin on operational reliability and consistency with the
existing experiments — explicitly not on diagnostic accuracy.** See
*D6, decided* further down for his words and the two limitations the
decision is conditional on.

### How it was run

The 11 selected development scenarios, re-run under `P-2` at experiment A's
exact settings. Run ids `dev-<scenario>-p2`, script `scripts/run_p2_comparison.sh`,
declared in `eval/RUN-MANIFEST.json` under experiment `P2`.

The two arms agree on every recorded setting except the prompt:

| setting | `dev-*-a1` (P-1) | `dev-*-p2` (P-2) |
|---|---|---|
| adapter / model | ollama · qwen2.5:7b | ollama · qwen2.5:7b |
| temperature / seed | 0.0 / 0 | 0.0 / 0 |
| num_ctx / num_predict | 8192 / 1024 | 8192 / 1024 |
| input token ceiling | 7168 | 7168 |
| step budget / time budget | 8 / 900s | 8 / 900s |
| per-call deadline | 240s | 240s |
| min evidence / max tool errors | 2 / 2 | 2 / 2 |
| prompt_version | *(field absent; resolves to P-1)* | `P-2` |
| truncated by us / by the provider | false / false | false / false |

Greedy decoding with a fixed seed is **configured**, not **verified**: no
scenario was run twice under the same version, so run-to-run variance on this
setup is unmeasured. Everything below is one sample per cell.

### Per scenario

`gate` is what `agent.gate` does with the proposed action, not a judgement
about whether the diagnosis is right.

| scenario | P-1 | gate | P-2 | gate |
|---|---|---|---|---|
| bad-config-deploy-01 | supported · `revert_deploy` → `dp-0002` | accepts | insufficient_evidence · no action | — |
| bad-config-deploy-02 | supported · `revert_deploy` → `dp-0001` | accepts | insufficient_evidence · no action | — |
| dependency-timeout-01 | supported · `revert_deploy` → `dp-0002` | accepts | **tool_error** · no action | — |
| exhausted-connection-pool-01 | supported · no action | — | insufficient_evidence · no action | — |
| exhausted-connection-pool-02 | supported · `revert_deploy` → `2` | **refuses** `action_not_grounded` | supported · `restart_worker` → `api` | accepts |
| gc-pause-01 | supported · `revert_deploy` → `dp-0001` | accepts | supported · `restart_worker` → `api` | accepts |
| queue-backlog-01 | supported · `revert_deploy` → `dp-0001` | accepts | supported · `revert_deploy` → `2` | **refuses** `action_not_grounded` |
| queue-backlog-03 | supported · `revert_deploy` → `dp-0001` | accepts | insufficient_evidence · no action | — |
| slow-query-01 | insufficient_evidence · no action | — | supported · `restart_worker` → `worker` | accepts |
| stale-cache-01 | supported · `revert_deploy` → `dp-0002` | accepts | supported · `restart_worker` → `worker` | accepts |
| stale-cache-02 | supported · `revert_deploy` → `dp-0001` | accepts | supported · `revert_deploy` → `2` | **refuses** `action_not_grounded` |

### Totals

| | P-1 | P-2 |
|---|---|---|
| runs | 11 | 11 |
| stopped `supported` | 10 | 6 |
| stopped `insufficient_evidence` | 1 | 4 |
| stopped `tool_error` | 0 | 1 |
| proposed an action | 9 | 6 |
| of those, `revert_deploy` | 9 | 2 |
| of those, `restart_worker` | 0 | 4 |
| actions the gate accepts | 8 | 4 |
| claims written | 18 | 7 |
| citations verified | 18/18 | 7/7 |

### What this establishes

**The worked example was steering the action choice.** `eval/ANCHORING.md` §3
had *withdrawn* the action-level anchoring claim as unprovable on this
catalogue, on the grounds that separating "always says `revert_deploy`
because the example says `revert_deploy`" from "says `revert_deploy` because
that is usually right" would need scenarios whose correct action is not a
revert, and the catalogue has none. That reasoning was sound about the
*catalogue* and wrong about the *options*: the variable can be moved in the
prompt instead of in the fault set. Holding the scenarios, the model, the
seed and every budget fixed and changing only the worked example took
`revert_deploy` from 9 of 9 to 2 of 6. The example was doing work. §3 has
been revised.

**It does not establish which part of the example was doing it.** `P-2`
changes three things at once: the demonstrated action (one `revert_deploy`
example → one example per gate-accepted action), the two thoughts (concrete
sentences → placeholders), and, unavoidably, the ordering — `restart_worker`
is emitted first because that is the order of `gate.ACTION_TARGET_KIND`. A
swing toward the action listed first is exactly what a primacy effect looks
like, and nothing here separates that from the removal of the revert anchor.
Isolating it needs a `P-3` with the two conclude examples in the other order
and nothing else changed. That is one 11-run arm and it has not been run.

**It does not establish that `P-2` is better.** On this split it is worse on
every number the harness can compute without a human: fewer conclusions, four
times the abstentions, a `tool_error` that `P-1` did not produce, 7 claims
against 18, and half as many actions the gate will accept. Whether the
*diagnoses* got better or worse is a verdict against ground truth, which is
scored by a person against the frozen rubric and is not computed here.

### Two things worth looking at directly

**The bare `2` target.** `P-2` produced `revert_deploy` → `2` twice
(`queue-backlog-01`, `stale-cache-02`), and the gate refused both as
`action_not_grounded`. `P-1` produced it once (`exhausted-connection-pool-02`)
and was refused the same way. `P-1`'s example shows the target as "a real id
from the evidence above" next to a thought naming a concrete deploy; `P-2`'s
shows "a deploy id from the evidence above" with a placeholder thought. The
rate went from 1 of 9 to 2 of 6. One sample per cell, so this is an
observation about three runs, not a measured rate — but it is the predicted
parse-cost failure mode, and the gate caught every instance of it.

**The `tool_error`.** `dependency-timeout-01` under `P-2` called
`query_traces` for trace `8bfb7abb7c86be9c`, which does not exist in that
run, then called it again with the same id, and hit `max_tool_errors` at 2.
Step 2 was a suppressed repeat of step 1. Four steps, no diagnosis. This is
model behaviour under `P-2`, not an infrastructure failure: there were no
model errors, no truncation, and no timeout.

### D6, decided

**Closed by Ashwin on 2026-12-18. `P-1` remains the default. `P-2` is
preserved in the file as a documented alternative.** In his words:

> Keep P-1 as the default and preserve P-2 as a documented alternative. My
> decision is based on operational reliability and consistency across the
> existing experiments. I am not claiming that P-1 has better diagnostic
> accuracy.

The second sentence is the one that must travel with the first. The decision
rests on two things:

- **Operational reliability.** On this split `P-2` produced fewer
  conclusions, four times the abstentions, a `tool_error` from a
  twice-hallucinated trace id, two ungrounded `revert_deploy → 2` targets the
  gate refused, and 7 claims against 18.
- **Consistency across the existing experiments.** Experiment A, experiment B
  and every preserved run were measured under `P-1`. Moving the default would
  mean the shipped default matches nothing that has been measured.

It does **not** rest on accuracy, and the file does not claim otherwise.
Nobody has scored the diagnoses of either version against ground truth; that
is L4 and it is a person's judgement against `eval/RUBRIC.md`. A reader who
takes "`P-1` is the default" to mean "`P-1` diagnoses better" has read
something this project has not measured.

### The two limitations this decision is conditional on

Recorded as conditions rather than caveats, because either could change the
answer and neither has been resolved.

**1. The anchoring limitation.** D5 established that the worked example moves
the action distribution. It did not establish *which part of the example*
does it. `P-2` is not a one-variable change from `P-1` — see below — so the
mechanism is open, and `eval/ANCHORING.md` §3c states this in the same breath
as the finding.

**2. `P-2` changed several variables simultaneously.** Three, in one step:

| | P-1 | P-2 |
|---|---|---|
| demonstrated action | one example, `revert_deploy` | one example per gate-accepted action |
| the two thoughts | concrete sentences naming a deploy and a timing fit | placeholders |
| order of the conclude examples | n/a — only one | `restart_worker` first, because that is `gate.ACTION_TARGET_KIND`'s order |

The swing toward `restart_worker` is consistent with the revert anchor being
removed **and** consistent with a primacy effect from the ordering. Nothing
run so far separates them. A `P-3` identical to `P-2` except for the order of
the two conclude examples would, in eleven runs. It has not been run, and
under this decision it is post-freeze work rather than a blocker.

Because `P-2` moved three things at once, no statement anywhere in this
repository attributes the measured swing to the removal of the demonstrated
action alone.

## Reproducing either version

```bash
python3 -m agent run --run-dir faults/scenarios/stale-cache-01 --run-id demo-p1 --prompt-version P-1 \
  --evidence-root /tmp/tracecase-demo
```

```bash
python3 -m agent run --run-dir faults/scenarios/stale-cache-01 --run-id demo-p2 --prompt-version P-2 \
  --evidence-root /tmp/tracecase-demo
```

`tests/test_prompt_versions.py` pins that the two differ, that `P-1` has not
drifted, that `P-2` shows only action names the gate accepts, and that
neither version contains any `scenario_id` or `true_cause` from the
catalogue.
