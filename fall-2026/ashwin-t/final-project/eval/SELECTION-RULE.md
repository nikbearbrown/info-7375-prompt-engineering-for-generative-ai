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

## 4c. Measured a third time, 2026-12-17, from a script that is in the repository

*Measurement and write-up by Claude, under Ashwin's direction; the numbers come from
`scripts/ms1_coverage.py`, which anyone can re-run. The decisions this section defers — which
budget experiment B runs at, and whether the findings matter — are Ashwin's and are not made here.*

§4a and §4b were each produced by a measurement run once and thrown away. That is the thing this
project exists to object to, and it had happened twice in its own files. So the measurement now
lives at **`scripts/ms1_coverage.py`**, it calls `eval.baseline.select_subset` — the same function
both experiment-B arms call, not a second implementation of the rule — and every number below is
what it prints. Re-run it:

```
python3 scripts/ms1_coverage.py
python3 scripts/ms1_coverage.py --json evidence/context/ms1-coverage-corrected-ceiling.json
```

**Still no experiment-B run has happened.** The rule is untouched: same id, same tiers, same stride.

### First result: §4a and §4b both reproduce exactly

| section | budget measured at | section's figure | this script | agrees |
|---|---|---|---|---|
| §4a | 65,000 chars | 29.5% – 57.7% retention, 311/311 tier-1, 0 scenarios losing tier-1 | 29.5% – 57.7%, 311/311, 0 | yes |
| §4b | 5,460 chars | 1.4% – 4.5% retention, 119/311 tier-1, 7 scenarios losing tier-1 | 1.4% – 4.5%, 119/311, 7 | yes |

Both to the decimal, and §4b's list of the seven scenarios is reproduced name for name. Neither
section was wrong about what it measured.

### A number in the first re-measurement was wrong, and is withdrawn

Earlier on 2026-12-17 a re-measurement reported that §4b's band "does not reproduce" and gave
**3.0% – 8.8%** for the 5,460-character budget. That figure was wrong. It is the measurement at **10,154** characters —
the corrected budget, below — carrying the old budget's label. The version of
`evidence/context/ms1-coverage-corrected-ceiling.json` written at that time recorded the same
mislabelling under the key `8192-old-ceiling-4096`; that file has been regenerated by the script and
now reads 1.4 – 4.5 there.

It is recorded rather than quietly corrected because a wrong number that is fixed without a note is
indistinguishable, to a later reader, from a wrong number that was hidden. The specific failure was
comparing two measurements without checking that the budget labels matched, and then reporting the
difference as a defect in an earlier section. §5 of this file lists ways an adversary could make the
rule look better than it is; nothing there covered mislabelling a budget, which is how this got
through, so it belongs on that list.

### Second result: the budget-versus-`num_ctx` table in §4b is superseded

§4b's closing table was computed from a ceiling of `num_ctx / 2`. That is not the ceiling either arm
runs under. `agent.model.input_token_ceiling` returns `num_ctx - num_predict` — 7,168 at `num_ctx`
8192, not 4,096 — and the run configs on disk confirm it: every dev run in `evidence/runs/` records
`"input_token_ceiling": 7168`. The comment block at `agent/model.py:159` now says so in the code, at
some length, because the confusion "cost this project half its usable context".

So §4b measured the right thing at the wrong budget for 8192, and its forward-looking table
understates every row by roughly a factor of two. Corrected:

| `num_ctx` | input ceiling | prompt budget | **evidence budget MS-1 selects within** |
|---|---|---|---|
| 8,192 | 7,168 | 12,185 | **10,154** |
| 16,384 | 15,360 | 26,112 | 21,760 |
| 32,768 | 31,744 | 53,964 | **44,970** |
| 65,536 | 64,512 | 109,670 | 91,391 |
| 98,304 | 97,280 | 165,376 | 137,813 |

### What MS-1 keeps, at each of those budgets

| config | budget | retention by line | by log char | tier-1 kept | tier-2 kept | scenarios losing tier-1 |
|---|---|---|---|---|---|---|
| 5,460 (§4b's figure) | 5,460 | 1.4% – 4.5% | 2.1% – 4.6% | 119/311 | 224/1031 | 7 of 18 |
| 8,192 | 10,154 | 2.9% – 9.1% | 4.2% – 8.9% | 199/311 | 458/1031 | 3 of 18 |
| 16,384 | 21,760 | 7.6% – 19.8% | 9.9% – 20.2% | 270/311 | 845/1031 | 1 of 18 |
| **32,768** | **44,970** | **19.6% – 37.4%** | 19.6% – 38.9% | **311/311** | **1031/1031** | **0 of 18** |
| 65,536 | 91,391 | 37.5% – 57.7% | 37.7% – 59.2% | 311/311 | 1031/1031 | 0 of 18 |
| 98,304 | 137,813 | 52.6% – 100.0% | 52.0% – 100.0% | 311/311 | 1031/1031 | 0 of 18 |

Scenarios losing at least one `error` line: at 10,154 — `exhausted-connection-pool-02`,
`queue-backlog-01`, `stale-cache-02`; at 21,760 — `stale-cache-02` alone. The ten scenarios with no
`error` lines at all are unchanged at every budget and unchanged from §4a:
`bad-config-deploy-01`, `bad-config-deploy-03`, `gc-pause-01`, `gc-pause-02`, `queue-backlog-02`,
`queue-backlog-03`, `slow-query-01`, `slow-query-02`, `stale-cache-01`, `stale-cache-03`.

### Retention is three numbers, and §4b's unreproducibility scare came from not saying which

The script reports all three and names each, which is the fix:

- **by line** — kept log *lines* / total log lines. This is what §4a and §4b reported.
- **by log char** — kept log *characters* / total log characters.
- **by bundle char** — kept characters / every character in the bundle, traces and `deploys.json`
  included. This is the denominator the budget is actually spent against, and it is the only one of
  the three that answers "how much of the evidence did the model get".

They are not interchangeable: at 10,154 the by-line and by-log-char bands differ by three points at
the bottom of the range, because MS-1 promotes `error` lines and error lines are longer than
average. Any future section of this file that says "retention" without one of those three words is
to be treated as unspecified.

### What this does to §4b's conclusion — it survives, with one part reversed

**§4b's reading of experiment B at the shipping configuration still holds.** At `num_ctx` 8192 the
real budget is 10,154 rather than 5,460, which moves retention from "about three percent" to "about
six", and tier-1 losses from seven scenarios to three. That is better and it is not enough. Both
arms would still be diagnosing from roughly one log line in sixteen, three scenarios would still be
missing error-level evidence they need, and the ten scenarios with no error lines still get a
uniform stride sample of undifferentiated `info`. `stale-cache-01` remains the sharpest case: its
decisive line is an ordinary `cache hit` with a stale `written_at`, nothing promotes it, and whether
it survives is stride arithmetic. **At 8192, B remains a weak test, and an absolute score from it
would be mostly a fact about the sampling.**

**One part of §4b reverses.** It said recovering §4a's coverage "needs a context window twelve times
the current one … nowhere near practical on this machine". With the corrected ceiling, `num_ctx`
32,768 — four times, not twelve — keeps **every** tier-1 line in all eighteen scenarios and **every**
tier-2 line as well, at 19.6% – 37.4% overall retention. Whether that is practical is a runtime and
memory question rather than an arithmetic one, and it is being measured rather than asserted.

### Why tier-2 matters here more than it did when §4b was written

The supervisor's gate review of `dev-stale-cache-01-live-06`, recorded 2026-12-17 in
`evidence/approvals/`, observes that the agent "missed all 39 warning-level records". That is an
experiment-A finding about the agent's own reading, not about MS-1. But it makes the tier-2 column
above worth stating plainly, because the same weakness compounds in B: at 5,460 MS-1 keeps 22% of
`warn` lines, at 10,154 it keeps 44%, and only at 32,768 does it keep all of them. A B result at
8192 would be scoring an agent that under-uses warnings on a subset that has already discarded over
half of them, and the two effects are not separable after the fact.

### The `num_ctx` pilot — seven runs, and a conclusion that had to be reversed once

The supervisor's condition was explicit: *32768 for both arms if a development pilot confirms the
runtime and memory requirements are practical.* So it was piloted rather than assumed. All seven runs
are development scenarios; no held-out scenario was touched. `num_ctx` is set through
`TRACECASE_OLLAMA_NUM_CTX`, which `agent/model.py` already honours (argument, then environment, then
default) — no code was changed to run this.

| # | scenario | `num_ctx` | per-call cap | wall | steps | model errors | stop |
|---|---|---|---|---|---|---|---|
| 1 | stale-cache-02 | 32,768 | 240 s | **1,609 s** | 4 | **3 timeouts** | `time_budget` |
| 2 | stale-cache-02 | 16,384 | 240 s | 216 s | 6 | 0 | `supported` |
| 3 | stale-cache-02 | 32,768 | 1,200 s | 213 s | 6 | 0 | `supported` |
| 4 | stale-cache-02 | 32,768 | 240 s | **43 s** | 6 | 0 | `supported` |
| 5 | queue-backlog-01 | 32,768 | 240 s | 209 s | 6 | 0 | `insufficient_evidence` |
| 6 | queue-backlog-01 | 16,384 | 240 s | 215 s | 6 | 0 | `insufficient_evidence` |
| 7 | stale-cache-02 | 32,768 | 240 s | 208 s | 6 | 0 | `supported` |

Peak resident memory for the ollama process: **6.1 GB at 16,384 and 6.5 GB at 32,768**, measured by
sampling `ps` and `/api/ps` across runs 1–2. Memory is not the binding constraint at either size.

**Run 1 is the only failure, and it was reported wrongly before the re-measurement.** On the
strength of that one run, 32,768 was written up as impractical: every call after the first had
exceeded the 240-second deadline, and the obvious story — a bigger context window costs more per
token — fitted. It is not what happened. Runs 3, 4, 5 and 7 put the same prompts through the same model at the same
`num_ctx` in 43 to 213 seconds.

**Context size is not the cost.** Compare runs 5 and 6: the same scenario at 32,768 and at 16,384
costs 209 s and 215 s. Compare 3 and 2: 213 s and 216 s. Doubling the window changes nothing
measurable, because what the model pays for is the prompt it is actually given, and MS-1's budget
governs that independently. The §4b assumption that a larger window is proportionally more expensive
is not supported by any of these seven runs.

**Run 4's 43 seconds is prompt-cache reuse, not speed.** It ran immediately after run 3, same
scenario, same seed, so llama.cpp still held the prompt prefix; runs 5 and 6 then evicted it and run 7 —
the same scenario at the same `num_ctx` again — was back to 208 s. Worth naming
because a benchmark that happens to run twice in a row reports the second number and calls it a
result.

**What run 1 actually was, stated as unresolved.** Three consecutive 240-second deadlines, and the
fourth call reported a latency of **1,078 seconds against a 240-second deadline** — the deadline
poller in `agent/model.py` is sound and checks both clocks, so a 4.5× overshoot means the main
thread was not being scheduled. The machine was also running the Vite dev server, the read-only API
adapter and a browser at the time. Severe CPU starvation is the leading hypothesis and it is not
established; runs 3, 4 and 7 did not reproduce it. **It is recorded as an unexplained
failure rather than explained away**, because the alternative is to keep the six results that
agree and discard the one that does not.

**Recommendation to the supervisor, with the decision still his.** The condition is met: 32,768 is
practical on this machine at roughly 3.5 minutes and 6.5 GB per scenario, which is about an hour per
arm over eighteen scenarios, and it costs no more than 16,384 while keeping **every tier-1 and
tier-2 log line in all eighteen bundles** (the table above). Two caveats go with it: raise
`--per-call-timeout` above 240 s, since run 1 shows the real distribution has a long tail; and
expect the wall-clock figures to vary by a factor of five depending on what else the machine is
doing, which is a reason to report model latency rather than wall time.

Raw measurements, including per-step telemetry: `evidence/context/num-ctx-pilot.json`.

### Still the supervisor's call

Which `num_ctx` experiment B runs at is not a tuning decision to be taken here — §5 exists to keep
that distinction checkable. The measurements above, and the pilot below, are the record of what was
known before any B result existed.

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
- **Compare two coverage figures measured at different budgets** and present the difference as a
  finding — about the rule, about an earlier section, or about anything else. This is not
  hypothetical: it happened on 2026-12-17 and §4c records it. A coverage percentage means nothing
  without the budget it was taken at, and the budget moved twice during development. *Defence:*
  `scripts/ms1_coverage.py` prints the budget beside every figure and writes it into the JSON; any
  percentage in this file that does not name both its budget and which of the three retention
  metrics it is should be treated as unverified.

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
