# Matched-evidence selection rule — experiment B

**Rule id:** `MS-1`
**Frozen:** 2026-12-16, **before any evaluation run of experiment B**, and committed on its own so
the repository timestamps it independently of any result.
**Implemented by:** `select_subset()` in `eval/baseline.py`. The prose here is normative; if the code
and this file disagree, this file is the rule and the code is a bug.

This file exists because a selection rule written *after* seeing which scenarios failed is not a
selection rule, it is a result. Committing it alone, before any run, is what makes it checkable.

---

## 1. Why there is a second experiment

**Experiment A — full bundle.** The baseline is given as much of the bundle as fits at a declared
context size; the agent reads selectively through tools. Per `docs/CONTRACT-CHANGES.md` **C-007**,
measured coverage at `num_ctx` 32768 is well under half the bundle. A compares *an agent that reads
selectively* against *a single prompt that cannot hold the evidence*. If the agent wins, much of the
reason is reach, not reasoning. That is worth measuring and must never be described as like-for-like.

**Experiment B — matched evidence.** Both arms receive **the same subset**, chosen to fit the
window. B removes the reach advantage so that what is left is closer to a difference in how the two
approaches use identical evidence.

**The two are reported separately and are never merged, averaged, or combined into one number.**
They answer different questions and a reader who sees only one of them has been misled.

---

## 2. What the rule may and may not look at

**May:** the bytes of the bundle — `logs/*.log`, `traces/*.json`, `deploys/deploys.json` — and the
declared character budget.

**May not, ever:** `faults/catalogue.json`, `true_cause`, `family`, `scenario_id`, the bundle's
folder name, `answerable`, `deliberate_failure`, the injector, any previous run's output, any label
file, or any result. The selector takes a bundle and a budget and nothing else; it is not passed the
scenario identity at all, so it cannot consult it even by accident.

It must also be **deterministic**: the same bundle and the same budget produce byte-identical
output, with no clock, no randomness, no set iteration order, and no filesystem ordering.

---

## 3. The rule

Given a bundle and a character budget `C`:

**Step 1 — deploy history, in full.** Include `deploys/deploys.json` entirely. It is small, bounded,
and it is the only *complete* list for the window; rubric rule R8 makes negative claims unsupportable
without it. If it alone exceeds `C`, include it anyway and record that the budget was exceeded.

**Step 2 — traces, up to 25% of what remains.** Take trace files in ascending filename order. Include
each whole file while it fits in the trace sub-budget; skip a file that does not fit and continue to
the next (do not truncate a trace: half a span tree is misleading in a way half a log is not). 25% is
a judgement made before seeing any result, not a tuned value.

**Step 3 — logs, with the remainder.** For each line, read `level` from the JSON object on that line;
a line that does not parse, or that has no `level`, is treated as `info`.

- **Tier 1** — `error`, `fatal`, `critical`
- **Tier 2** — `warn`, `warning`
- **Tier 3** — everything else

Fill in tier order. Within Tier 1 and Tier 2 take lines in `(filename ascending, line number
ascending)` order until the budget is spent. With whatever is left, sample Tier 3 by **uniform
stride**: `stride = ceil(remaining_lines / remaining_slots)`, keeping every `stride`-th line in
original order.

**Step 4 — emit in original order.** Selected log lines are written back to their own files in
original order, each keeping its **original 1-based line number**, so every locator a claim might
cite still resolves against the original bundle. Gaps are marked with an explicit
`... N lines omitted by MS-1 ...` marker so neither arm can mistake a sampled file for a complete one.

**Step 5 — write a subset manifest.** `subset.json` records the rule id, the budget, and exactly
which files and line numbers were kept, with a sha256 over the emitted bytes. Both arms are pointed
at the same materialised subset directory, so "the same evidence" is a verifiable claim about bytes
rather than an assurance.

Ties are broken by `(filename, line number)` ascending throughout. No other ordering is used.

---

## 4. What this rule will systematically miss

Stated now, before any run, because these are properties of the rule and not excuses to be offered
afterwards.

1. **Faults with no severity signature.** The decisive line for a stale-cache fault is a perfectly
   ordinary `info` `cache hit` whose `written_at` is old. It is in Tier 3, and the stride may skip it
   outright. For scenarios like this, **experiment B may remove the answer from the evidence
   entirely** — both arms will then fail for a reason that has nothing to do with reasoning. This is
   a real and expected property. Such scenarios must be identified from the subset manifest and
   reported separately, never averaged in silently.

2. **Rates and volumes.** Stride sampling turns "480 timeouts in 30 seconds" into "4 timeouts". Any
   claim that depends on a count becomes unsupportable, and rubric R7 will correctly mark it
   `unsupported` — which will *look* like a reasoning failure when it is a sampling artifact.

3. **Adjacency.** Two causally linked lines that sit next to each other can be separated by the
   stride, destroying exactly the link rubric R4 requires for a causal claim.

4. **Whole traces dropped.** A trace that does not fit is skipped entirely, so a scenario whose
   answer lives in a long span tree can lose it completely while short, irrelevant traces survive.

5. **Severity correlation — the big one.** Injected faults usually emit `error` lines, so Tier 1
   priority tends to hand over decisive evidence. This inflates **absolute** scores for both arms.
   B is a *comparison between arms on identical evidence*; it is not a measure of absolute task
   difficulty, and no absolute number from B may be quoted as "how well the agent does".

6. **B removes the agent's main advantage by design.** Selective reading is what the agent is for. In
   B the rule does the selecting for both arms, so a narrow result in B is not evidence that the
   agent's loop is worthless — it is the expected consequence of taking its job away.

---

## 4a. What the rule actually does to this catalogue — measured before any run

Measured 2026-12-16, **before any experiment-B evaluation**, at a 65,000-character budget. This
consults only the bundles and the rule; no ground truth, no labels, no results. It is recorded here
rather than in a result file because it is a property of the rule, and because publishing it before
the run is what stops it being quoted selectively afterwards. **The rule was not changed in
response to it.**

| | |
|---|---|
| Log lines retained | 29.5% – 57.7% per scenario |
| Tier-1 (`error`) lines dropped | none, in any of the 18 scenarios |
| Scenarios with **zero** tier-1 lines | **10 of 18** |

Those ten are every `stale-cache`, every `slow-query`, every `gc-pause`, two `queue-backlog` and two
`bad-config-deploy` scenario. The consequences are the opposite of what §4.5 feared, and worth
stating plainly:

- **The severity-correlation worry is smaller than expected for this catalogue.** In ten of eighteen
  scenarios there is no error line to promote, so Tier 1 cannot hand over the answer. Where tier-1
  lines do exist the budget is large enough to keep all of them, so no scenario is being *starved*
  of its loudest evidence either.
- **Blind-spot §4.1 is correspondingly larger.** In exactly those ten scenarios, selection reduces
  to uniform stride sampling over undifferentiated `info` lines. Whether the decisive line survives
  is a matter of stride arithmetic, not of relevance. `stale-cache-01` is the clearest case: the
  decisive line is an ordinary `cache hit` with an old `written_at` and nothing marks it out.

So for roughly half this catalogue, experiment B is a test of both arms against a *sampled* view of
the evidence in which the answer may simply be absent. That is a real property of a budget-bound
matched comparison and it is why §6 requires those scenarios to be identified from the manifests and
reported separately rather than averaged in.

The budget itself must be set from the supervisor's measured context behaviour for the model and
build actually in use. 65,000 characters is the figure these numbers were measured at; it is not a
recommendation, and the measured coverage above will move if the budget moves.

## 4b. Re-measured 2026-12-17, after the budget moved — still before any experiment-B run

§4a ended by saying the measured coverage would move if the budget moved. It moved, by a factor of
twelve, and the consequences are bad enough that they get their own section rather than an edit to
the old numbers. **No experiment-B run has happened.** The rule itself is untouched — same id, same
tiers, same stride, same code path — and the figures below were produced by the same measurement
against the same eighteen bundles.

**Why it moved.** C-010 tied both arms to one context ceiling derived from the model configuration
actually in use (`model.input_token_ceiling`). At `num_ctx` 8192 that is 4,096 input tokens, which
after the character budget and this file's 1.20× rendering overhead leaves **5,460 characters of
evidence**, not 65,000. The 65,000 figure was never a recommendation; it was the number the first
measurement happened to be taken at.

| | at 65,000 chars (§4a) | at 5,460 chars (now) |
|---|---|---|
| Log-line retention | 29.5% – 57.7% | **1.4% – 4.5%** |
| Tier-1 (`error`) lines kept | 311 of 311 | **119 of 311** |
| Scenarios losing at least one tier-1 line | 0 of 18 | **7 of 18** |
| Scenarios with zero tier-1 lines | 10 of 18 | 10 of 18 (unchanged) |

The seven scenarios that now lose error-level lines: `bad-config-deploy-02`,
`dependency-timeout-01`, `exhausted-connection-pool-01`, `exhausted-connection-pool-02`,
`exhausted-connection-pool-03`, `queue-backlog-01`, `stale-cache-02`.

### What this does to §4a's conclusions — both of them reverse

§4a concluded that the severity-correlation worry (§4.5) was *smaller* than feared, because the
budget was large enough to keep every tier-1 line. **That is no longer true.** Tier 1 is now doing
real selection work in eleven scenarios and dropping some of it in seven, so promotion by severity
is materially shaping what both arms see.

And the blind spot of §4.1 is now much larger than §4a estimated. At 1.4%–4.5% retention, experiment
B shows both arms roughly one log line in thirty. For the ten scenarios with no error lines at all,
that is a uniform stride sample of undifferentiated `info` lines at a stride of about twenty-five:
whether the decisive line survives is very nearly a coin toss on stride arithmetic. `stale-cache-01`
remains the clearest case — its decisive line is an ordinary `cache hit` with an old `written_at`,
and nothing marks it out for any tier.

### The honest reading, stated before the run rather than after it

**At this budget, experiment B is a weak test.** Both arms are given about three percent of the
evidence, matched, and asked to diagnose from it. A low score for either arm in B would be mostly
evidence about the sampling, not about the arm. A *difference* between the arms in B remains
meaningful — they see byte-identical evidence — but the absolute numbers do not support a claim
about whether either arm can diagnose these faults.

This is a property of running a 7B model at `num_ctx` 8192 on a laptop, and it is reported as such.
It is recorded here, before any B run, so that it cannot later be presented as a discovered nuance.

**Budget as a function of context window**, for whoever sets it:

| `num_ctx` | evidence characters MS-1 selects within |
|---|---|
| 8,192 | 5,460 |
| 16,384 | 10,922 |
| 32,768 | 21,845 |
| 98,304 | 65,535 — roughly the §4a figure |

Recovering §4a's coverage needs a context window twelve times the current one. That is within
qwen2.5:7b's declared limit and nowhere near practical on this machine's CPU within the time left.

**Open, for the supervisor.** Which budget experiment B runs at is his call, not a tuning decision to
be made here: §5 of this file exists precisely to make that distinction checkable. Whatever is chosen,
these measurements stand as the record of what was known before any B result existed.

---

## 5. How an adversary could make this look better than it is

Named so a reader can check whether any of it happened.

- **Tune after seeing results.** Adjust the tier definitions, the stride, or the 25% trace
  sub-budget until the decisive lines survive in the scenarios that were failing. *Defence:* this
  file is committed alone and before any run; the rule carries a version id; every run writes a
  subset manifest. A later change produces a different `MS-` id and different manifests, both
  visible in history. `MS-1` results and `MS-2` results may not be compared.
- **Set the budget so wide that nothing is actually dropped,** making B a relabelled A while keeping
  the "matched evidence" name. *Defence:* every subset manifest records the budget and the fraction
  of the bundle retained, and those travel with the result.
- **Promote lines by content.** Treat a `msg` substring ("timeout", "stale") as high severity.
  *Defence:* the rule reads the `level` field only and never inspects `msg`. A diff that makes the
  selector read message text is the signature of this attack.
- **Select per scenario.** Quietly special-case a bundle that is doing badly. *Defence:* the selector
  is never given the scenario identity, and the same code path runs for every bundle.
- **Report B's absolute numbers as A's,** or merge the two. *Defence:* separate result files, each
  stamped with its experiment and its freeze fingerprint.
- **Re-run B until a good sample appears.** *Defence:* the rule is deterministic — there is no sample
  to re-roll. Identical inputs give identical bytes.

---

## 6. What an honest B result looks like

- Both experiments reported side by side, never combined.
- For every scenario, the fraction of the bundle retained and whether the decisive evidence survived
  — the latter judged **after** scoring, by a person, and used to annotate the result rather than to
  adjust it.
- Scenarios where the subset cannot contain the answer are listed explicitly, with both arms' results
  on them shown separately from the rest.
- The three numbers stay separate in B exactly as in A, and `unscored` is still not a pass.

## 7. Changing this rule

A new id (`MS-2`), a new file section, and a statement of what changed and why — before the run that
uses it. Results produced under different rule ids are not comparable and may not appear in the same
table.
