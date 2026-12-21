# Does the worked example in the prompt decide the answer?

*Counting and write-up by Claude, under Ashwin's direction. Every figure comes from
`scripts/anchoring_counts.py`, which reads `eval/RUN-MANIFEST.json` and prints the table below;
§7 says how to re-run it. The judgements this file refuses to make — whether a diagnosis is
wrong, and by how much — are Ashwin's, against `eval/RUBRIC.md`.*

**Development cases only.** No held-out scenario has been run, looked at, or counted.
**Nothing here is a score.**

---

## 0. Two sets, and this file never mixes them

Ashwin's correction, 2026-12-17, on the first draft of this file:

> "ANCHORING.md still reports ten rollback actions. The selected development runs contain nine
> rollback actions and one null action. Recompute all related counts directly from the evaluation
> manifest." … "The anchoring analysis includes live-06 despite its exclusion from the scored
> evaluation. Separate historical observations from official evaluation measurements."

Both were right, and both came from the same mistake: the first draft globbed `evidence/runs/dev-*`
for `draft.json` files. That pulls in preserved development records the manifest excludes —
including `dev-stale-cache-01-live-06`, the gate demonstration artifact — and it counted a draft
carrying a **null action** as though it had proposed one. Globbing a directory is not a way to
decide what counts. The manifest is.

So there are two sets here and no count spans them:

| | runs | source |
|---|---|---|
| **SELECTED** — the measurement | 11 | `eval/RUN-MANIFEST.json`, `entries` where arm = agent and experiment = A |
| **HISTORY** — observation only | 7 | the same file's `excluded` list |

Every number in §2–§5 is SELECTED. §6 is HISTORY and is labelled as not a measurement.

---

## 1. The suspicion

The prompt the agent is given contains exactly one worked `conclude` example
(`agent/loop.py:358`–`364`):

```
{"thought": "the cache TTL change in the last deploy fits the
    symptom and the timing", "conclude": {
   "diagnosis": "one sentence naming the cause",
   "claims": [{"text": "one assertion", "cites": ["ev-0001"]}],
   "action": {"name": "revert_deploy", "target": "a real id from
              the evidence above", "params": {}}}}
```

Every field in it is a placeholder — `"one sentence naming the cause"`, `"one assertion"`,
`"a real id"` — except two, which are concrete: the **thought**, which tells a specific causal
story, and the **action name**, which is `revert_deploy`.

Is the agent diagnosing, or completing the example?

---

## 2. The selected set, counted

```
11 runs
   10  concluded
        9  with an action — all 9 `revert_deploy`
        1  with a NULL action (exhausted-connection-pool-01; the gate refuses
           such a draft, which is why that run has no proposal.json)
    1  abstained (slow-query-01)
    0  stopped without concluding
```

`restart_worker`, the only other action the gate accepts, was proposed **zero** times.

---

## 3. The action-level claim, withdrawn and then established

**This section was wrong and is kept with its reasoning visible.** What it
argued is set out first, then what overturned it.

### 3a. What this section argued until 2026-12-18 (withdrawn)

> The action vocabulary is not hidden. The prompt lists every action the gate accepts, read at
> build time from `gate.ACTION_TARGET_KIND` rather than restated, so the agent is told in the same
> breath that `restart_worker` exists and is permitted.
>
> 9 of 9 `revert_deploy` is weaker evidence than it looks. Checking each selected scenario's
> recorded `true_cause` against the action proposed: `bad-config-deploy-01`, `bad-config-deploy-02`,
> `dependency-timeout-01`, `gc-pause-01`, `queue-backlog-03`, `stale-cache-02` and
> `exhausted-connection-pool-02` all have a deploy or rollout in the causal chain, and reverting it
> is a defensible mitigation even where it is not the full fix. No scenario in this catalogue has
> `restart_worker` as its right answer. A rate of 0 for an action that is never correct is not
> anchoring; it is the agent declining to propose a wrong thing.
>
> So the action-level claim is withdrawn. "The agent always says `revert_deploy` because the
> example says `revert_deploy`" cannot be distinguished, on this catalogue, from "the agent says
> `revert_deploy` because that is usually right". Separating them would need scenarios whose correct
> action is not a revert, and this catalogue has none.

The first two paragraphs are still true. The third does not follow from them.

### 3b. What overturned it

The withdrawal rested on one move being unavailable: that separating the two
explanations needs scenarios whose correct action is not a revert. That is
true of interventions on the **fault catalogue**. It is false of interventions
on the **prompt**, and the prompt is the thing under suspicion.

Holding the 11 selected development scenarios, the model, `temperature=0.0`,
`seed=0`, `num_ctx`, both budgets and the per-call deadline fixed, and
changing only the worked example (`P-1` → `P-2`, `docs/PROMPT-VERSIONS.md`):

| | P-1 | P-2 |
|---|---|---|
| proposed an action | 9 | 6 |
| `revert_deploy` | **9** | **2** |
| `restart_worker` | **0** | **4** |

The action distribution is sensitive to the worked example. **The
action-level anchoring claim is no longer withdrawn: the example was
influencing which action the agent proposed.**

### 3c. What is still not established, and must not be read into 3b

**Which part of the example.** `P-2` altered the demonstrated action, the two
thoughts and the ordering of the conclude examples in one step. The four
`restart_worker` proposals are consistent with the revert anchor being
removed and equally consistent with a primacy effect, because
`restart_worker` is emitted first by `gate.ACTION_TARGET_KIND`'s ordering.
Separating them needs a `P-3` differing only in that order. It has not been run.

**That the new actions are better.** All four `restart_worker` proposals are
on scenarios whose recorded `true_cause` is not a worker restart -- as 3a
says, no scenario in this catalogue has one -- and two `P-2` runs proposed `revert_deploy` with the ungrounded
target `2`, which the gate refused. Moving a distribution is not improving
it. Whether either version's **diagnoses** are right is scored by a person
against ground truth and the frozen rubric; it is not computed anywhere in
this repository, and nothing in 3b is a claim about accuracy.

**That the catalogue gap is closed.** It is not. No scenario here has
`restart_worker` as its recorded right answer, so this catalogue still cannot
measure whether the agent proposes the correct action — only whether the
prompt changes which one it picks. Adding such a scenario now would mean
designing a test case around a hypothesis about the agent, after seeing how
the agent behaves. Recorded, not closed.

### 3d. Measurement provenance

The `P-1` figures are the 11 `dev-<scenario>-a1` runs selected for experiment
A. The `P-2` figures are the 11 `dev-<scenario>-p2` runs, declared in
`eval/RUN-MANIFEST.json` under experiment `P2`. `P2` is declared but **not
scored**: no harness report is produced from it and its numbers are never
combined with experiment A or experiment B. Per-scenario detail and the
settings table are in `docs/PROMPT-VERSIONS.md`.

---

## 4. What does support it — the diagnosis, not the action

The example's *thought* is not a placeholder. It is a causal story:
**"the cache TTL change in the last deploy fits the symptom and the timing."**

### 4.1 That story is scenario `stale-cache-01`

`stale-cache-01`'s recorded `true_cause`:

> The worker updates the price of SKU-4821 in Postgres but the write path never evicts the
> `price:SKU-4821` Redis key, so reads keep serving the pre-update 19.99 value until the 3600s TTL
> set in deploy 1.4.2 expires.

The example narrates the TTL half of that sentence. The selected run's diagnosis,
`dev-stale-cache-01-a1`:

> price cache TTL increased to 3600s in the last deploy

— the example's thought with the placeholder filled in, omitting the missed eviction, which is the
half of the true cause that makes it a fault rather than a configuration choice.

**This is leakage, not only anchoring.** The one worked example in the frozen prompt paraphrases
the causal story of a scenario in the evaluation catalogue. It is in `dev`, which is what `dev` is
for, so no result is spoiled — but the same example ships to the held-out split, and §5 is about
that.

### 4.2 The story's shape recurs where the evidence does not fit it

**5 of the 10 selected conclusions** are framed as "a deploy introduced the change", including two
where the recorded cause is something else:

| run | diagnosis | recorded cause |
|---|---|---|
| `dev-queue-backlog-01-a1` | "a deploy introduced a change that affects connection handling" | a poison record at `orders.events` partition 2 offset 918442 the consumer cannot deserialize — **no deploy in the causal chain at all** |
| `dev-queue-backlog-03-a1` | "auth issue introduced in the last deploy" | deploy 2.3.0 cut worker replicas 4 → 1 — a deploy, but not an auth issue |
| `dev-gc-pause-01-a1` | "The recent deploy to the API service **might have introduced** a memory issue" | deploy 2.13.0 removed the `maximumSize` bound from `sessionCache` — a defensible action reached through a hedge that names no mechanism |

---

## 5. A second defect, found while counting

Ashwin's gate review observed that on the demonstration run the diagnosis says "the last deploy"
while a later deploy exists. Scoped to the selected set, that is not a one-off:

| | count |
|---|---|
| conclusions targeting a deploy | 9 |
| …in scenarios holding more than one deploy | 7 |
| …naming a deploy that is **not** the latest in the folder | **5** |
| …where the diagnosis **also** says "the last / recent deploy" | **3** |

Those three: `dev-bad-config-deploy-02-a1`, `dev-queue-backlog-01-a1`, `dev-stale-cache-01-a1`.

Naming a deploy that is not the latest is not wrong by itself — the latest deploy is often
irrelevant. **Saying "the last deploy" while naming one that is not the last is wrong**, and
nothing catches it: the gate checks that the action's target exists and is of the right kind
(`agent/gate.py:312`), the checker verifies that citations resolve, and no component compares the
diagnosis *sentence* to the action it carries.

---

## 6. HISTORY — observation only, not a measurement

The seven excluded run folders, listed because the demonstration run is where Ashwin first saw
this and leaving it out would hide the provenance of the finding. **None of these counts toward
any result, and none of them appears in §2–§5.**

| run | outcome | note |
|---|---|---|
| `demo-integration` | `revert_deploy dp-0007` | preserved negative example: targets a deploy that does not exist |
| `dev-stale-cache-01-live` | stopped, tool error | |
| `dev-stale-cache-01-live-02/03/04` | stopped, step budget | |
| `dev-stale-cache-01-live-05` | concluded, **null action** | gate refused |
| `dev-stale-cache-01-live-06` | `revert_deploy dp-0002` | the gate demonstration artifact |

`live-06`'s diagnosis is the same sentence as `dev-stale-cache-01-a1`'s — *"price cache TTL
increased to 3600s in the last deploy"* — produced by a separate run of the same scenario. That
the two agree is the observation that prompted §4.1. It is **not** independent evidence for it:
same scenario, same prompt, same model, same seed.

---

## 7. What this changes before the freeze, and what it must not

**The prompt has been changed, and the change is versioned.** See
`docs/PROMPT-VERSIONS.md`. Ashwin's instruction, 2026-12-17: *"Address the worked-example
anchoring concern before freezing. If any prompt changes are made, version them and rerun the
affected development comparisons consistently."*

Both versions are in `agent/loop.py` and either can be built on demand
(`--prompt-version P-1|P-2`). `P-1` is reproduced character for character and
`tests/test_prompt_versions.py` fails if it drifts, because nine of the eleven selected runs were
produced under it and a baseline you cannot rebuild is not a baseline.

An earlier draft of this section said `P-2` would replace the leaked thought *"with a story drawn
from no scenario in the catalogue"*. That was the wrong fix and was not built: a different story
is a different anchor. **`P-2` removes the story.** Both thoughts in the worked example are
placeholders, as every other field in that example already was, and one conclude example is shown
per declared action so that no single action is the one the prompt demonstrates.

**Status: the comparison has not been run.** The default is still `P-1`, deliberately — moving the
default before measuring would mean every arm already on disk was measured against a prompt no
longer in the file. The 11 selected development scenarios re-run under `P-2` at `P-1`'s settings
once the development arms finish; two runs sharing one 7B model on one laptop measure contention,
not prompts. Until those runs exist, nothing here claims `P-2` changes any answer — only that the
prompt contained a leak and no longer does.

**The catalogue is not changed.** §3's gap stands as future work.

**Pre-registered prediction for the held-out split**, written before it runs: the sharpest test is
the three unanswerable held-out scenarios — `exhausted-connection-pool-03`, `gc-pause-02`,
`stale-cache-03` — where the correct output is an abstention and a deploy-shaped story would have
to be invented to produce anything else. `exhausted-connection-pool-03`'s recorded cause states
that no deploy lands in the window at all. **If anchoring is operating under `P-1`, at least one
of those three draws a confident deploy-framed conclusion instead of abstaining.** If all three
abstain, §4 is weakened and this file should say so.

---

## 8. How to reproduce the counts

```bash
python3 scripts/anchoring_counts.py
```

Reads `eval/RUN-MANIFEST.json`, `evidence/runs/*/draft.json`, `evidence/runs/*/manifest.json`,
`faults/catalogue.json` and `faults/scenarios/*/deploys/deploys.json`. Writes nothing unless given
`--json`; the stored copy is `evidence/context/anchoring-counts.json`. No run was re-executed to
produce this file.
