# Contract changes

Every change to `contracts/CONTRACT.md` after v1, with the reason. The contract was written before
implementation on 2026-12-14; these are the places implementation found it wrong or under-specified.

---

## C-001 — the fingerprint could not see a new deploy

**Raised by:** the gate/checker workstream, 2026-12-14, while implementing §2.3.
**Status:** accepted. Contract §2.3 and §2.4 amended.

**The problem.** §2.4 lists "a new deploy landed" among the changes that must invalidate an approval.
But §2.3 defines the fingerprint over *cited* evidence ids and their hashes only. A deploy that was
never cited has no evidence id, so it cannot move the fingerprint. An edit to a cited deploy entry was
caught; a brand-new deploy appended afterwards was not. The two paragraphs contradicted each other and
the implementation could only satisfy one.

**Why it matters.** This is the exact risk the gate exists to stop. A person approves "restart
worker-1" having seen the system as it stood at 18:31. A deploy lands at 18:34. The approval is now a
yes to a world that no longer exists, and nothing would have refused it.

**The rejected fix.** Fold a whole-file digest of every backing source into `evidence_version`. This
invalidates on *any* appended log line. A live service writes log lines continuously, so every
approval would expire the moment it was granted and the gate would be useless. A gate that always
refuses teaches a person to bypass it.

**The accepted fix.** Deploys are rare, discrete and causally decisive in a way that log noise is not,
so they get their own version, separate from cited evidence:

```
world_version = sha256 over the ordered list of every deploy_id in deploys/deploys.json
fingerprint   = sha256 over diagnosis + action + evidence_version + world_version
```

New deploy → `world_version` changes → fingerprint changes → release refused. New log lines that
nothing cites → nothing changes → the approval stands. A cited line changing is still caught by
`evidence_version`, as before.

**Cost, stated plainly.** This still does not catch every change in the world — only cited evidence and
the deploy list. A configuration change made outside the deploy log would pass unnoticed. That
limitation belongs in the Gap Account in `packet/audit-note.md`, not papered over here.

**Tests required:** a new deploy appended after approval refuses release; an unrelated log line
appended after approval does *not* refuse. Both must pass.

---

## C-002 — run-folder file names the gate reads

**Raised by:** the gate/checker workstream, 2026-12-14.
**Status:** accepted, documented. No behaviour change.

§2.5 and §2.6 fixed what the agent *reads* from the service but never named the files the agent
*writes* for the gate. Pinned now, so the loop and the gate agree:

| File | Written by | Read by | Contents |
|---|---|---|---|
| `draft.json` | the loop | the gate | `proposal_id`, `diagnosis`, `action`, `claims` |
| `claims.json` | the loop | gate, checker | the Claim records, §2.2 |
| `evidence.json` | the loop | gate, checker | the EvidenceRecord list, §2.1 |
| `proposal.json` | `gate show` | `gate approve` | the fingerprinted Proposal, §2.3 |
| `release.json` | `gate release` | — | the release record |

All live in `evidence/runs/<run_id>/`. All overridable via `root=` for tests.

---

## C-003 — four smaller readings, accepted as implemented

Recorded so the reasoning is not lost; no contract text changed.

1. **Two windows, not one.** `approve` refuses more than 30 minutes after the proposal was built; the
   approval itself is then good for 30 minutes from when it was granted. Both boundaries tested.
2. **`evidence_version` hashes live bytes, not stored ones.** Hashing the frozen values in
   `evidence.json` would make "a cited line changed" undetectable — the one thing it exists to detect.
   A locator that no longer resolves contributes a `MISSING` sentinel.
3. **Hash encoding is domain-labelled and length-framed.** Plain concatenation would let a crafted
   diagnosis impersonate another proposal's action. Pinned by an independent re-implementation in the
   tests.
4. **`gate show` refuses (exit 4) when citations already fail.** Not in the contract. Asking a person
   to approve a proposal whose citations are already broken defeats the gate.
5. **Release authorises; it does not act.** v1 is read-only, so the release record carries
   `"applied": false`. Executing the fix would make the gate the one component able to write to the
   service, which §0.4 forbids.

---

## C-004 — a proposal could name an action target that does not exist

**Raised by:** Ashwin's independent reviewer, 2026-12-16, pointing at `evidence/runs/demo-integration`.
**Status:** accepted. Contract §2.3 and §3.4 amended. The failed run is preserved, not deleted.

**The problem.** The run at `evidence/runs/demo-integration/` produced this, and the gate accepted it:

```
diagnosis: Deploy dp-0007 removed invalidate-on-write and raised the price cache TTL to 3600s ...
action:    {"name": "revert_deploy", "target": "dp-0007", "params": {"service": "api"}}
```

`faults/scenarios/stale-cache-01/deploys/deploys.json` contains exactly three deploys: `dp-0001`,
`dp-0002`, `dp-0003`. **There is no `dp-0007`.** The deploy the evidence does name is `dp-0002`,
"price cache ttl 60s -> 3600s".

> **Correction, 2026-12-19 (Ashwin).** This paragraph originally read *"The real cause is `dp-0002`,
> \"price cache ttl 60s -> 3600s\"."* That is wrong and is corrected above. The underlying cause is the
> missing Redis cache eviction after the database write; the TTL increase in `dp-0002` prolonged the
> stale data rather than causing it, and reverting `dp-0002` is a temporary mitigation — consistent
> with the approval statement in
> [evidence/approvals/ap-0001.json](../evidence/approvals/ap-0001.json). Nothing about C-004 itself
> changes: the existence check is about whether the action's target exists, not about which deploy is
> to blame.

The gate built a complete, fingerprinted proposal for it and the checker marked all four citations
`verified`. Both were correct within their own terms: every *cited* locator did resolve to the bytes it
claimed. Nothing in the system ever asked whether the thing the action proposes to act on exists.

**Why it matters.** Citation validity was carrying more weight than it can bear. A proposal can cite
real evidence, pass every check, and still ask a person to revert a deploy that is not there. The gate's
whole purpose is to bind a human's yes to something real; "something real" has to include the target of
the action, not only the evidence behind the reasoning.

**Two causes, recorded separately.**

1. *Immediate.* The run replayed `evidence/transcripts/stale-cache-01.json`, which is hand-written and
   was not written against this scenario's deploy list. It invented a plausible-looking deploy id. This
   is direct evidence for something already stated in `packet/audit-note.md` §3: a replay-driven run is
   not an investigation, and no number may be computed from one.
2. *Systemic.* Nothing validated the action target against the world. This would have been reachable by
   a live model too — inventing a plausible identifier is exactly what a language model does under
   uncertainty.

**The accepted fix — an action-groundedness check, enforced in the gate.**

`gate.show` refuses with exit 4 (check failed) unless the action's `target` is present in the evidence
the run collected or in the world the run observed:

- a `deploy_id` must appear in `deploys/deploys.json`
- a service or component name must appear as a `service` in the logs or as an `attrs.service` in a span
- a target that resolves to nothing is refused, naming what was looked for and where

The gate is the enforcement point because it is the last thing between a proposal and a person, and
because refusing there means no human is ever shown an ungrounded action. The loop should also avoid
producing one, but the loop is the component we are checking, so it cannot be the component that checks.

**What this does NOT do.** It verifies that the target *exists*, not that acting on it is *correct* —
reverting `dp-0001` would pass this check and still be the wrong fix. Whether an action is the right
response to a diagnosis stays a human judgement at the gate, as it was before. This narrows the gap;
it does not close it, and the Gap Account says so.

**Tests required:** a proposal naming a deploy id absent from `deploys.json` is refused with exit 4; a
proposal naming a present deploy id is allowed; the refusal names the missing target and the source it
was looked for in; and the preserved `demo-integration` run is refused by the new check.

---

## C-005 — the loop wrote a verdict it is not entitled to write

**Raised by:** the packet-evidence workstream, 2026-12-16, after the harness and the checker disagreed
about the same run.
**Status:** accepted. Contract §2.2 clarified. Affects `agent/loop.py` and `eval/harness.py`.

**The problem.** `agent/loop.py` initialised every Claim with `citation_status: "missing"` as a
placeholder. `evidence/runs/demo-integration/claims.json` therefore reads:

```
cl-001 citation_status='missing'   cl-002 citation_status='missing'
cl-003 citation_status='missing'   cl-004 citation_status='missing'
```

while `checker.verify()` on that same folder returns **all four `verified`**.

`"missing"` is not a neutral default. It is one of the three verdicts §2.2 defines, and §2.2 says
plainly that `citation_status` is set **by the checker, in code**. The loop was writing a conclusion
about evidence it had not checked and is not permitted to reach.

**What it cost.** `eval/harness.py` reads statuses from disk and only falls back to running the checker
when it finds them *empty* — not when it finds them wrong. So the harness reported **0 of 4 verified**
for a run whose citations all resolve. Had the evaluation been run and quoted, the packet would have
carried a citation-validity figure that was false, produced by a placeholder rather than by any check.

This is the same failure the project exists to detect, for the third time: a value that looks like a
verdict and was never earned. The first was a suite printing `OK` having run nothing; the second was a
predictions table composed after the fact.

**The accepted fix.**

1. **The loop writes `null`.** An unchecked claim has no verdict. `null` means "not yet checked" and is
   distinguishable from all three verdicts. The loop may never write `verified`, `missing` or
   `mismatched` — only the checker may, per §2.2.
2. **The harness treats `null` as unchecked** and runs `checker.verify()` itself, recording provenance
   as it already does. A status that is present but came from something other than the checker is a
   bug, not an input.
3. **Neither may treat absence as pass.** A claim with no verdict and no checker available is reported
   `unchecked`, never counted as verified. The harness already does this; it must stay true.

**Why not simply make the harness distrust on-disk statuses always.** Because the on-disk status is
worth having — it records what the checker concluded at the time the gate ran, which is the moment that
matters for an approval. The defect was the loop forging it, not the harness reading it.

**Tests required:** the loop writes `null` and never a verdict string; a round-trip loop → checker →
harness agrees on the same run; the harness reports `unchecked` rather than `verified` when no verdict
and no checker exist; and `evidence/runs/demo-integration` is re-run so the committed artifact stops
carrying four false verdicts.

---

## C-006 — a third model adapter: `ollama`

**Raised by:** the loop/model workstream, 2026-12-16, which implemented the adapter and then flagged
that doing so required this entry.
**Status:** accepted. Contract §3.1 amended.

§3.1 named two adapters and said plainly: *"Adding a third is a contract change."* It is now three.

**What was added.** An `ollama` adapter speaking to a local Ollama daemon over loopback. Installed and
verified on this machine on 2026-12-16: `qwen2.5:7b`, 4.7 GB, responding.

**Why a local model rather than the `anthropic` adapter we already had.** Model access had been the
project's open question since the November film, where B18 said on screen that a university seat covers
the assistant and not API calls from code. It was still open a month later. A local model closes it
without credits, and three consequences follow that are worth more than the convenience:

1. **The evaluation leaves no data on the network.** Prompts carry evidence content — up to 200,000
   characters of it in the baseline arm. With `ollama` the destination is `localhost:11434`. See
   [DATA-POLICY.md](DATA-POLICY.md) §1.
2. **Anyone can reproduce it** without an account, a key or a budget.
3. **The claim "targets a model interface, not a vendor" is now demonstrated rather than asserted** —
   there are two live adapters behind one interface, not one adapter and an intention.

**Determinism.** `temperature` 0.0 and `seed` 0 by default, with every parameter recorded per call
alongside the model version the provider reports. An evaluation whose generation settings are not
recorded cannot be rerun, and a result that cannot be rerun is not evidence.

`num_ctx` is 8192 rather than Ollama's default 2048. At 2048 a prompt carrying a dozen evidence records
is silently truncated, and the agent would look incompetent for a reason nothing in the transcript
would reveal — a quiet failure wearing the shape of a real result, which is the pattern this project
keeps catching in itself.

**Strict mode.** `complete(..., strict=True)` raises rather than degrading. A live evaluation that
quietly falls back to replaying a hand-written transcript would be fabricated data. Every record states
the adapter that *actually* served the call, never the one requested.

**What this does not change.** `replay` stays the default, `urllib` is still imported lazily, and the
whole suite still runs offline with no daemon and no key. The `anthropic` adapter stays in the code and
is **not used for this project's evaluation**; DATA-POLICY §1 says why.

**Operational note, not a contract term.** A cold first call on this machine took **55.1 s wall** for a
45 ms generation — almost entirely model load; the next call took 3.9 s. `loop.DEFAULT_TIME_BUDGET_S`
is 60 s, which is correct for `replay` and would let one cold step consume an entire run. Live
evaluations must pass an explicit `--time-budget` (≥600 s for a 12-step run here) or warm the model
before the clock starts. Recorded here because the first live run would otherwise fail for a reason
that has nothing to do with the agent.

**Tests required and present:** happy path, config precedence, and six failure kinds
(`connection_refused`, `timeout`, `http_error`, `bad_json`, `empty_response`, `not_configured`), all
stubbed so the suite never opens a socket. An empty generation counts as a failure, not an answer.

---

## C-007 — the single-prompt baseline cannot read the evidence

**Raised by:** the evaluation workstream, 2026-12-16, whose context check fired on real data.
Measured and confirmed by the supervisor before any change was made.
**Status:** accepted. Contract §5's baseline definition amended. **This is a limitation, not a fix.**

**The problem.** §5 defines the baseline as *"the same model, given the same logs, traces and deploy
history in one prompt, with no loop, no tools and no checker."* On a real bundle it read about a tenth
of it:

```
prompt_chars 154913   estimated_prompt_tokens ~38728
input_tokens_reported 4098   context_window 8192   fraction read ~0.106
```

**What I measured — corrected 2026-12-16 after Ashwin challenged the first version.**

My first measurement was three points at a single prompt size, and I drew a claim from it that the
data did not support: that Ollama "truncates at half the configured window." Ashwin told me to verify
that before concluding it. He was right, and the corrected finding is different.

*Varying prompt size at a fixed `num_ctx` of 8192:*

| prompt | MEASURED tokens read | fraction of window |
|---|---|---|
| 2,006 chars | 885 | 0.11 — **read whole** |
| 8,113 chars | 3,490 | 0.43 — **read whole** |
| 20,400 chars | 4,098 | 0.50 — **capped** |
| 65,437 chars | 4,098 | 0.50 — **capped** |

So a prompt is read **in full until it reaches a ceiling at `num_ctx / 2`**, and only then truncated.
It is not halved unconditionally. My original three points all sat above the ceiling, which is why
they all read exactly half and looked like a rule.

*Token density, measured on three slices of real scenario evidence small enough to be read whole at
`num_ctx` 32768:*

| slice | MEASURED tokens | density |
|---|---|---|
| 4,000 chars | 1,800 | 2.22 chars/token |
| 12,000 chars | 5,239 | 2.29 chars/token |
| 30,000 chars | 13,226 | 2.27 chars/token |

*The real bundle, `stale-cache-01`:*

| | |
|---|---|
| size | 150,578 chars (MEASURED) |
| token count | ~66,600 (DERIVED from the measured density above, not measured directly) |
| read at `num_ctx` 8192 | 4,098 MEASURED — about 6% |
| read at `num_ctx` 32768 | 16,386 MEASURED — about **25%** |
| wall time at 32768 | 99.7 s, completed reliably |
| needed to read it whole | `num_ctx` ~133,000 — four times qwen2.5:7b's native 32k |

**My earlier figure was wrong.** C-007 first reported ~38,728 tokens from a 4-chars-per-token
heuristic. Measured density is 2.26, so the bundle is ~66,600 tokens and the heuristic underestimated
by 42%. The limitation is worse than first reported, not better. Every figure above is labelled
MEASURED or DERIVED; none is an unlabelled estimate.

**Scope of this finding.** It is about **qwen2.5:7b under the Ollama build on this machine**, measured
on 2026-12-16. It is not a claim about Ollama in general, about other models, or about 7B models as a
class. Nothing in this project may generalise it.

**The amendment.** §5's baseline is redefined to what is actually true:

> The baseline is the same model, given as much of the same logs, traces and deploy history as fits in
> one prompt at a declared context size, with no loop, no tools and no checker. **Every baseline record
> states the context size, the prompt size, the tokens actually read, and the fraction of the bundle
> that reached the model.**

**What the comparison now measures, stated so no document can overclaim it.** Not "an agent versus a
model given the same evidence." It is **an agent that reads selectively through tools versus a single
prompt that cannot hold the evidence at all.** If the agent wins, a large part of the reason is that
it can reach line 1,800 of a log while the baseline's prompt was cut off at line 400. That is a real
difference between the two approaches and worth measuring — it is **not** evidence that the loop
reasons better.

No document may describe this as a like-for-like comparison, and the harness must print the fraction
read beside any baseline result.

**The honest reading.** This is a finding about single-prompt approaches at realistic evidence volumes,
which is more interesting than the comparison it spoils. A 7B model cannot be handed an incident's
evidence and asked what happened. Selective reading is not an optimisation here; it is what makes the
task possible at all.

**Rejected alternatives.** Shrinking the scenarios until a prompt fits — that would make the evidence
unrealistically small and quietly tune the benchmark to flatter the design. Dropping the baseline
entirely — a comparison that is hard to make fairly is not a reason to report nothing, provided the
limitation travels with the number.

**Decided by Ashwin, 2026-12-16: `num_ctx` 32768.** His reasoning, in his words: *"I would rather
spend additional evaluation time than unnecessarily disadvantage the baseline."* Verified reliable on
this machine — 99.7 s per call, completed cleanly. At that setting the baseline reads about 25% of a
real bundle, not the ~42% I guessed when I put the choice to him; the corrected measurement is above.

**Also decided: a second experiment.** Ashwin asked for a matched-evidence comparison alongside the
full-bundle one, where both arms receive the same evidence subset chosen to fit the window. The
selection rule must be written and committed before any evaluation run, must be deterministic, and
must not consult `true_cause`, the catalogue or the scenario id. The two experiments are reported
separately and never merged. That work is specified to the evaluation workstream and will carry its
own entry when the rule is written.

---

## C-008 — groundedness is re-checked at release, and targets are type-matched

**Raised by:** Ashwin, 2026-12-16, ruling on a gap reported by the gate/checker workstream.
**Status:** accepted. Two changes, both narrowing [C-004](#c-004--a-proposal-could-name-an-action-target-that-does-not-exist).
**Note:** change 2 **reverses** a decision C-004 made. That is deliberate and is set out below, so the two
entries do not silently disagree.

### Change 1 — the action target is re-validated at release

C-004 put the existence check in `gate.show` only. The gap: a **deploy** target is still covered at
release, because `world_version` (C-001) hashes the whole deploy list, so a deploy that disappears moves
the fingerprint. A **service** that disappears from the logs between approval and release moves nothing.
`evidence_version` covers only cited locators and a service name is not one; `world_version` covers only
deploys. The gate would have released an action aimed at something no longer there.

Ashwin's ruling: *"I want the target validated again at release. If it disappears or becomes invalid,
refuse release and require fresh approval."*

`gate.release` now re-runs the groundedness check against live state, **after** the fingerprint
comparison. The ordering is deliberate: the fingerprint is the broader invariant and already catches
every deploy case, so a vanished deploy is reported as fingerprint drift and the re-grounding is its
backstop, not its primary detector. What the re-grounding adds is the service case, which no version can
see.

The refusal exits **2** (refused), matching how fingerprint drift already refuses at release, and says a
**fresh approval is required** — not that the run can be retried. An approval is a person's yes to a
specific world; when that world changes, the yes is void, and only a person can issue a new one. At
`show` the same check still exits **4** (check failed): nothing has been approved yet, so there is no
approval to invalidate and the run is simply rebuilt.

### Change 2 — action-specific target validation (reverses part of C-004)

C-004 decided *not* to classify by action type, on the grounds that deciding whether an action fits its
target is reasoning about correctness, which belongs to the human. It therefore accepted a target found
in **any** inventory, and `revert_deploy api` passed.

Ashwin has drawn a narrower line: *"A rollback should reference an actual deployment ID. Whether rolling
back that deployment is the correct decision remains my responsibility."*

That is **type-matching, not correctness**, and the distinction is the whole of this change. "This string
exists somewhere in the world" is a weaker claim than "this is a deploy". Reverting a service is not a
wrong decision; it is not a thing that can happen. Deciding whether reverting `dp-0002` is the right call
is a judgement, and it stays with the person at the gate exactly as before.

The mapping is **data, not inference** — the same shape as `policy.ALLOW_LIST`:

| action | may target |
|---|---|
| `revert_deploy` | a `deploy_id`, from `deploys/deploys.json` |
| `restart_worker` | a `service`, from a log line's `service` or a span's `attrs.service` |

These are the only two action names the project produces. Speculative entries would be guessing at
actions nobody has specified, and an action nobody has specified is one nobody has decided the target
rules for.

**An action name absent from the mapping is refused.** Same fail-closed reasoning as C-004, and the same
convention as the tool allow-list: absent means denied. The mapping is the declaration of what the gate
knows how to validate; inferring rules for an undeclared action at runtime is precisely the inference the
table exists to avoid, and allowing it through would make the table advisory. Adding an action is the
deliberate act of deciding its target rules.

### What did not change

The preserved run at `evidence/runs/demo-integration` is still refused, still for `dp-0007`, and still
because no such deploy exists — C-008 must not change what that fixture means, and a test asserts it.

### Cost, stated plainly

Type-matching makes the gate refuse a class of proposal a human might have accepted after a moment's
thought, and every new action name now needs a line in the mapping before it can ever be approved. That
is the price of the table being a declaration rather than a guess. The check is still existence and kind
only: a well-typed, grounded, catastrophic action passes it, and the person at the gate is the control
for that. The Gap Account says so.

---

## C-009 — the agent's own prompt outgrows the context window

**Raised by:** the supervisor, 2026-12-17, from the second live run
(`evidence/runs/dev-stale-cache-01-live-02`, preserved).
**Status:** open. **This blocks the evaluation and must be settled before the freeze.**

**What happened.** The second live run collected 116 evidence records, hit the step budget, and
produced no proposal. Per-step wall times:

| step | gap | |
|---|---|---|
| 1–7 | 6–16 s each | normal |
| **8** | **2904 s** | **48 minutes for one step** |
| 9 | 884 s | 15 minutes |
| 10–12 | ~65 s each | |

**Total 4,100 s — 68.3 minutes for one scenario.**

**The cause.** `build_prompt` embeds every collected EvidenceRecord, truncated to 400 characters each.
At 116 records that is ~46,000 characters of evidence alone. Measured density on this evidence is 2.26
chars/token (C-007), so the prompt is ~20,000 tokens against a **4,096-token ceiling** at the agent
arm's `num_ctx` of 8192 — about five times over.

**CORRECTION, added 2026-12-17 before any result was reported.** What follows was written as a
finding and it was not one. The arithmetic above is measured; the attribution below it is a
*hypothesis*, and I asserted it as a cause on the strength of a plausible mechanism and no experiment.
The supervisor stopped it: *"Don't attribute every repeated call or noop to truncation without
experimental evidence. Verify what actually happened, including the early repeated deployment
queries."* He was right, and the early repeats are the clearest reason why — at steps 2, 3 and 4 the
prompt held a handful of records and was nowhere near the ceiling, so truncation cannot explain those
and I had folded them into one story anyway. The experiment is recorded in
`evidence/context/truncation-experiment.md`; read it before believing the two paragraphs below, which
are kept unedited because a hypothesis I was confident about and did not test is exactly the kind of
thing this file exists to keep.

**The hypothesis, as originally written:**

1. **Five `noop` steps** — "no action in model reply". The instruction block telling the model to emit
   an action was being truncated away. The model was not refusing to act; it never saw the request.
2. **`read_deploys` four times, each thinking "To start the investigation…"** — the journal of what had
   already been done was truncated away too. The model was not looping; at step 4 it genuinely was
   starting, as far as it could see.

Both looked like reasoning failures and were a context failure. That is the same mistake C-007
describes on the baseline side, and I did not think to check whether the agent arm had it too.

**Consequences for the evaluation, stated plainly.** At 68 minutes per scenario, 11 development
scenarios is 12.5 hours and 18 scenarios across two arms is not achievable in the time remaining. Any
plan that assumes otherwise is wishful.

**Options, none yet chosen.**

1. **Budget the agent's prompt.** Give `build_prompt` a character budget derived from the measured
   ceiling, and decide what to drop when evidence exceeds it — oldest records, or a summary of them.
   Dropping evidence from the prompt changes what the agent can reason over and must be declared.
2. **Raise the agent arm's `num_ctx`.** 32768 buys a 16,384-token ceiling, but C-007 measured 99.7 s
   per call at that size, so a 12-step run costs ~20 minutes before any truncation.
3. **Reduce the step budget**, accepting shallower investigations.
4. **Fewer scenarios**, reported honestly as a smaller evaluation.

**What must not happen:** reporting results from runs whose prompts were silently truncated. Every
number from the second live run is a number about a truncated prompt, and nothing in the manifest said
so. Whatever option is taken, the prompt size and whether it fit must be recorded per step.

---

## C-010 — a deliberate context budget, repeat suppression, and a deadline on every call

**Decided by:** Ashwin, 2026-12-17, resolving C-009. **Options 1 and 3, together.** All 18 scenarios
retained; step budget 12 → 8. Options 2 and 4 rejected — see below.

His instruction, which is the specification for this entry:

> "I want the agent to manage its context deliberately. Preserve the instructions, available tools,
> investigation history and previously collected evidence references. Prioritize relevant evidence and
> remove duplicates before dropping anything. Keep the complete raw evidence on disk so anything
> omitted from the prompt remains retrievable."

### What changed

**A new module, `agent/context.py`.** The prompt gets a character budget derived from a measured
ceiling, and what is dropped is dropped by a rule fixed before any evaluation run. The order is the
policy:

1. **Never dropped:** the instructions, the tool list, the inventory, the journal. An agent that can
   still see a hundred log lines but no longer knows it may call a tool is worse off than one that
   sees ten and knows what to do with them. `tests/test_context.py` squeezes the budget to 500
   characters and asserts all four survive.
2. **Exact duplicates removed.** Free and lossless. On the preserved run it alone removes **59 of
   116** records.
3. **What survives is ranked** `4·severity + 2·kind_floor + recency`, then quoted top-down until the
   budget is spent.
4. **Below that line, a one-line reference** for as many more as fit — id, kind and locator, no
   content — so the model can tell "no such evidence" from "evidence I was not shown".
5. **Only then omitted**, with the prompt stating how many, which id range, and that the full text is
   on disk.

**Nothing is deleted.** `evidence.json` holds every record at full length. This module decides what is
*quoted*, not what is *kept*, and a test asserts that quoted + referenced + omitted + duplicates
equals exactly what came in, at five different budgets.

**Repeat suppression.** The test is *"would the answer be any different"*, not *"have you asked
before"* — the honest form of the question. The loop re-dispatches (local file reads, cheap), compares
a digest of kind and content, and suppresses only when the answer is genuinely unchanged; if the run
folder really did change, the new records are kept. A suppressed repeat is recorded, counted, and fed
back to the model as *"you already ran this at step N and the evidence has not changed… call another
tool, call this one with different arguments, conclude and cite what you have, or abstain."*

**A wall-clock deadline on every model call.** `urlopen(timeout=T)` bounds each blocking *socket
operation*, not the call. The loop's time budget is checked between steps and cannot interrupt a step
already running. Together those two facts let one call run **2904 seconds under a 300-second
setting**, with `runtime_model_calls: 12` for 12 steps proving no retry was involved. Every call now
runs under `min(per-call cap, time actually left in the run)`, enforced by the caller rather than by
the socket. That second term is what makes the 900-second budget true rather than aspirational.

**Telemetry, per step.** Prompt characters against the budget they had; the provider's own
`prompt_eval_count` and `eval_count`; `load_duration`, `prompt_eval_duration`, `eval_duration`,
`total_duration`; measured latency; the omitted evidence ids; and the adapter that **actually served
the call**, which is not always the one that was asked for. A new `run-config.json` records the
configuration the run really ran under. The earlier failure was invisible in its own evidence, and
that is the part that made it expensive.

### Truncation is three-valued, and that is the point

`truncated` is `True`, `False`, or **`None` meaning nobody counted**. A replayed run reports no token
count, so the honest answer for it is `None`. "We did not measure" and "we measured and it was fine"
are different facts, and only the second licenses reporting a run as a result. A boolean here would
have collapsed them into `False` and let an unmeasured run look clean — the same shape of error as the
`citation_status: "missing"` placeholder in C-005.

### The rejected alternatives

**Option 2, raise `num_ctx` to 32768.** Rejected. It buys a 16,384-token ceiling at ~100 s per call,
which trades a correctness problem for a time problem and does not fix the underlying defect: a prompt
that grows without bound overruns *any* ceiling, just later. It also breaks arm parity — the baseline
is constrained by the same ceiling (C-007), and two arms under different context limits are not a
comparison. Both arms now derive their limit from `model.input_token_ceiling`, and a test asserts that
moving the ceiling moves both.

**Option 4, fewer scenarios.** Rejected by Ashwin explicitly: *"Do not reduce the evaluation sample."*
All 18 are retained. The time is bought from the step budget and from not doing the same work four
times, not from the sample.

**Dropping the oldest records rather than ranking.** Rejected. Recency is in the ranking as a
tie-breaker, not as the rule: an error line from step 2 should outrank an info line from step 7, and
a first-in-first-out window would throw away the deploy events — the only grounded vocabulary an
action has (C-004, C-008) — because they happen to be collected first. A test asserts deploy events
are never entirely crowded out.

**Clamping an over-budget prompt instead of flagging it.** Rejected, and this one nearly slipped
through. The fixed sections are not droppable, so below about 2,300 characters there is no honest way
to build this prompt at all. The renderer builds it anyway **and flags `over_budget`**. Quietly cutting
it would have reproduced, in our own code, the exact failure we were fixing in the model's.

### What this costs, stated plainly

The agent now sees less evidence per prompt than it collected. On a scenario whose cause sits in a
record the ranking put below the line, the agent can fail for a reason that is our ranking's fault and
not the model's. That is a real limitation of the comparison and it is not engineered away; it is
recorded per step as `evidence_omitted_ids`, so for any failed run a reader can check whether the
answer was in the part we did not show it. The honest version of this result reports both.

**An open question, flagged rather than silently decided.** `supported()` accepts a claim citing any
evidence id the run collected, including one that was omitted from every prompt. The citation still
resolves to real content, so it is not fabrication — but the model would be citing something it never
read. The prompt now tells it not to. The checker does not stop it. Left as it is, and declared.

### Two bugs the new tests caught

The omission summary was appended *outside* the budget it reports on, overrunning by 48 characters at
`num_ctx` 4096. And a prompt whose fixed sections alone exceed the budget used to overrun in silence.
Both are now tested. A budget module that overruns its own budget would have been a poor joke.

---

## C-011 — the clock was stopped, the ceiling was in the wrong place, and the prompt's end is what the model reads

**Raised by:** the experiments Ashwin asked for rather than accepted on argument, 2026-12-17.
Measurements in `evidence/timing/call-timeout-experiment.md`,
`evidence/context/truncation-experiment.md`, `evidence/context/ceiling-measurement-realdensity.json`.

Three of my own claims were wrong. Each is corrected here against a measurement, and each had already
been written into the code before anyone checked it.

### 1. The 2904-second step was step 7, and step 7 succeeded

`steps.json` stamps `at` at a step's **start**, so the gap after step 7's timestamp is step 7's
duration, not step 8's. I read the table off by one and reported, twice, that a 48-minute step had
produced a `noop`. Step 7 called `read_logs` and returned 50 records. The first `noop`, step 8, took
884 s.

### 2. The timeout never failed. The clock was stopped.

`urlopen(timeout=T)` **does** abort a longer call — measured: a 30.683 s call aborted at 15.016 s
under `timeout=15`. And ollama with `stream:false` sends nothing until it is done, first byte at
30.828 s of a 30.828 s call, so there is no trickle of bytes resetting the deadline either. Both of
my proposed mechanisms were wrong.

What is true: **`time.monotonic()` does not advance while the machine is asleep.** Measured on this
machine: uptime by wall clock 4,836,754 s against `time.monotonic()` of 1,879,439 s — the monotonic
clock **821 hours behind**. On macOS it comes from `mach_absolute_time()`, and Python enforces socket
timeouts against exactly that clock. `pmset -g log` puts the Mac in Deep Idle on battery across the
run, waking at 19:42:19; step 7 completed at 19:42:32, thirteen seconds later. Re-sent, that prompt
takes 45.8 s. **About 46 seconds of compute and roughly 2,858 seconds of sleep.**

So no socket-timeout value would have helped, and the wall-clock deadline I had just added was
measured against the same stopped clock. Both the deadline and the loop's time budget now take the
larger of monotonic and wall-clock elapsed: wall catches sleep, monotonic keeps the protection against
an NTP step backwards, neither is trusted alone.

### 3. The ceiling was `num_ctx`, not `num_ctx/2` — and the obvious truncation check reads backwards

Measured at `num_ctx` 8192, on this project's own evidence text, with a nonce on the first line:

| prompt | `prompt_eval_count` | first line visible |
|---|---|---|
| 17,140 chars | 7,554 | yes |
| 18,640 chars | **8,188** | yes |
| 19,640 chars | **4,098** | **no** |
| 26,140 chars | 4,098 | no |

A prompt is read **in full** up to `num_ctx`. Past it there is no degradation — it **collapses to the
last `num_ctx/2` tokens and the head is discarded**. `num_ctx/2` is what a prompt collapses *to*, not
a limit to stay under. C-010 treated half the window as the ceiling: safe, and it threw away half a
window this project is short of (eval/SELECTION-RULE.md §4b). Corrected, the budget goes from 6,553 to
12,185 characters.

**It is a cliff, not a slope:** 8,188 tokens is fine, 8,189 loses the entire instruction block. That
is why the margin stays generous rather than creeping to the edge.

**And a collapsed prompt reports a LOW token count** — 4,098, comfortably under any ceiling. A check
asking "did the count reach the limit" calls the worst case clean. `was_truncated` is therefore
written against the collapse signature: a provider count at `num_ctx/2` **on a prompt whose own length
implies more than the whole window**. Both halves are needed; a short prompt that happens to tokenise
near `num_ctx/2` has not been cut, and the tests assert that it is not flagged.

### 4. The early repeated calls were NOT truncation, which is the part I asserted without testing

Steps 1–4 ran on prompts of 2,737–3,891 characters with the journal fully visible and nothing cut. Re-sent,
the model reproduced its replies verbatim. The cause is mundane: the prompt never forbade repeating a
tool, **its first worked example is literally `read_deploys{}`**, and temperature 0 with a fixed seed
makes a near-identical prompt a fixed point. Those repeats inflated the evidence list, which is what
later pushed the prompt over `num_ctx`. Truncation was a *consequence* of the repeats, not their cause.
C-009's correction note stands.

### 5. Position in the prompt decides whether the model acts on an instruction

The first clean run (`dev-stale-cache-01-live-03`) spent all eight steps gathering and never concluded.
Adding a step-pressure block in the **middle** of the prompt changed nothing (`-live-04`). Same state,
same model, temperature 0, differing only in where the block sits:

| | reply |
|---|---|
| pressure mid-prompt | `{"action": {"tool": "query_traces"}}` |
| pressure at the very end | `{"abstain": {...}}` |

Content identical. **Position, not content.** Consistent with §3: when a prompt overruns, the head is
what goes — the end of the prompt is where this model is looking. The block now goes last.

### 6. A conclusion must carry a grounded action, and the prompt has to say so

`-live-05` concluded with `"action": {}` and a thought reading `"why I am concluding"` — the literal
placeholder from the prompt's own example, the same defect as the `service_name` failure. The gate
refused it correctly (`action name None is not in ACTION_TARGET_KIND`, C-008). The prompt now states
that an action is mandatory, and names the permitted actions by **reading the gate's own
`ACTION_TARGET_KIND`** rather than restating them, so the two cannot drift.

### What this bought — corrected 2026-12-17 after Ashwin checked the arithmetic

**The first version of this table was wrong twice in one line**, and the error flattered the fix. It
read "68.3 min → 43.6 s". 43.6 s is `-live-05`; `-live-06`, the run the sentence beside it described,
took **123 s**. And comparing either against 68.3 minutes compares a wall clock containing an hour of
machine sleep against a wall clock containing none. Ashwin caught both:

> "The live-06 manifest shows 15:27:25 to 15:29:28 UTC, which is 123 seconds. The approximately
> 43-second run appears to be live-05. Verify the timings and correct any comparisons. Separate
> machine sleep from actual inference performance."

**Sleep separated from inference.** Every instrumented run now records per-call latency, so the two
can be told apart instead of guessed at:

| run | wall clock | model latency | unaccounted |
|---|---|---|---|
| `-live-02` (before) | 4,100 s | not recorded | — |
| `-live-03` | 142 s | 141.7 s | 0.3 s |
| `-live-04` | 152 s | 152.4 s | −0.4 s |
| `-live-05` | 43 s | 43.6 s | −0.6 s |
| `-live-06` | 123 s | 123.6 s | −0.6 s |

Unaccounted time is zero to within rounding in every instrumented run: **inference is all of it, and
no run since has slept.** (The small negatives are the clock being read either side of a call that is
then rounded to whole seconds in the manifest.)

For `-live-02`, which recorded no telemetry, the split is reconstructed from its timestamps and from
the re-sent step-7 prompt measured at 45.8 s. Ten of its twelve steps took 312 s between them; steps 7
and 8 took 3,788 s of wall clock across the Deep Idle window:

| | wall clock | inference | machine sleep |
|---|---|---|---|
| `-live-02` | 4,100 s (68.3 min) | **~420 s (~7 min)** | **~3,680 s (61 min)** |
| `-live-06` | 123 s | 123.6 s | 0 |

**So the honest figure is roughly 7 minutes of inference down to 2, about 3.4×** — from suppressed
repeats, a smaller step budget and a prompt that no longer carries 116 records. Not 95×. The 61
minutes were a sleeping laptop, and fixing the clock stops that time being *invisible*; it was never
compute that the budget made faster.

| | before | after |
|---|---|---|
| One scenario, inference | ~7 min | **~2 min** |
| One scenario, wall clock | 68.3 min | 43–152 s |
| Any step truncated | yes, unrecorded | **no, and recorded either way** |
| Duplicate records collected | 59 of 116 | 1–3 repeats suppressed per run |
| Outcome | step budget, no proposal | **supported, exit 0, both citations verified** |

`dev-stale-cache-01-live-06` is the first run to reach a gate-ready proposal: `revert_deploy dp-0002`,
fingerprint `1840cf23…`, `gate show` exit 0, both claims `verified` by the checker.

**All of §5 and §6 are prompt changes made during the development phase, which is what that phase is
for.** They are recorded here, before the freeze, and none of them was made in response to a score.

---

## C-012 — `gate evidence`, and three fabricated entries in the audit log

**Raised by:** Ashwin, 2026-12-17, before running a command I had just handed him.

> "Before I run step 2, make gate evidence genuinely read-only. It currently calls show(), which
> rewrites the proposal, refreshes the approval window and adds another show event. Inspecting
> evidence should not alter the approval state. Add a regression test confirming that."

### Why the command exists at all

`gate show` prints a proposal whose claims are a list of ids — `cl-001`, `cl-002`. A reviewer cannot
audit that. They can see that two claims were made, not what they say, not what evidence they rest
on, and not whether that evidence says what the claim says it says. The gate's one job is that a
person approves the specific thing in front of them, and the specific thing was not in front of them.
That is a defect in the deliverable, found by a reviewer trying to use it for its stated purpose.

### Why the first version was wrong

It called `show`, and `show` is not an inspection. It rewrites `proposal.json` with a fresh
`built_at` — **which restarts the 30-minute approval window** — and appends a `show` event to the
append-only gate log. So reading the evidence changed the approval state and recorded that a person
had been shown a proposal when nobody had.

Fixed by splitting `_assemble` out of `show`: everything `show` computes, with nothing written and
nothing logged. `show` raises refusals, writes and logs; `evidence` only reads. A refusal is
*returned* rather than raised, so a refused proposal can still be inspected — that is exactly when a
reviewer most needs to see it.

`tests/test_gate_evidence.py` asserts it byte for byte: the sha256 of `proposal.json` and of the gate
log, the file listing of the run folder, and `built_at`, all identical before and after — including
after ten consecutive inspections. And the one that matters: an approval window opened at T0 still
expires at T0+30 after four inspections inside it, and still *works* at T0+10.

### Three fabricated entries in the real gate log, which have not been deleted

The first version of `tests/test_gate_evidence.py` ran against `root=PROJECT_ROOT` and called
`gate.show(..., write=False)`. **`write=False` suppresses `proposal.json` and does not stop logging.**
So the test appended three `refused` events for `demo-integration` to the real
`evidence/approvals/gate-log.jsonl`, each stamped `2026-12-14T18:31:00Z` — the test file's fixed
clock — landing in the file *after* a `2026-12-17` entry.

They are fabricated audit records, written by the test suite, into the log whose purpose is to say
what a human was shown and when. They are identifiable by that out-of-order timestamp.

**They have not been removed.** Deleting entries from an append-only audit log because they are
embarrassing is the exact move the log exists to prevent, and a log that gets tidied when its
contents are inconvenient is worth nothing. The project has already refused once to backdate a
record it was ashamed of (the predictions table in `packet/audit-note.md`); this is the same
principle and it costs something this time.

Two guards added: every test in that file now runs against a copy in a temp directory, and
`TheSuiteMustNotWriteToTheRealAuditLog` asserts that the whole suite leaves the real log's sha256
unchanged.

**Left as a known sharp edge, declared not fixed:** `show(write=False)` still logs. The flag means
"do not write proposal.json", not "no side effects", and its name does not say so. Changing it now
would alter the behaviour of existing callers mid-evaluation; it is written down here instead.

---

## C-013 — the controlled failure changes the run, and copies the original aside

**CONTRACT 6 says:** `python3 -m tracecase change-demo <run_id>` "plants a change in a cited log
line inside a copy of the run."

**What was built:** `python3 -m tracecase change-demo <run_id>` copies the run's pristine sources
to `evidence/controlled-failure/<run_id>/before/`, then plants the change in the **live run
folder**. The copy is of the original, not of the thing that gets changed.

**Why the contract's wording could not be followed literally.** Release looks an approval up by
`run_id` *and* `proposal_id` (`gate._latest_approval`). A copy under a new run_id carries no
approval, so `gate.release` on it refuses with *"no approval for this proposal"* — a refusal that
proves nothing about fingerprints and would make the demonstration a lie by misdirection. The only
way to give the copy a valid approval is to write an approval record for a decision the human never
made. This project does not fabricate the human's participation, and would rather amend the
contract than forge a signature to satisfy its wording.

**Rejected alternative:** copy the approval record across to the new run_id and rewrite its
`run_id` field. It is three lines of code and it would have let the contract's sentence stand
unedited. It was rejected because the resulting file in `evidence/approvals/` would be an approval
with a real name on it that no person ever gave, sitting in the directory whose entire purpose is
to record that a person did. A contract sentence is cheaper to amend than that.

**Second rejected alternative:** run the whole gate demonstration on a clone of the run, so the
human approves the clone. Rejected because he reviewed `dev-stale-cache-01-live-06` specifically,
in his own terminal, and asked to make the decision on what he read. Moving the decision onto a
duplicate at the last moment would quietly change what he was approving.

**What keeps this safe.** Three things, each tested:

1. The **stored EvidenceRecord is never edited** — only the source file under `logs/`, `traces/` or
   `deploys/`. If the tool rewrote the record's frozen `sha256` too, both sides would move together
   and the gate would notice nothing. That is the exact failure CONTRACT 2.4 exists to prevent, so
   `test_the_stored_evidence_record_is_not_edited` pins it.
2. `--restore` is **byte exact**, verified by hashing the whole run folder before the plant and
   after the restore (`test_the_bytes_come_back_exactly`), and the fingerprint is checked back to
   the approved value.
3. Both the plant and the restore append to `evidence/controlled-failure/<run_id>/history.jsonl`.
   `change-demo` writes **nothing** to the gate log — it is not the gate and has no business
   speaking in the gate's voice. `test_change_demo_itself_writes_nothing_to_the_gate_log` holds
   that line.

**A second, smaller deviation, declared rather than hidden:** the contract says "a cited log line".
`dev-stale-cache-01-live-06` cites a trace span and a deploy event and **no log line at all**, so on
that run there is no cited log line to change. The tool prefers a cited `log_line` when the run has
one and falls back to the first cited record otherwise, reporting which rule fired
(`selection_rule` in `plant.json`). Refusing to demonstrate the gate on runs without a cited log
line would have made the demonstration a property of the sample rather than of the system.

**Not covered by this change:** the recovery path. CONTRACT 6 says recovery is "a fresh collection,
a fresh proposal and a fresh approval, all recorded". `--restore` is not that — it is a way to give
the preserved run back its original bytes after the demonstration, so the artifact the human
reviewed survives the demo. The recovery proper is still a fresh `agent run`.

---

## C-014 — a read-only HTTP adapter and a browser client, neither named in the contract

**CONTRACT 2 names** the artifacts (`evidence/`, `results/`) and **CONTRACT 3** names the modules
(`agent.tools`, `agent.loop`, `agent.checker`, `agent.gate`, `eval.harness`). It names no HTTP
server and no user interface. Both are added here, declared before the first line of either lands.

**What is added:** `api/` (Python, standard library only, read-only, bound to `127.0.0.1`) and
`web/` (React + TypeScript + Vite, its own dependency tree, nothing of it imported by Python).

**What is not changed:** `agent/`, `eval/`, `faults/`, `tracecase/`, the frozen prompts, the
catalogue, the run manifest, and every byte under `evidence/`. The CLI and the offline workflow are
unaffected: `python3 -m unittest` still passes on a clean checkout with no Node installed and no
network.

**The rule that makes this safe, and how it is enforced.** The adapter has **no write path at
all** — not a disabled one, not a guarded one, none. Four tests hold that line:

1. `api/` may not import any function that writes. `gate.show`, `gate.approve`, `gate.release`,
   `changedemo.plant` and `changedemo.restore` are absent from the module namespace, asserted by
   inspecting it rather than by convention. The read-only `gate._assemble` and `gate.evidence`
   exist because C-012 extracted them for exactly this reason.
2. Every non-GET method returns 405 before routing.
3. The listener binds `127.0.0.1`, never `0.0.0.0`. An evidence browser answering the local
   network is a threat model this project never reasoned about.
4. A digest over the whole of `evidence/` is taken before and after exercising every endpoint and
   asserted unchanged — the same check the suite already runs against the gate log.

**Rejected alternative: let the adapter invoke `eval.harness` on request** so the evaluation screen
is always current. Rejected because the harness writes its report, which would make rule 1 read
"no write path except this one" — and a safety property with an exception is a different, weaker
property. The screen reads a frozen report written by the CLI instead, and is honest about being
only as fresh as the last run. Decided by Ashwin, 2026-12-17.

**Rejected alternative: approve in the browser.** `gate.approve` refuses a non-tty on purpose
(CONTRACT 3.4): the check is on the channel, because an unattended pipe cannot be told apart from
the agent approving its own work. A local server with a button is exactly that pipe wearing a
different hat. Approval stays at the terminal. A browser approval flow would need its own design
review and its own entry here; this is not it.

**Why a UI at all, stated plainly:** it is scope the contract did not ask for, added because the
work is also a portfolio artifact. It earns its place only if it makes the project's actual claims
*more* legible — the fingerprint invalidation, the three numbers that never merge, the four
preserved failed runs, the unscored results — rather than dressing them up. Where the data is
absent the interface renders the absence; `UNSCORED` is a visual state with no number in it, and
the baseline arm reads `NOT RUN` rather than zero.

Plan: [docs/FRONTEND-PLAN.md](FRONTEND-PLAN.md).

---

## C-015 — a fingerprint mismatch spends the approval permanently

**CONTRACT 2.4 says:** release recomputes the fingerprint and refuses on any difference, and "a
fresh approval is required."

**What it did not say, and what the code therefore did not do:** whether the *same* approval
becomes usable again once the difference goes away. It did. Demonstrated end to end before the
fix, on a copy of the real run:

```
show -> approve ap-0001 -> plant a change in a cited span -> release REFUSED
     -> restore the bytes -> release SUCCEEDED, on ap-0001
```

Nobody looked at anything between the refusal and the release. The gate treated "the fingerprint
matches again" as "the approval still stands". That is the one piece of reasoning CONTRACT 2.4
refuses to do everywhere else: it says *for any reason* and makes no attempt to classify a change
as benign. **Undoing a change is still a change having happened**, and a signature given before it
happened cannot speak to what happened after.

**The rule:** an approval that has been refused at release for `fingerprint_changed` is **spent**.
Release refuses it from then on, whatever the live state, and a fresh `show` + `approve` is the
only way forward. Raised by Ashwin on 2026-12-17: *"I want a detected fingerprint mismatch to
permanently invalidate that specific approval. Restoring the original evidence should still
require fresh human review and approval."*

**Where the fact lives: nowhere new.** It is derived from the append-only gate log, which already
records every refusal with its `approval_id`. `gate._spent_approvals()` reads the log;
`gate.approval_is_spent()` is the public question. No flag is written, no `ap-0001.revoked.json`
is created, and the approval record on disk is never rewritten.

**Rejected alternative:** a `spent: true` flag on the approval record, or a sibling revocation
file. Either is a second source of truth about whether a signature is still good, and it would be
the first thing a determined caller deleted. A derived fact cannot drift from the history it
describes, and it cannot be removed without removing the refusal itself from an append-only log.

**Only drift spends an approval.** `SPENDING_REASONS` is `{"fingerprint_changed"}` and nothing
else. An expired window is a reason to ask again, not evidence that the world moved underneath
the signature; an ungrounded action is a property of the proposal rather than of the approval.
Burning a signature for either would punish the reviewer for the clock.

**Check order:** the spent check runs **before** the window check. A spent approval is dead
whether or not its window is open, and reporting `window_expired` for one would name the less
specific truth.

**What this does to the live tree:** `ap-0001` — Ashwin's real approval of
`dev-stale-cache-01-live-06`, refused at 17:11:38Z for `fingerprint_changed` — **is now
permanently spent**. Restoring the planted evidence will not bring it back. Nothing was written to
make that true; it follows from the log entry that was already there.

**A test it invalidated.** `test_changedemo.test_release_succeeds_once_the_evidence_is_back`
asserted the hole. It was written by me on 2026-12-17, passed, and was wrong. It is now
`test_restoring_the_evidence_does_not_revive_the_approval`, with the original intent recorded in
its docstring rather than deleted.

Reproduction and rules: `tests/test_spent_approvals.py`, 26 tests.

---

## C-016 — the adapter reports what a run did NOT read, and whether a run counts

**Date:** 2026-12-17
**Touches:** CONTRACT §7 (the read-only adapter, added by C-014). No change to the gate, the
agent loop, the evaluation logic, the rubric, the frozen prompt or any historical evidence.

Two read-only additions, both prompted by things a reviewer found that the console could not show.

### 1. A run folder is not an evaluation result, and the payload now says which it is

The console listed eighteen run folders. The catalogue holds eighteen scenarios. The two
eighteens are different eighteens — eleven runs are named in `eval/RUN-MANIFEST.json` as the
result for a scenario, seven are preserved development attempts excluded with stated reasons, and
seven catalogue scenarios have no run at all — and nothing in the API said so, so the list read
as an evaluation set.

`reader.run_selection()` reads the manifest; every run summary carries
`selection: {status, scenario_id, arm, experiment, reason, counts_toward_evaluation}` with
`status` one of `selected`, `excluded`, `undeclared`. `reader.overview()` reports `runs`,
`runs_selected`, `runs_excluded`, `runs_undeclared`, `scenarios_with_a_selected_run` and
`scenarios_with_no_run` as six separate counts.

**Failure direction.** With no manifest on disk every run is `undeclared`, never `selected`. The
absence of a declaration can only ever subtract from what is claimed.

**Rejected alternative:** inferring selection from the run id prefix, which is what the harness
once did and which is how a preserved *failure* came to be resolved as the result for
`stale-cache-01` because it sorted last. Alphabetical order is not a reason to prefer a result,
and a label the UI invents is a label the UI can get wrong.

### 2. `run_evidence` reports the levels that were available, not only those collected

Ashwin's gate review of `dev-stale-cache-01-live-06` observed that the agent "missed all 39
warning-level records". The console could not have shown that: all fifty log records the agent
collected are `info`, so a page reporting collected evidence truthfully would have displayed
"warnings: 0" and implied there were none. There are 39, in the run folder, unread.

`run_evidence` now also returns `available`: the level histogram of the `.log` files in the run
folder, counted from disk and never from `evidence.json`. The console renders the pair —
**0 / 39 warning records read** — and the gap between the two columns is the agent's reading.

**Rejected alternative:** leaving it to the evidence explorer to compute. The count has to come
from the same read-only adapter that serves the records, or two sources of "what was there" exist
and the interesting one is the one nobody maintains.

### 3. `GET /api/approvals`

Derives each approval's standing from the append-only log and `gate.approval_is_spent` (C-015):
`live`, `invalidated`, `expired`, `spent`. Nothing is stored. The endpoint exists so that
**spent** is visible as a distinct and permanent state rather than shown as "invalidated", which
sounds recoverable and is not.

**Still no write path.** Three new routes, all GET. `do_POST`/`PUT`/`PATCH`/`DELETE`/`CONNECT`/
`TRACE` still return 405 before routing, `make_server` still refuses a non-loopback host, and
`tests/test_api.py` still asserts all of it. Approval and release remain terminal commands.

Tests: `tests/test_api.py` (66), `web/src/test/outcome.test.ts` (15),
`web/e2e/console.spec.ts` (31).

---

## C-017 — the prompt is versioned, test writing is not gate activity, and no report carries a home directory

Four changes, from Ashwin's review of 2026-12-17. Each one is here because a number or a document
was saying something that was not quite true, and in three of the four cases the fix is to stop
merging two things that look alike.

### 1. The agent prompt is versioned: `P-1` and `P-2`

The worked example in `agent/loop.py` showed a conclude object in which every field was a
placeholder except two: the action name `revert_deploy`, and the thought — *"the cache TTL change
in the last deploy fits the symptom and the timing"*. That sentence is a plausible diagnosis for
a large part of the catalogue: 12 of 18 recorded causes are a deploy, a rollout or a migration,
and 3 of 18 are the cache family. The abstain example in the same block also framed the question
around deploys. The agent met a worked answer before it read any evidence.

`loop.resolve_prompt_version()` now selects between two versions, by argument, by
`TRACECASE_PROMPT_VERSION`, or by `loop.DEFAULT_PROMPT_VERSION`. An unrecognised value raises
rather than falling back, so a typo cannot quietly produce a run under the wrong prompt. Each run
records the version in `run-config.json`. `docs/PROMPT-VERSIONS.md` holds both texts, the
measurement that motivated the change, and what the measurement does **not** establish.

**The default stays `P-1` until the comparison is run.** Moving it first would mean every arm
already measured was measured against a prompt no longer in the file.

**Rejected alternative:** editing the example in place. It is the cheaper change and it destroys
the ability to compare: nine of the eleven selected development runs were produced under `P-1`,
and a prompt you cannot rebuild turns those runs into numbers with no procedure attached.

**Also rejected:** a placeholder in the action `name` position, which would have removed the
action anchor completely. The gate refuses an action name it has no rule for (C-008), so a model
copying the placeholder would end its run with nothing. `P-2` shows one conclude example per
declared action instead, iterating `gate.ACTION_TARGET_KIND` so the example cannot drift from
what the gate accepts.

### 2. Gate-log counts separate genuine activity from test contamination

Four entries in the real gate log were written by test runs whose `root` pointed at the
repository (C-012), and **three of the four are refusals**. Every count taken over the whole file
therefore reported eight refusals where the gate, driven by a person, refused five times. The
console showed that eight.

`provenance.partition_gate_log` is now the single definition of genuine-versus-flagged, used by
`gate_log`, `overview` and `approvals` so the headline figure and the audit page cannot drift
apart. The headline is always the genuine count; the flagged count travels beside it under its
own name, never folded in and never dropped. `/api/gate-log` additionally returns `counts_all`
for anyone reconciling against the raw file.

**Nothing is removed.** All 22 entries are still served, in file order, each flagged one carrying
the annotation that says who wrote it and why. Deleting entries from an append-only audit log
because they are embarrassing is the exact move the log exists to prevent.

**Rejected alternative:** filtering the flagged entries out of the log endpoint. That produces a
clean log and an unauditable one — the reader could no longer see that the contamination
happened, which is the fact worth reporting.

### 3. No response carries this machine's home directory

Frozen reports quote absolute paths in their own prose — the evaluation page rendered *"baseline
directory not found: /Users/&lt;name&gt;/.../results/baseline"* — and those pages are screenshotted
into a submitted report. `api/server.py` collapses the home prefix to `~` over the whole
serialized body, at the one point every response passes through: a new endpoint cannot forget it,
whereas a dozen scattered substitutions can. `web/e2e/console.spec.ts` asserts no screen renders
a `/Users/` path.

Files on disk are untouched. `scripts/sanitize_presentation.py` writes sanitized **copies** under
`presentation/` for the submitted documents, prints what it changed, and has a `--check` mode
that fails if a copy is stale. The originals are the measurement record, and a record someone has
been through with a text editor is not evidence of anything.

### 4. The ollama per-call deadline is configurable

`agent/model.py`'s docstring described the 300s timeout as "configurable"; it was not, and the
baseline CLI had no flag for it. 300s was generous at `num_ctx` 8192 and was not at 32768: the
experiment-B baseline arm lost `bad-config-deploy-02` to the deadline. Because that arm is what
**writes** the MS-1 subset, the agent arm would then have skipped the same scenario — two arms of
a matched comparison covering different scenarios, which is no comparison at all.
`TRACECASE_OLLAMA_TIMEOUT_S` now sets it; the default is unchanged at 300 so nothing silently
moves for runs already measured. `scripts/run_dev_arms.sh` exports one value for every arm, and
counts a missing subset as a failure of the whole script rather than printing "SKIPPED" and
exiting 0.

Tests: `tests/test_prompt_versions.py` (11), `tests/test_api.py` (73),
`web/e2e/console.spec.ts` (41). Suite: 934.

---

## C-018 — restored evidence and restored authorization are reported as two different things

**Cause: a state nobody had produced before.** On 2026-12-18 Ashwin restored the planted change in
`dev-stale-cache-01-live-06` at his own terminal. All four files came back byte for byte, the live
fingerprint returned to the approved `1840cf232a7c3086…`, and both cited records verified again.
`gate release` refused anyway — correctly, and with a **different reason**:

```
entry 22  2026-12-17T17:11:38Z  refused  release  fingerprint_changed
entry 23  2026-12-18T01:38:11Z  refused  release  approval_spent  spent_by: ["2026-12-17T17:11:38Z"]
```

His requirement, recorded in `MY-WORDS.md` and
`evidence/controlled-failure/dev-stale-cache-01-live-06/RULING.md`:

> Restoring the original evidence and restoring authorization are two separate things. Once the
> system detects a change after approval, I want that approval to remain invalid even if the
> original evidence is restored. Otherwise, the requirement for fresh human review could be
> bypassed.

**The gate was already right.** C-015 derives *spent* from the append-only log rather than storing
it, so it cannot be undone by putting files back. Nothing in `agent/gate.py` changed.

**The console was wrong, and had been wrong safely.** Until that restore, every spent approval in
existence also had a mismatched fingerprint. The two facts had never disagreed, so the interface
had quietly fused them: the approvals page explained a spent approval as *"The evidence moved
after approval"*, and the investigation page drove its whole gate panel off the fingerprint. The
moment the files came back, that page showed `VALID — inputs unchanged`, a signed approval with a
green rule down the side, and no indication whatsoever that release would refuse.

A description that is accurate only because a state is unreachable has not been tested. It was
not a rendering bug; it was a claim nobody had ever been in a position to falsify.

### What changed

**`/api/runs/<id>/gate`** — the `approval` block now carries `spent`, `usable`, and `refusals`
(every genuine refusal against that approval, oldest first).

**`/api/approvals`** — each record now carries `evidence_state` (`matches` | `moved` | `unknown`),
`restored_after_spend`, and the same `refusals` list. `evidence_state` and `standing` are
reported separately and **neither may be derived from the other**; `restored_after_spend` marks
the combination that proves the point.

**The console** distinguishes the two everywhere it previously conflated them. The fingerprint
strip reads `INPUTS UNCHANGED — but the approval is spent` rather than `VALID`, in the spent
colour, with a lock. The investigation page's human-decision panel carries a spent banner naming
both refusals. The approvals card says the evidence *has since been restored* and the approval is
still dead, rather than speaking about restoration hypothetically.

**Both refusals are shown, never just the latest.** The pair is the finding: the first names a
changed fingerprint, the second — written when the fingerprint matched again — names the first.
Showing only the newest would hide why the approval died; showing only the oldest would suggest
it might work now.

**Rejected alternative:** deriving "the evidence moved" from `standing === "spent"` in the client,
which is what the old copy did implicitly. One boolean in the payload is cheaper than a sentence
in the UI that is true until it isn't, and C-016 already settled that a label the UI invents is a
label the UI can get wrong.

**Rejected alternative:** re-planting the change so the old screenshots stay accurate. The restore
is evidence and is not undone to protect a picture. The fourteen images taken while the change was
live are preserved in `docs/screenshots/2026-12-17-planted/` with a README stating what they show
and why that state is now unreachable; the current set shows the restored state.

Tests: `tests/test_api.py` (85), `web/src/test/outcome.test.ts` (17),
`web/e2e/console.spec.ts` (45). Four pre-existing e2e assertions pinned the planted world and were
updated to the restored one rather than worked around; one pinned a fixed count of refused runs
and now asserts the property instead, because experiment arms add run folders while tests run.

---

## C-019 — an evaluation label may be declared without being scored

**Cause: a result that belonged to no experiment.** The eleven `dev-<scenario>-p2` runs are the
`P-1` vs `P-2` prompt comparison (C-017.1, D5). They are real agent runs over the same eleven
development scenarios, on disk in `evidence/runs/`, and they are not part of experiment A or
experiment B. `eval/RUN-POLICY.md` rule 4 says every run folder on disk is either selected or
explicitly excluded with a reason, so leaving them undeclared was not available. Declaring them
under `A` or `B` would have been worse: it would fold a prompt-comparison run into a scored
arm whose whole point is that one variable was held fixed.

**What changed.** `eval/RUN-MANIFEST.json` gained eleven entries under a third experiment label,
`P2`, and `eval/RUN-POLICY.md` gained rule 6: a label may be **declared but not scored**. The
harness's `--experiment` still accepts only `A` and `B`, so no report can be generated from `P2`
by accident. `select_runs` already scoped selection to one `(arm, experiment)` while checking
accountedness across all entries, so no harness code changed.

**Rejected alternative: excluding them, with "prompt comparison, not a scored run" as the
reason.** It would have satisfied rule 4 in one line and no code would have moved. It was
rejected because `excluded` is where failed, superseded and contaminated runs go, and the policy
file says so. Eleven clean runs that answer the question D5 asks are not failures, and burying
the only measurement of the prompt change in the same block as a truncated run and a mistyped
scenario id would make the record harder to read in exactly the place it matters most.

**Rejected alternative: adding `P2` to `--experiment`'s choices.** One line, and it would make
the comparison scoreable by the same harness as everything else. Rejected because the harness's
three numbers are built for the agent-versus-baseline comparison, and `P2` has no baseline arm —
a report would print a comparison table with one side empty and invite exactly the merge that
`eval/RUN-POLICY.md` and `eval/DEV-RESULTS.md` both forbid. The distinction the manifest now
records is the point: an undeclared run is a hole in the record, an unscored one is a stated
choice, and the two must not look alike.

**Status:** accepted. `eval/RUN-POLICY.md` amended. Measurement in `docs/PROMPT-VERSIONS.md`;
the claim it overturns is in `eval/ANCHORING.md` §3.

---

## C-020 — a parse failure says what failed, and quotation is not citation

**Cause: Ashwin checked a number against the raw records.** On 2026-12-18 he reported that at
least seven experiment-B baseline responses carry non-empty `evidence` arrays while
`eval/baseline.py` writes `"claims": []`, and asked for the statement that the baseline cited
nothing to be corrected. The measured figure is **eleven of eleven**. Full working in
`docs/BASELINE-CITATION-CORRECTION.md`; measurement in `scripts/citation_ladder.py`.

### C-020.1 — four levels, never collapsed into one word

`claims: []` at `eval/baseline.py:1464` is correct and stays. A **claim** is an assertion plus a
`cites` list of record ids `agent.checker.verify()` can resolve; the baseline emits no ids, so it
has no claims. The error was in prose that turned a statement about structure into a statement
about behaviour: `eval/DEV-RESULTS.md` said the baseline *"cited nothing, in any run, not once"*.

Four distinct things are now reported separately wherever any of them appears:

| | |
|---|---|
| **L1 quotation** | a string reproduced from the evidence, no identifier, nothing can resolve it |
| **L2 structured citation** | an assertion carrying `cites: ["ev-0054"]` |
| **L3 verified citation** | L2 resolved by `agent.checker.verify()` against the frozen evidence |
| **L4 human-assessed support** | a person deciding, against `eval/RUBRIC.md`, whether the record supports the claim |

Experiment B baseline: **L1 = 27 distinct quotations across 11 of 11 responses; L2 = L3 = 0;
L4 unrun.** L3 does not imply L4 — CONTRACT §2.2, the three numbers are never merged — and L1
implies neither.

**Rejected alternative: populating `claims` from the baseline's `evidence` array.** It would make
the arms look comparable and the table would fill in. Rejected because it would manufacture the
very thing being measured: a `cites` list synthesised by us is not a citation the model produced,
and the baseline arm's defining property is that it emits no addressable reference. Filling the
field would hide the finding inside the number meant to report it.

### C-020.2 — `extract_diagnosis` no longer reports a cause it did not establish

Four of eleven records carry `diagnosis: null` with a reason the raw text beside it disproves. Two
said *"a JSON object was present but carried no 'diagnosis' key"* over text whose first key is
`"diagnosis"` — the object never parsed, so no key was read. Two said the response *"was not the
JSON object the prompt asked for"* and quoted a prefix that is exactly that object — it began
correctly and was cut off mid-array by a repetition loop running past `num_predict`.

`extract_diagnosis` now distinguishes four outcomes: *did not parse as JSON* (with the decoder's
error), *parsed but carried no key*, *began as the object and was cut off before closing* (with
the unclosed-brace count), and *not that kind of response at all*.

**`diagnosis: null` was right in every one of the four and still is.** A response that did not
finish parsing was not read, and inferring its content would be inventing an answer. This change
moves reason strings only. `tests/test_baseline.py::TestAParseFailureSaysWhatActuallyFailed`
asserts that every stored `diagnosis` in `results/baseline-B/` reproduces exactly under the new
code — no scored number moves.

**The four preserved records still carry the old messages and are not edited.** A record is
evidence of what was run (C-002, `eval/RUN-POLICY.md`). The difference between what they say and
what the current code says is documented, not erased.

**Rejected alternative: re-running the four scenarios so the records carry accurate messages.**
Tempting, cheap, and wrong. The run would be a different run — a different sample from a
non-deterministic arm at a different time — and swapping it in to fix a *message* would discard a
measurement to tidy up its description. The stored diagnoses would also no longer be the ones the
reported numbers were computed from.

### C-020.3 — the matched-evidence premise is reported per scenario

Experiment B's claim is that both arms read the same bytes. On `slow-query-01` the baseline prompt
was trimmed by our own budget — 380 characters of 54,398, **0.70%** — so on that scenario they did
not. `eval/DEV-RESULTS.md` now reports the **ten fully comparable scenarios** as the matched
comparison and `slow-query-01` separately.

Removing it changes one figure: agent `insufficient_evidence` 4 → 3. Both arms failed on it
regardless.

**Rejected alternative: keeping all eleven in one table with a footnote.** The footnote was
already there in the form of `prompt_truncated`, sitting in the record where nobody reads it, and
the headline number was computed over eleven anyway. A qualification that does not change the
number it qualifies is decoration.

**Status:** accepted. No contract section amended — C-020.1 and C-020.3 are reporting
corrections, C-020.2 is a diagnostic-message fix that leaves every scored value unchanged.

---

## C-021 — a run that produced no diagnosis is not "unscored"

**Cause: finishing the scoring pass exposed it.** On 2026-12-18 Ashwin completed both human
passes — 24 claim-support labels and 21 diagnosis verdicts, every one of them. The experiment-B
agent arm still reported `unscored: 2`, with `decided_by: "nobody yet — no diagnosis_verdict in a
label file"`.

That was false. The two runs are `dev-dependency-timeout-01-b1` and
`dev-exhausted-connection-pool-01-b1`, both `stop_reason: tool_error`, both with no `draft.json`
and `diagnosis: null`. **There is no answer to compare against `true_cause`, and no label file
will ever produce one.**

**Why it matters more than a word.** `unscored` has a specific meaning in this project, repeated
in the rubric, the harness output and the console: *a person has not judged this yet, and it is
never a pass*. That warning exists to stop an unfinished pass being read as a result. Pointed at
a run that cannot be judged, it does the opposite — it reports finished work as abandoned. The
harness already got this right for parse failures, with a comment saying exactly why: *"The model
did not decline and it did not answer: there is no diagnosis to judge."* A `tool_error` is the
same situation arriving by a different route, and it fell through to the wrong bucket.

### What changed

`score_diagnosis` gained an outcome **`no_answer`**, checked after abstention and before the
human verdict: the run produced no diagnosis, so it is never correct, never incorrect, never an
abstention, and **not unscored**. `decided_by` names the `stop_reason`. A human verdict written
against such a run does not rescue it — `tests/test_harness.py` pins that, because a label cannot
conjure an answer the run never gave.

The console's evaluation page showed the hard-coded sentences *"Ten diagnoses await a human
verdict"* and *"{n} claims await a human label"*. Both were true when written and both were
false the moment the pass completed. The page now renders the scored figures when every label is
in, falls back to the `UNSCORED` chip when any is missing, and lists `produced no diagnosis` as
its own line.

Two end-to-end tests pinned the unscored state — one asserted *exactly two* `UNSCORED` chips,
one was named *"claim support is still unscored"*. Both now assert the **property** instead of
the state: an unjudged number is never drawn as a zero, and the diagnosis buckets must sum to the
number of scenarios in the arm. A test that pins today's state makes tomorrow's correct result a
failure.

**No human judgement moved**, and no `correct`/`incorrect` count changed. Two runs moved out of
`unscored` and into `no_answer`.

**Rejected alternative: counting them as abstentions.** The arithmetic would have closed and the
arm would have read 5 incorrect, 6 abstentions, 0 unscored. Rejected because an abstention is a
deliberate act — the agent deciding it has not got enough to go on — and that is a *result* this
project treats as good behaviour. A loop that crashed on its second tool error did not decide
anything. Folding a failure into the abstention count would flatter the arm with the one outcome
it is most important not to inflate.

**Rejected alternative: leaving it and explaining it in the write-up.** The numbers are read from
the console and the JSON far more often than from any prose, and a footnote does not travel with
a screenshot.

**Status:** accepted. No contract section amended; `DIAGNOSIS_OUTCOMES` gains a member and the
counts still sum to the scenario count for every arm, which is now asserted.

---

## C-022 — the freeze covers the system, not just the scoring

**Cause: Ashwin authorised the held-out run, conditional on a freeze.** On 2026-12-18:

> Once these corrections are verified, freeze the implementation, prompts, model configuration,
> selection rules, scoring rubric and evaluation methodology in a dedicated commit. I authorize
> running the seven held-out scenarios after that freeze.

`freeze_stamp()` already existed and already fingerprinted three files: `eval/RUBRIC.md`,
`eval/harness.py`, `eval/baseline.py`. That is enough to say two reports were **scored** the same
way. It is not enough to say they were **produced by the same system**: the prompt, the sampling
parameters, the agent loop, the gate and the checker were all outside it, so two runs under
different prompts could have carried an identical fingerprint. Given that `P-2` exists in the
tree and `TRACECASE_PROMPT_VERSION` can select it, that gap was reachable rather than theoretical.

### What changed

`FROZEN_FILES` went from 3 to **19**, grouped by what the authorisation named: the prompts
(`agent/loop.py`, which holds `P-1`, `P-2` and both worked examples), model configuration
(`agent/model.py`, `agent/context.py`), implementation (`checker`, `gate`, `fingerprint`, `canon`,
`policy`, `__main__`, the three tools), the selection rule, the rubric, the evaluation programs
and policy, and `contracts/CONTRACT.md`.

The freeze is now **recorded and checkable** rather than asserted:

- `eval/freeze.json` — the stamp: every path, its sha256, the combined fingerprint
  `6984cef2b30e…`, the freeze id `freeze-1-2026-12-18`.
- `scripts/verify_freeze.py` — recomputes and compares file by file. Exit 0 unchanged, exit 1
  with the list of what moved.
- `eval/FREEZE.md` — what is frozen, what is not and why, and what the freeze commits to.
- `eval/RUN-MANIFEST.json` — `frozen: true` with the same fingerprint, so the two records cannot
  drift apart silently. A test asserts they agree.

Both development reports were regenerated under the freeze id, so every report in `results/`
carries fingerprint `6984cef2b30e…` and a held-out report can be compared with them.

### What is deliberately not frozen

`faults/` (inputs, written before any run), run records and label files (outputs — held-out runs
are *appended* after the freeze, which is the authorised next step), the console (it cannot change
a number), and documentation (freezing prose would mean a corrected sentence invalidated a
measurement).

**Rejected alternative: freezing `faults/catalogue.json` too.** It would look more thorough.
Rejected because the catalogue is the question, not the answer: freezing it alongside the system
implies it was in play, when in fact every `true_cause` was written before any agent ran and the
held-out seven have never been read by one.

**Rejected alternative: making the manifest itself immutable.** `frozen: true` could have meant
"this file may not change". Rejected because the authorised next step is to append seven held-out
entries to it. The freeze fixes the **system**; the manifest records **which runs count**, and
those are different things. `what_frozen_means_here` says so in the file, and a test pins it.

**Rejected alternative: leaving `--write` out of the verifier.** Safer against misuse, and it
would make declaring a second freeze a manual-editing job. Kept, with the docstring and the
failure message both stating plainly that re-stamping to silence a warning turns the check into
a decoration.

**Status:** accepted. No contract section amended — the fingerprint widened, nothing about how
results are produced or scored changed. Both development reports were re-emitted; **no number
moved.**

---

## C-023 — two reporting defects in a frozen file, corrected beside it rather than in it

**Raised by:** Ashwin, 2026-12-19, reading the held-out reports against the run manifests.
**Status:** proposed. **Not applied.** Both defects are in `eval/harness.py`, which is inside
`freeze-1-2026-12-18`.

### Defect 1 — rule D4 is applied before checking that an answer exists

`eval/RUBRIC.md` D4 reads:

> **a confident answer on an `answerable: false` scenario is `incorrect`, by definition, and the
> harness applies that in code.**

The precondition is *a confident answer*. `score_diagnosis` checks in this order:

```
no_run → parse_failure → abstained → answerable is False → no_answer
```

The fourth branch returns `incorrect` for **any** non-abstaining run on an unanswerable scenario,
including one that produced no diagnosis at all. The `no_answer` branch added by C-021 sits below
it and is unreachable in exactly that case.

**Observed.** `held2-exhausted-connection-pool-03-a1` and `held2-gc-pause-02-b1` both stopped
`tool_error`, with `proposal_id: null` and no `draft.json`. Both were reported `incorrect`, reason
*"a confident answer on an answerable:false scenario"*. There was no answer, confident or
otherwise.

**The rubric is right; the code misapplies it.** No rubric change is proposed.

**Why development never showed it.** The bug needs a run with no diagnosis *and* an unanswerable
scenario. Development's two `no_answer` runs were both on answerable scenarios, where the order of
those two branches does not matter. Held-out has three unanswerable scenarios and two of the three
`tool_error` runs landed on them. C-021 was written and tested against the development case and
was correct for it.

**Severity.** It turns *"the run never answered"* into *"the run answered and was wrong"* — the
single direction of error this project exists to avoid. It inflates `incorrect` and understates
`no_answer`.

### Defect 2 — `live_model_calls` and `adapters_that_served` ignore the split

`evaluate_arm` filters per scenario:

```python
run = runs_by_scenario.get(scenario["scenario_id"])        # line 1702, correct
```

but the `model` block iterates the whole index:

```python
sum(run.get("runtime_model_calls") or 0 for run in runs_by_scenario.values())   # line 1856
```

`runs_by_scenario` holds every agent run on disk for the experiment — all eighteen scenarios, not
the split's seven or eleven. Both reports therefore print the same combined total:

| | reported | development | held-out |
|---|---|---|---|
| experiment A | 108 | 66 | 42 |
| experiment B | 102 | 61 | 41 |

Every other field in the arm is split-correct: `scenarios_in_set`, `runs_found`, `per_scenario`,
and all three numbers. Only these two leak. Lower severity — no score is affected — but it is a
number in a submitted report that is wrong by a factor of two and a half, and it silently changed
meaning when attempt 2 landed: the development report said 66 before the held-out runs existed.

### The fix, and why it is not applied yet

```python
# move this ABOVE the `answerable is False` branch
if run.get("diagnosis") in (None, ""):
    return {"outcome": "no_answer", ...}

# and scope the model block to the scenarios being reported
runs_in_this_split = [runs_by_scenario.get(s["scenario_id"]) for s in scenarios]
```

Two lines of logic. Applying them means editing a frozen file, which would break the comparability
between the development and held-out reports that the freeze exists to create — the whole reason
the held-out run waited for a freeze at all.

So `eval/report_correction.py` reads a preserved report, corrects exactly those two fields, and
writes a `-corrected.json` companion. The originals are not touched.

| report | as the frozen harness emitted it | corrected |
|---|---|---|
| held-out A, agent | 2 incorrect · 1 abstained_correct · 4 unscored | **1 incorrect · 1 no_answer** · 1 abstained_correct · 4 unscored |
| held-out B, agent | 2 incorrect · 1 abstained_correct · 3 abstained_incorrect · 1 unscored | **1 incorrect · 1 no_answer** · 1 abstained_correct · 3 abstained_incorrect · 1 unscored |
| dev A, agent | — unchanged — | live_model_calls 108 → 66 |
| dev B, agent | — unchanged — | live_model_calls 102 → 61 |

**Rejected alternative: edit `eval/harness.py` and re-emit everything under a second freeze.**
This is the correct end state and it is what should happen once the submission is no longer in
flight. Rejected *now* because re-freezing mid-submission means every number in every document
changes provenance at once, two days before the deadline, to fix one miscounted bucket and one
provenance figure.

**Rejected alternative: overwrite the reports in place.** Cheaper and tidier. Rejected because a
report someone has been through with an editor is not a measurement — the same reasoning as
C-017.3.

**Rejected alternative: recompute the whole report outside the harness.** It would avoid the
awkward two-file arrangement, but it duplicates frozen scoring logic in unfrozen code, and a
second implementation that disagrees with the first is worse than one that is wrong in a
documented way.

**Tests:** `tests/test_report_correction.py`, 13 of them, split deliberately into
*characterisation* (they assert the defect, so that fixing the harness turns them red and forces
the correction module to be retired) and *regression* (the correction fires only where a run truly
produced nothing, never on a human label, never when it cannot tell).

**What this does not touch.** No human label was read, written or changed; a test asserts the
module's source contains neither `support_label` nor `diagnosis_verdict` nor `eval/labels`.

---

## C-024 — consolidating `canonical_json` into one helper: future work, deliberately not done

**Raised by:** Ashwin, 2026-12-19, ruling on audit finding F5.
**Status:** accepted as an improvement. **Not implemented.** Recorded so it is not forgotten and
not quietly claimed as already done.

### What is actually true today

F5's write-up said the spelling was "written down once". It is not. Three modules each call
`json.dumps` themselves:

| file | what it serialises |
|---|---|
| `agent/canon.py` | the written-down reference, and the one other code is meant to read |
| `agent/fingerprint.py` | a proposal's action, and re-resolved locators |
| `agent/tools/__init__.py` | an EvidenceRecord for a trace span or a deploy event |

`agent/canon.py` is documentation plus a function; nothing imports it in place of the other two.
What holds the three together is `tests/test_canon.py`, which asserts they agree byte for byte
across twenty cases. **That is consistency enforcement through tests, not consolidation**, and
Ashwin was right to make the distinction: the correctness of the system rests on three
independent implementations continuing to agree, and the only thing noticing if they stop is a
test.

### What was added instead, now

Ashwin: *"I support adding an automated discovery test for canonical_json implementations. Keep
the existing behavioural tests."*

`tests/test_canon.py` gained two tests. `EveryImplementationIsDiscovered` walks `agent/`, `eval/`,
`api/`, `tools/` and `tracecase/` for every `def canonical_json` and fails if one is not in
`IMPLEMENTATIONS` — because the list was hand-maintained with a comment saying *"If a fourth copy
appears, add it to IMPLEMENTATIONS"*, and a convention is not a check. The same pattern had failed
in this project on the same day: `scripts/sanitize_presentation.py` named one report by hand while
three others went unsanitised. A second test asserts the walker actually finds the three we know
about, so a discovery test that discovers nothing cannot pass silently.

`ConsolidationIsStillOutstanding` asserts all three files still call `json.dumps`, and its failure
message says what to do when consolidation lands: retire the test and say so in the packet, rather
than deleting it quietly.

### Why consolidation is not done now

All three files are inside `freeze-1-2026-12-18`. Editing any of them changes the freeze
fingerprint, which would mean every development and held-out report no longer shares a
fingerprint — destroying the one property the held-out run waited for a freeze to obtain. The
evaluation is finished; the freeze outlives it only until the submission is in.

**Rejected alternative: consolidate now and re-freeze.** Correct end state, wrong moment. It
changes the provenance of every number in every document two days before the deadline to remove a
duplication that three tests currently hold shut.

**Rejected alternative: leave it at the two new tests and say nothing.** The tests make drift
detectable. They do not make the duplication go away, and the packet would then be describing a
tidier system than exists.

### The change, when it is made

Have `agent/fingerprint.py` and `agent/tools/__init__.py` import and call
`agent.canon.canonical_json`, delete their local definitions, keep every behavioural test in
`tests/test_canon.py` (they then assert one implementation against the cases rather than three
against each other), and retire `ConsolidationIsStillOutstanding` with a note here.

---

## C-025 — seven entries I put in the real gate log, and why no test could have caught them

**Raised by:** Claude Code, 2026-12-19, after writing the entries. Nobody asked for this change;
I found the contamination myself while verifying that `/api/gate-log` still reported honestly.

### What happened

Reconciling `README.md` with the implementation (commit `434fe512`) meant running the gate
walkthrough the README prints, to check that the commands and exit codes it claims are the ones
you get. `demo-integration` no longer produces a grounded action, so the walkthrough was moved to
`dev-stale-cache-01-live-06`. Choosing between them, and then verifying the replacement twice,
ran `gate evidence`, `gate show` and `gate approve` against the project's real evidence tree.

`gate show` and `gate approve` append to `evidence/approvals/gate-log.jsonl`. They are supposed
to: that is the whole point of the log. So **seven entries arrived in it on 2026-12-19 between
19:21:41Z and 19:22:07Z** — three `show`, four `refused` — driven by a tool, not by a person
standing at the gate.

| at | run | event | reason |
|---|---|---|---|
| 19:21:41Z | `demo-integration` | refused | `action_not_grounded` |
| 19:21:41Z | `dev-stale-cache-01-live-06` | show | — |
| 19:21:54Z | `dev-stale-cache-01-live-06` | refused | `approval_spent` |
| 19:21:54Z | `dev-stale-cache-01-live-06` | refused | `not_a_tty` |
| 19:22:06Z | `dev-stale-cache-01-live-06` | show | — |
| 19:22:07Z | `dev-stale-cache-01-live-06` | refused | `approval_spent` |
| 19:22:07Z | `dev-stale-cache-01-live-06` | refused | `not_a_tty` |

**No approval was created, and none could have been.** `agent/gate.py` refuses with `not_a_tty`
when stdin is not a terminal, which is why two of the four refusals carry that reason. Entry 21,
granted by Ashwin at an interactive terminal on 2026-12-17, is still the only `approve` the log
has ever held.

### Why this is not C-012 happening again

C-012 was the same shape — a non-person writing to the real log — and the fix there was
`annotate_gate_log()`, which flags an entry whose timestamp goes *backwards* relative to the one
before it. A fixed-clock test stamps `2026-12-14T18:31:00Z` into a file whose last entry is
`2026-12-17`, and that is a property of the data, so code can find it with no outside knowledge.

**These seven have none of that.** They were written in real time, in order, by the same binary a
person uses, from the same working tree. Nothing in the bytes distinguishes them from a person
running the same three commands. Before this change `/api/gate-log` reported `total_genuine 26`,
and 26 was wrong — it counted me as a reviewer.

The honest conclusion is the uncomfortable one: **the gate log cannot tell who drove it.** It
records what was asked of the gate and what the gate answered. It does not record a human. The
only entry in it whose humanity is established by the mechanism rather than by assertion is the
single `approve`, because the tty check gates that one path and nothing else.

### The change

`agent/gate.py` is inside `freeze-1-2026-12-18`, so it cannot be taught to record an actor without
changing the fingerprint every report in the packet shares. The annotation therefore lives in
data, beside the log, where it can be read and disputed:

`evidence/approvals/gate-log-provenance.json` lists the seven entries by `at` + `run_id` +
`event`, each with `why_listed` in plain words, plus `_what`, `_why`, `_rule` and a
`_not_listed_and_why` that states what is *not* claimed about entries 1–23.

`api/provenance.py` reads it and marks a matching entry `_annotation.kind = "tool_written"`,
pointing here. `api/reader.py` reports the two kinds separately. After the change:

| | before | after |
|---|---|---|
| `total_genuine` | 26 | 19 |
| `flagged` | 4 | 11 |
| `refusals_genuine` | 13 | 6 |
| `refusals_flagged` | 4 | 8 |

Nothing was deleted. All 30 entries are still on disk, still in `counts_all`, still rendered in
the console with their annotation visible.

**Rejected alternative: delete the seven entries.** The log is append-only; a log that gets tidied
when its contents are inconvenient is worth nothing. This was already settled in C-012 and the
answer has not changed because the entries are mine.

**Rejected alternative: leave them counted as genuine.** Seven of twenty-six gate events in the
packet's headline number would then be a tool exercising a README, presented as human review of
proposals. The project's single claim is that a person approves the specific thing in front of
them. Inflating the count of people at the gate attacks exactly that claim.

**Rejected alternative: infer tool-written entries in code, from a heuristic.** Entries clustered
within seconds, or `show` with no `approve` after it, would catch these seven and would also catch
a reviewer who looked at a proposal and declined — which is the behaviour the gate exists to make
possible. A heuristic that fires on correct human conduct is worse than a hand-written list that
says who wrote what.

**Rejected alternative: re-point the evidence tree at a scratch copy and rerun.** It would have
prevented this, and it is what should have happened. It does not undo the seven entries, which
exist. It is now the rule for everything after them — see below.

### The rule from here on, and what enforces it

Ashwin, 2026-12-19, ruling on this finding:

> "Preserve them with their provenance annotations. All future automated walkthroughs must operate
> on isolated temporary copies of the evidence tree. Do not allow automated verification to modify
> the submission's original audit history again."

A rule written in a document is not enforcement, and the seven entries are what a documented
convention is worth. Two things were added, neither of them frozen:

**`scripts/gate_sandbox.py`** — how automated verification runs the gate from now on. It exploits
the same fact that made the contamination possible. `PROJECT_ROOT` is
`dirname(dirname(abspath(agent/gate.py)))`, so a temporary directory holding a *symlink* to
`agent/` and a real writable copy of `evidence/runs/<run_id>` and `evidence/approvals/` makes
`PROJECT_ROOT` resolve to the temporary directory. The gate behaves normally and logs normally,
into the copy. The code is symlinked rather than copied deliberately: a copy could drift from the
frozen original, and then the sandbox would be verifying something other than what ships. It
exits with the gate's own CONTRACT 3.5 code, so it is a drop-in wherever a script checked exit
codes — and with `5`, outside the contract's range, if the real log changed anyway, which it
checks by sha256 on the way out. One run costs 59 ms.

**`tests/test_gate_log_integrity.py`** — nine tests, three groups.
`TheCommittedLogIsUnchanged` pins the entry count, the sha256 of the whole log, and separately the
sha256 of entries 1–23, the prefix that predates this finding. The prefix hash is not a constant
to update: append-only means a new entry lands at the end and leaves it alone, so if it moves,
something rewrote history. `TheProvenanceFileIsHonest` asserts every entry the annotation excuses
is really in the log, that each one says why in plain words, that **no `approve` is ever excused**,
and that the log still holds exactly one. `TheSandboxWritesNowhereReal` runs the real script
against the real gate and asserts the real log is byte-identical afterwards — the enforcement is
tested rather than trusted — and a second test checks a sandboxed refusal still refuses, so the
sandbox cannot make the README's exit-code table pass by swallowing codes.

The tripwire can be silenced by editing a constant, and that is fine. What it buys is that
silencing becomes a deliberate line in a diff that a reviewer sees, instead of seven entries
nobody noticed for a day. Its failure message says what to do in both cases: if a person really
did grant or get refused an approval at a terminal, update the constants and say who and when; if
a script did it, do **not** delete the entries, annotate them and switch the script to the sandbox.

A person reviewing a real proposal should still run the real `python3 -m agent.gate` against the
real tree. That is what the log is for. The rule is narrow and it is about verification.

### What this costs the packet

The gate-log count is no longer a count of human reviews; it is a count of gate events, 19 of
which have no evidence against them of being tool-driven. That is weaker than what the README said
yesterday, and it is what the data supports. `packet/gates.md` and `README.md` both now carry the
figure with that caveat.

---

## C-026 — four baseline diagnoses that no tool reported as outstanding

**Raised by:** Ashwin, 2026-12-19, reading `results/held-out-B-corrected.json` by hand while I was
preparing to declare the scoring passes complete.

> "Before closing the diagnosis pass, I found a discrepancy. `results/held-out-B-corrected.json`
> reports four unscored baseline diagnoses […] Appendix A requires both arms to be scored under
> the same rules. Please investigate why these were excluded from the scoring workflow."

He was right, and his guess at the cause was right as far as it went. The investigation found
that it was the smaller of two holes.

### The four

| run | agent's diagnosis | needs |
|---|---|---|
| `bad-config-deploy-03-baseline-b` | "order lookup returned no rows for a known order" | a verdict |
| `queue-backlog-02-baseline-b` | "worker experienced multiple rebalances due to consumer not rejoining within max.poll.interval.ms" | a verdict |
| `slow-query-02-baseline-b` | "redis latency issues and slow database queries" | a verdict |
| `slow-query-03-baseline-b` | "process still waiting for ShareLock on transaction" | a verdict |

All four are `answerable: true`, none abstained, each produced a confident diagnosis. Under
CONTRACT §5 and Appendix A they are judged by the same rule as the agent arm. Nothing about them
was unusual. They were simply never put in front of a person.

### Why they were missed — three separate failures, in order

**1. The label files were never emitted, because of the command I ran.** `eval/harness.py`'s
`--emit-labels` does cover both arms — `emit_label_templates(agent_runs + baseline_runs, …)`. But
`--baseline` *defaults* to `results/baseline`, which is the **development** baseline directory.
The held-out baselines are in `results/heldout-2` (A) and `results/heldout-2-B` (B). I ran:

```
python3 eval/harness.py --runs evidence/runs --emit-labels <dir>
```

with no `--baseline`, so the harness loaded the eleven dev baselines, found they already had label
files, skipped every one of them, and wrote fourteen agent templates. It reported exactly what it
did. I did not read the arm column. **This is my error, not the harness's** — the harness is
inside the freeze and is not being blamed for a flag I failed to pass.

**2. `scripts/scoring_progress.py` could not see a missing label file.** This is the one that
matters, because this script's entire job is to say what is left to score. `collect()` walked
`eval/labels/*.json` and nothing else. A run with no label file was not reported as outstanding —
it was not reported *at all*. `eval/RUN-MANIFEST.json` had declared all 83 runs the whole time.
The script never asked it. So the tool whose job was to catch this was structurally incapable of
catching it: it could only report on work that had already been started.

**3. `abstained()` searched two of the four results directories.** Ashwin's hypothesis. It looked
in `results/baseline` and `results/baseline-B` — the development folders — so for every held-out
baseline run it found nothing and fell through to `False`. On its own this would have made a
genuine abstention look like outstanding work, which is the safe direction; it is listed third
because it was real but was not what hid the four.

**4. `scripts/scoring_progress.py` had no test file.** None. That is how two defects lived in a
reporting script nobody doubted.

### The fix

`eval/harness.py` is frozen and is not touched. `scripts/scoring_progress.py` is not frozen:

- `collect()` now walks `eval/RUN-MANIFEST.json` first and emits a row with `missing_label: True`
  for every declared run with no label file. `needs_a_verdict()` counts those as outstanding
  unless the scenario is `answerable: false` or the run abstained — both of which are decided in
  code and need nothing from a person. **"We have not looked at it" must never report the same as
  "there is nothing to do."**
- `abstained()` now walks every immediate subdirectory of `results/` in sorted order instead of
  naming two. A hard-coded list going stale is precisely the defect; a longer hard-coded list is
  not the repair.
- `tests/test_scoring_progress.py`, 9 tests. Reverting either fix fails five of them, checked.
  The ninth runs against the real tree and asserts every manifest entry has a label file, so the
  gap cannot reopen quietly; its failure message names the `--baseline` flag that caused it.

The fourteen missing templates were then emitted with the correct `--baseline` for each
experiment and copied in with `cp -n`, which cannot overwrite a human's work. Regenerating
held-out B against them changed **no** baseline outcome: `exhausted-connection-pool-03` and
`gc-pause-02` stayed `incorrect` by D4, `stale-cache-03` stayed `abstained_correct`, and the four
stayed `unscored`. A label file with a null verdict cannot flip anything the harness decides in
code, which is what makes adding them safe.

### What this does not change, and one thing it exposes

The eleven held-out claim-support labels are untouched; claims are a separate pass and both
baselines produced zero claims. The five agent diagnosis verdicts recorded earlier today stand.

It did surface something worth stating plainly: **every one of the eighteen experiment A baseline
runs produced no parseable diagnosis at all** — `parse_failure` in code, 11 dev and 7 held-out,
from the truncation already described in `eval/RUN-POLICY.md`. So experiment A has no baseline
diagnosis accuracy to compare the agent against, in either split. That is not a scoring gap and
there is no human work hiding behind it, but any sentence of the form "the agent beat the
baseline in experiment A" is unsupported, and the packet must not contain one.

**Rejected alternative: score the four myself and move on.** The second and third numbers come
from a person; that is the project's claim. Scoring them would have made the number look complete
and made the claim false.

**Rejected alternative: fix the script without the tests.** The script was wrong for days and
looked right. An uncovered reporting tool is indistinguishable from a correct one until someone
reads the underlying data by hand, which is what happened here, and the reader should not have had
to be the person whose work the tool was supposed to be tracking.

---

## C-027 — a third version of every report, and the two defects caught building it

**Raised by:** Ashwin, 2026-12-19, closing the diagnosis pass.

> "Generate fresh reports from the preserved execution evidence and current labels using the
> frozen scoring logic, then apply C-023 corrections to those reports. Do not execute the model
> again. Preserve the original frozen reports and their corrected companions separately."

### Why the order is forced

Ashwin had already checked `eval/report_correction.py` and noticed it states that no label is
read, written or changed. That is accurate — the `label` in its source is a *group* label, a
string naming an arm container, not a human label file. So the correction pass can never inject a
verdict. Human labels enter only through `eval/harness.py`, which is the one thing that reads
`eval/labels/`, and the correction must come after it or the fresh report would carry the two
C-023 defects the corrected companions exist to remove.

`scripts/make_scored_reports.py` does exactly that, per report: frozen harness over the preserved
run records and baseline records plus the current labels, then `report_correction.py`, then write
`results/<name>-scored.json`. **No model is called.** The agent's answers are fixed history; only
the human judgment of them is new.

Three versions now sit side by side and are never merged. The frozen originals still report what
was unscored on 2026-12-18. That is not a stale number — it is the record of what was known
before anybody had judged anything, and `tests/test_scored_reports.py` fails if one ever reads
zero. The script hashes all eight preserved files before and after and refuses to finish if any
moved.

### Two defects, neither visible in the script's own output

**1. `report_correction.py` does not correct in place.** `corrected_path()` appends `-corrected`
to the name it is given and writes a sibling. The first build read back the path it had *passed
in* — the uncorrected harness output — and exited 0. The scored reports carried
`live_model_calls` of 108 where the corrected companions said 42, and carried **no `correction`
block at all**. Found by diffing the three versions' model counts, not by any check. The script
now reads the sibling, fails if it is absent, and fails if the result has no `correction` block.

**2. The harness echoes `--labels` into every `decided_by`.** Passing an absolute path put
`/Users/<name>/…` — the operator's home directory and their name — into a committed report, where
the corrected companions say `eval/labels/…`. **`scripts/privacy_check.py` would not have caught
it:** `results/` is an accepted-by-policy location exempt from the home-path scan under C-017.3,
and it duly reported CLEAN with the leak present. Fixed by passing relative paths with
`cwd=ROOT`, plus a guard in the script that refuses to write a report containing the project root
or the home directory.

`tests/test_scored_reports.py`, 10 tests, pins both defects and the preservation property.

**Rejected alternative: correct the frozen report a second time instead of regenerating.**
`report_correction.py` reads no labels, so this cannot work — it would produce a report with the
right model counts and the old `unscored` verdicts.

**Rejected alternative: overwrite the corrected companions.** Then the only record of what the
numbers were before the human passes would be a git history nobody reads beside the file.

**Rejected alternative: re-run the evaluation now that the labels exist.** It would change the
agent's answers, which are the thing being measured, two days before the deadline, and every
number in the packet would become uncomparable with every document describing it.

### What the finished numbers say

Reported in full in [eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md). The short version, because
a contract-changes entry that only described machinery would be hiding behind it: citation
validity is 35 of 35, claim support is 2 of 11 on held-out, diagnosis accuracy is **0 of 14** on
held-out, and in experiment B — the only experiment whose baseline survived truncation — **the
baseline scored 1 correct against the agent's 0, on both splits**. The reporting machinery works.
The thing it measured did not.

---

## C-028 — Java integration tests for the service, and the recording's carrier file

**Raised by:** Ashwin, 2026-12-19, in a nine-item review of commit `120382ba`.

> "Add meaningful Java integration regression tests for the three live service defects previously
> discovered, if this can be done without changing frozen evaluation logic. Source-text assertions
> alone are insufficient."
>
> "docs/PACKAGING.md uses git archive, which excludes the recording. The assignment requests the
> recording AND a link, filename and SHA-256 while keeping MP4s out of GitHub. Correct the Canvas
> packaging procedure accordingly."

### 1. The service gets a test harness

CONTRACT §0.2 restricts `agent/`, `eval/`, `api/`, `tests/` and `scripts/` to the Python standard
library and explicitly exempts the service: *"The demo service is separate and may use its own
stack."* Two test-scoped Maven dependencies were therefore added to `service/pom.xml` —
`org.testcontainers:junit-jupiter` and `org.testcontainers:postgresql`, both at the version the
Spring Boot parent manages. Nothing was added to the runtime classpath and no Python changed.

`service/src/test/java/edu/neu/tracecase/service/LiveDefectRegressionTest.java` boots the real
application against `postgres:16-alpine` and `redis:7-alpine` — the images
`service/docker-compose.yml` already names — and asserts the behaviour behind the three defects the
first live run found on 2026-12-19:

| Test | Without the fix |
|---|---|
| an idle worker writes no ERROR lines, and still drains the queue | two `QueryTimeoutException: Redis command timed out` lines in 8 idle seconds |
| 20 concurrent cold reads starve a pool of 1 | zero errors — the fault cannot fire |
| API and worker sharing a run folder write one `cache ttl` record | two records a reader cannot tell apart |

**All three were mutation-checked**: each fix was reverted in the main source in turn, only the
matching test went red, and all three were restored. `./mvnw test` reports `Tests run: 3,
Failures: 0, Errors: 0, Skipped: 0` in about 14 seconds.

**Nothing frozen was touched.** `service/` is not in `freeze-1-2026-12-18`,
`scripts/verify_freeze.py` still reports `UNCHANGED` over its 19 files, the evaluation does not
read `service/`, and the 18 scenarios in `faults/catalogue.json` are generated rather than recorded
from it. No evaluation number can move because of this change, and none did.

**Rejected alternative: keeping only `tests/test_service_live_defects.py`.** That file greps the
Java source for `POP_TIMEOUT = Duration.ofSeconds(2)` and friends. It would catch a careless edit
and it would not catch a correct-looking rewrite that reintroduces the behaviour — which is the
same objection this project raises against a citation that resolves but does not support the
claim. It was kept rather than replaced, because it runs with no Docker, no JVM and no network,
and because it pins the *configuration relationship* (`REDIS_TIMEOUT` must exceed
`PriceWorker.POP_TIMEOUT`) that a behavioural test can only observe at one pair of values.

**Rejected alternative: `@SpringBootTest` with mocks for Redis and Postgres.** Every one of the
three defects lives in the interaction with a real dependency — a client-side command timeout
racing a server-side blocking pop, a Hikari pool with one connection, and two processes writing
one file. A mock cannot produce any of them, and a test that passes against a mock here would be
the third accidentally-fabricated green signal this project has produced (premortem §5).

**One implementation detail worth recording,** because it cost an hour and will cost a grader the
same: docker-java 3.x, which Testcontainers 1.19.x pins, defaults to Docker Engine API **1.32**.
Docker 29's `MinAPIVersion` is 1.40, so it answers 1.32 with HTTP 400 and Testcontainers reports
*"Could not find a valid Docker environment"* on a machine where `docker info` works perfectly. The
test class sets `api.version=1.41` in a static block — before the `@EnabledIf` condition runs —
rather than requiring an environment variable the next person would have to know about.

The tests are **skipped, not failed, when no Docker daemon is present**, so a clean clone on a
machine without Docker still gets a green `./mvnw test`. A test that silently passes when it could
not run is audit finding F3 all over again; a test that is reported as skipped is not.

### 2. `docs/RECORDING.md`, and why `git archive` made it necessary

`docs/PACKAGING.md` stage 4 builds the Canvas ZIP with
`git archive --format=zip ... HEAD`, which reads **the commit**, not the working directory. Stage 1
step 5 said to put the recording's filename and SHA-256 "in `README.md` or `SIGNOFF.md`" — with no
ordering constraint, so a hash written after the ZIP was built would have been present in the
GitHub folder and **absent from the ZIP**. The assignment's GitHub-posting rubric scores exactly
that: *"the recording's link, filename, and checksum, and what you submit matches what is
posted"* (7 points).

Three things changed. `docs/RECORDING.md` is a committed stub with five blanks — filename, size,
SHA-256, duration, link — and it is the artifact that carries the recording into both the GitHub
folder and the ZIP, since the MP4 is in neither. Stage 1 now says to fill it in and commit it
**before** stage 3, and stage 4 greps it for the word `pending`. And `.gitignore` gained `*.mp4`
and `*.mov`, so a stray `git add -A` at 23:00 cannot put a 100 MB file into a submission the
assignment requires to be free of it.

**Rejected alternative: zipping the working directory instead of the commit.** It would make the
ordering problem disappear and it would also sweep in `service/target/`, `web/node_modules/`,
`__pycache__/` and every `.DS_Store` on the machine — and, worse, it would let the ZIP and the
posted commit differ in ways nobody could audit. `git archive` is the right tool; it just needed
its consequences written down.

**The five values are Ashwin's.** A plausible-looking SHA-256 would be a well-formed citation that
resolves to nothing, which is the failure this entire project is built to detect.
