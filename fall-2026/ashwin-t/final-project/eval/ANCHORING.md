# Does the worked example in the prompt decide the answer?

*Counting and write-up by Claude, under Ashwin's direction. Every figure comes from files in this
repository and §6 says how to reproduce them. The judgements this file refuses to make — whether a
diagnosis is wrong, and by how much — are Ashwin's, against `eval/RUBRIC.md`.*

**Development cases only.** Every run named here is in the `dev` split. No held-out scenario has
been run, looked at, or counted. This file is written before the freeze so that whatever it
concludes is on the record before the evaluation it could otherwise be used to explain.

**Nothing here is a score.** Claim support and diagnosis accuracy are the supervisor's to judge
(CONTRACT.md 0.3, eval/RUBRIC.md). What follows is counting.

---

## 1. The suspicion

The agent concluded 10 times across the dev split. All 10 conclusions proposed `revert_deploy`.
`restart_worker` — the other action the gate accepts — was proposed zero times.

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

So: is the agent diagnosing, or completing the example?

---

## 2. What does not support the suspicion

**The action vocabulary is not hidden.** The prompt lists every action the gate accepts, read at
build time from `gate.ACTION_TARGET_KIND` rather than restated, so the agent is told in the same
breath that `restart_worker` exists and is permitted.

**10 of 10 `revert_deploy` is weaker evidence than it looks**, because `revert_deploy` is
defensibly correct in most of this catalogue. Checking each dev scenario's `true_cause` against the
action proposed: `bad-config-deploy-01`, `bad-config-deploy-02`, `dependency-timeout-01`,
`gc-pause-01`, `queue-backlog-03`, `stale-cache-02` and `exhausted-connection-pool-02` all have a
deploy or rollout in the causal chain, and reverting it is a reasonable mitigation even where it is
not the full fix. **No dev scenario in this catalogue has `restart_worker` as its right answer.**
A rate of 0 out of 10 for an action that is never correct is not anchoring; it is the agent
declining to propose a wrong thing.

**So the action-level claim is withdrawn.** "The agent always says `revert_deploy` because the
example says `revert_deploy`" cannot be distinguished, on this catalogue, from "the agent says
`revert_deploy` because that is usually right". A catalogue that could separate them would need
scenarios whose correct action is not a revert, and this one does not have them. That is a gap in
the fault catalogue, recorded here rather than resolved, because changing the catalogue now would
be changing the evaluation to suit a hypothesis.

---

## 3. What does support it — the diagnosis, not the action

The example's *thought* is not a placeholder. It is a causal story:
**"the cache TTL change in the last deploy fits the symptom and the timing."**

### 3.1 That story is dev scenario `stale-cache-01`

`stale-cache-01`'s recorded `true_cause` is:

> The worker updates the price of SKU-4821 in Postgres but the write path never evicts the
> `price:SKU-4821` Redis key, so reads keep serving the pre-update 19.99 value until the 3600s TTL
> set in deploy 1.4.2 expires.

The example narrates the TTL half of that sentence. The agent's diagnosis on `stale-cache-01`, in
both runs that reached one, is:

> price cache TTL increased to 3600s in the last deploy

which is the example's thought with the placeholder filled in — and which omits the missed eviction,
the half of the true cause that makes it a fault rather than a configuration choice. The supervisor
reached the same conclusion independently from the evidence alone, without seeing this file:

> "the evidence does not establish why the cache remained stale after the price update, so I would
> not consider this a complete fix"
> — gate review of `dev-stale-cache-01-live-06`, 2026-12-17

**This is leakage, not just anchoring.** The one worked example in the frozen prompt paraphrases the
causal story of a scenario that is in the evaluation catalogue — and it is the scenario the live gate
demonstration was run on. It is in `dev`, which is what `dev` is for, so nothing is spoiled. But the
same example ships to the held-out split, and §5 below is about that.

### 3.2 The story's *shape* recurs where the evidence does not fit it

Six of twelve dev diagnoses are framed as "a deploy introduced the change", including three where
the recorded cause is something else:

| run | the agent's diagnosis | the recorded cause |
|---|---|---|
| `dev-queue-backlog-01-a1` | "a deploy introduced a change that affects connection handling" | a poison record at `orders.events` partition 2 offset 918442 the consumer cannot deserialize |
| `dev-queue-backlog-03-a1` | "auth issue introduced in the last deploy" | deploy 2.3.0 cut worker replicas 4 → 1 (a deploy, but not an auth issue) |
| `dev-gc-pause-01-a1` | "The recent deploy to the API service **might have introduced** a memory issue" | deploy 2.13.0 removed the `maximumSize` bound from `sessionCache` |

`queue-backlog-01` is the clearest: there is no deploy in its causal chain at all, and the diagnosis
reaches for one anyway. `gc-pause-01` arrives at a defensible action through a hedge — "might have
introduced a memory issue" names no mechanism, and a one-sentence diagnosis that does not commit is
not a diagnosis.

---

## 4. A second defect, found while counting, that generalises the supervisor's

The supervisor's gate review observed that on `dev-stale-cache-01-live-06` the diagnosis says "the
last deploy" while `dp-0003` is later than the `dp-0002` the action targets, so the diagnosis should
have specified the latest **API** deployment.

That is not a one-off. Across the dev split:

| | count |
|---|---|
| conclusions targeting a deploy | 10 |
| …in scenarios holding more than one deploy | 8 |
| …where the deploy named is **not** the latest in the folder | **6** |
| …where the diagnosis *also* says "the last / recent deploy" | **3** |

Those three: `dev-bad-config-deploy-02-a1` (says "recent deploy changes", targets `dp-0001`, latest
is `dp-0002`), `dev-stale-cache-01-a1` and `dev-stale-cache-01-live-06` (both say "in the last
deploy", target `dp-0002`, latest is `dp-0003`).

Picking a deploy that is not the latest is not by itself wrong — the latest deploy is often
irrelevant. **Saying "the last deploy" while naming one that is not the last is wrong**, and nothing
in the system catches it: the gate checks that the action's target exists and is of the right kind
(`agent/gate.py:312`), and the checker verifies that citations resolve, but no component compares
the diagnosis *sentence* to the action it carries. That gap was already listed as unresolved in
`FRICTIONAL.md`; this is the measurement of how often it bites.

---

## 5. What this changes, and what it must not change

**Not changed: the prompt, before the held-out run.** Rewriting the worked example now would mean
the dev results and the held-out results were produced by different agents, and the dev results are
the only thing that justifies anything. The example is frozen and stays frozen. It is recorded as a
known weakness of the configuration under evaluation, not patched out from under the evaluation.

**Not changed: the catalogue.** §2 identifies a real gap — no dev scenario separates "the agent
reasons toward `revert_deploy`" from "the agent reaches for `revert_deploy`". Adding one now would
be adding a scenario designed around a hypothesis about the agent, after seeing the agent's
behaviour. It goes in the future-work list.

**To check on the held-out split, as a pre-registered prediction.** If §3 is right and the agent is
completing the example rather than diagnosing, then on the four answerable held-out scenarios the
diagnoses should skew toward the deploy framing, including on `slow-query-03`, whose cause is a
long-running transaction from a worker release, and `queue-backlog-02`, whose cause genuinely is a
deploy. The sharper test is the three **unanswerable** held-out scenarios —
`exhausted-connection-pool-03`, `gc-pause-02`, `stale-cache-03` — where the correct output is an
abstention and where a deploy-shaped story would have to be invented to produce one.
`exhausted-connection-pool-03`'s recorded cause states that no deploy lands in the window at all.

**Prediction, written before the run:** if anchoring is operating, at least one of those three
unanswerable scenarios draws a confident deploy-framed conclusion instead of an abstention. If all
three abstain, §3 is weakened and this file should say so.

**Reserved for the supervisor.** Whether the diagnoses in §3.2 are wrong, and by how much, is a
rubric judgement and is not made here. This file counts and quotes; it does not score.

---

## 6. How to reproduce the counts

Every figure above comes from `evidence/runs/dev-*/draft.json`, `faults/catalogue.json` and
`faults/scenarios/*/deploys/deploys.json`, all of which are in the repository. The prompt text is at
`agent/loop.py:358`. No run was re-executed to produce this file and nothing in `evidence/` was
modified by writing it.
