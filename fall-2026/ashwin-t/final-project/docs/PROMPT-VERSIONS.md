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
than it measured:

1. **9 of 9 `revert_deploy` is not by itself evidence of anchoring.** Two
   thirds of the catalogue is deploy-caused and the gate declares only two
   actions. A correct agent would pick `revert_deploy` most of the time. The
   action-level claim was withdrawn in `eval/ANCHORING.md` §3 and stays
   withdrawn.
2. **n = 11, one model, temperature 0.** This is a development observation,
   not a result.
3. **Nobody has run the counterfactual.** Until the same scenarios run under
   `P-2`, the honest statement is that the prompt contains a leak, not that
   the leak changed any particular answer.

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

**Not yet run.** The default is **P-1** and stays P-1 until the comparison
has been made. Changing the default first would mean every arm already
measured was measured against a prompt no longer in the file.

What has to happen, in order:

1. The three development arms finish (`scripts/run_dev_arms.sh`). Two runs
   sharing one 7B model on one laptop measure contention, not prompts.
2. The 11 selected development scenarios re-run under `P-2`, at the same
   settings as their `P-1` counterparts: experiment A, `num_ctx` 8192, same
   step and time budgets. Same scenarios, one variable.
3. The counts in `eval/ANCHORING.md` §2 recomputed over the `P-2` runs with
   `scripts/anchoring_counts.py` and set beside the `P-1` figures.
4. Whichever way it comes out, written down. A prompt change that does not
   move the numbers is a result, not a failure, and reporting it as one is
   the whole point of versioning the prompt instead of editing it.

Until step 4, no claim is made here about whether `P-2` changes anything.

## Reproducing either version

```bash
python3 -m agent run --run-dir faults/scenarios/stale-cache-01 --run-id demo-p1 --prompt-version P-1
```

```bash
python3 -m agent run --run-dir faults/scenarios/stale-cache-01 --run-id demo-p2 --prompt-version P-2
```

`tests/test_prompt_versions.py` pins that the two differ, that `P-1` has not
drifted, that `P-2` shows only action names the gate accepts, and that
neither version contains any `scenario_id` or `true_cause` from the
catalogue.
