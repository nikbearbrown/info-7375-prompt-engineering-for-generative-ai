# eval/ — running an evaluation and reading the output

This directory holds the evaluation side of TraceCase: the claim-support rubric, the harness that
reports the three numbers, the single-prompt baseline, and the human label files.

| File | What it is |
|---|---|
| `RUBRIC.md` | the claim-support rubric. Frozen `rubric-v1`, 2026-12-14, **before any run**. |
| `harness.py` | runs a scenario set, computes the numbers code may compute, reads the ones it may not. |
| `baseline.py` | the single-prompt baseline: same evidence, one prompt, no loop, no tools, no checker. |
| `labels/` | the human scoring pass. One file per run. See `labels/_HOW-TO-SCORE.md`. |
| `SELECTION-RULE.md` | rule `MS-1` for experiment B's matched subset. Frozen before any B run. |

Python 3 standard library only; tested on 3.9, 3.12 and 3.13. Everything runs offline.

---

## The one thing to understand first

**Three numbers, and they are never merged** (CONTRACT §5):

| # | Number | Who decides it | Where it comes from |
|---|---|---|---|
| 1 | **citation validity** | code | the checker's `citation_status`: does the cited locator still resolve to the same bytes |
| 2 | **claim support** | **a person** | `eval/labels/<run_id>.json`, scored against `RUBRIC.md`. The harness **reads** this. It never computes, infers, or defaults it. |
| 3 | **diagnosis accuracy** | ground truth | the run's diagnosis against the scenario's `true_cause` |

A high citation-validity number means the agent pointed at real, unchanged bytes. It says **nothing
about whether those bytes support what the agent said** — that is number 2, and only a person
decides it. An agent can cite perfectly and reason badly; `RUBRIC.md` Example 3 is exactly that case.
Keeping these apart is the point of the project, so the harness refuses to blur them: if nobody has
scored a claim, it is reported as `unscored`, which is **not a pass**.

---

## Running an evaluation

```bash
# 1. the agent's runs already exist under evidence/runs/<run_id>/   (another workstream)

# 2. the baseline arm: same evidence, one prompt
python3 eval/baseline.py --bundles-root faults/scenarios --out-dir results/baseline

# 3. generate a blank label file per run, then score them by hand
python3 eval/harness.py --emit-labels eval/labels
#    ... open eval/RUBRIC.md and each eval/labels/<run_id>.json and fill them in ...

# 4. report
python3 eval/harness.py --split held-out --out results/eval-held-out.json
```

Step 4 prints a text report and writes the JSON. Steps 3 and 4 can be repeated at any time; scoring
is additive, and `--emit-labels` **never overwrites a file that already exists**.

### harness.py options

| Option | Default | Meaning |
|---|---|---|
| `--catalogue` | `faults/catalogue.json` | the scenario set |
| `--runs` | `evidence/runs` | agent run folders |
| `--baseline` | `results/baseline` | baseline records; if the directory is absent the baseline arm is simply not reported |
| `--labels` | `eval/labels` | human label files |
| `--split` | `all` | `dev`, `held-out` or `all` |
| `--out` | `results/eval-<split>.json` | the JSON report |
| `--emit-labels DIR` | — | write blank label files and exit |
| `--no-checker` | off | do not call `agent.checker`; report runs with no stored status as unchecked |
| `--now` | — | timestamp to record (keeps the clock out of tests) |

Exit codes follow CONTRACT §3.5: **0** everything in the set has a run and is fully scored · **1**
the evaluation ran but is incomplete (a scenario has no run, or something is unscored) · **3** not
ready (no catalogue, or no scenarios in the split).

Exit 1 is the normal state until a human finishes a scoring pass. It is not a failure; it is the
harness refusing to call an unscored result a result.

### baseline.py options

`--bundle DIR` (one evidence folder) or `--bundles-root DIR` (all of them); `--scenario-id`,
`--adapter replay|anthropic`, `--out-dir`, `--max-chars`, `--now`.

The scenario a bundle belongs to is resolved in this order: `--scenario-id`, then a `manifest.json`
inside the bundle, then the folder's own name — but the folder name is only accepted when it is a
`scenario_id` the catalogue actually lists, so a run-id folder is never mistaken for a scenario.

If `agent/model.py` is missing, `baseline.py` exits **3** with a message and writes nothing. It never
invents a response.

---

## Reading the output

The text report has one block per arm, and within each block the three numbers appear in the fixed
order above, under their own headings, with the decider named in the heading. Then a fourth block,
`ALSO RECORDED`, carries refused actions, steps and budget hits.

### 1. Citation validity

```
   claims with citations checked : 12
   verified                      : 10
   mismatched                    : 1
   missing                       : 0
   claims citing nothing         : 1
   verified over all claims      : 10 of 12
   status came from              : agent.checker.verify()
```

The denominator is **every** claim, not just the ones that cited something. A claim that cites
nothing cannot have valid citations, and excluding it would reward making unsourced assertions.
`status came from` names the provenance of the verdict (see "Interpretations" below).

For an arm with no checker — the baseline — this section reads `UNCHECKED`. **Unchecked is not
valid.** Do not quote the baseline as having zero citation errors; it has no citation verdict at all.

### 2. Claim support

```
   status                        : partial
   claims total                  : 12
   supported                     : 5
   partial                       : 2
   unsupported                   : 3
   unscorable                    : 0
   UNSCORED (nobody has judged)  : 2
```

Every one of those numbers was typed by a person into `eval/labels/`. If you see `UNSCORED: 12`, the
scoring pass has not been done — the agent has not scored badly, it has not been scored. Nothing in
this repository will ever move a claim out of `unscored` except a human editing a label file.

### 3. Diagnosis

```
   correct                       : 3
   incorrect                     : 2
   abstained, answerable:false   : 1   <- these COUNT AS CORRECT
   abstained, answerable:true    : 1   <- these are NEVER correct
   unscored (no human verdict)   : 0
   no run for the scenario       : 0
```

Six separate counts. **There is deliberately no single headline percentage anywhere in the JSON or
the text report**, and none should be computed from them for a document without carrying the counts
alongside it.

"I don't know yet" counts as **correct only** on a scenario the catalogue marked `answerable: false`
before any tuning. An abstention on a scenario that *was* answerable is a real miss and is reported
on its own line; it is never folded into `correct`. The catalogue's split and `answerable` flags were
fixed before tuning and are not re-read in the agent's favour.

### Also recorded

Refused tool calls (with the names refused), runs that exited `refused` (exit code 2), steps used
total/min/max, and runs that hit a step or time budget.

---

## Two experiments, reported separately

| | Experiment A — full bundle | Experiment B — matched evidence |
|---|---|---|
| Baseline gets | as much of the bundle as fits at the declared context size | the subset rule `MS-1` selects |
| Agent gets | the whole bundle, read selectively through tools | **the same subset**, byte for byte |
| Compares | an agent that reads selectively vs a prompt that cannot hold the evidence | two approaches over identical evidence |
| Run with | `--experiment A` (default) | `--experiment B --budget-chars N --write-subset DIR` |

**They are never merged, averaged, or combined into one number.** A reader shown only one of them
has been misled. Experiment A is defined by `docs/CONTRACT-CHANGES.md` **C-007**, which also states
plainly what it does not measure: if the agent wins A, much of the reason is reach, not reasoning.

The selection rule for B is `eval/SELECTION-RULE.md`, committed on its own and before any B run. It
is deterministic and is never given the scenario identity, so it cannot consult the catalogue, the
true cause or the folder name. Read §4 and §4a of that file before quoting any B number: for ten of
the eighteen scenarios there is no `error` line at all, so selection falls back to blind stride
sampling and **the decisive evidence may simply be absent from the subset**. Those scenarios are
identified from the subset manifests and reported separately, never averaged in.

`--write-subset DIR` materialises the subset to disk with a `subset.json` manifest and a sha256, so
"both arms got the same evidence" is a checkable claim about bytes rather than an assurance.

## Structured output and parse failures

The baseline prompt asks for a single JSON object, `{"diagnosis": ..., "evidence": [...]}`. The
extractor accepts that, a fenced block, or an object embedded in prose, and **rejects everything
else**. There is no first-line fallback: a heading, a banner, a bare label, an empty string or a
non-string is a **parse failure**, recorded with the raw text preserved.

A parse failure is its own number, reported beside the others and never folded into any of them:

```
   parse failures (no answer)    : 2   <- never correct, NOT abstentions
```

It is not correct, not incorrect, and **not an abstention** — an abstention is a deliberate act by
the model, a parse failure is not. This exists because `=== ANALYSIS ===` was once scored as a
diagnosis by a first-line fallback.

## Measured versus estimated

Every figure says which it is, because the two are not the same kind of claim:

- **Measured** — `input_tokens_measured` (the provider's `prompt_eval_count`), `prompt_chars_measured`,
  `context_window_configured`, `wall_seconds`, `generation_seconds`.
- **Estimated** — `prompt_tokens_estimated` and `fraction_of_bundle_read_estimated`, both derived
  from a crude 4-characters-per-token heuristic that is **not a tokenizer**. They exist to raise the
  question of coverage and are never presented as token counts.

Context observations belong to **qwen2.5:7b under the Ollama build on the machine they were measured
on, on the dates measured**. Nothing here supports a claim about 7B models in general, and no
document may make one.

### Timing

`warm_up()` makes one throwaway call before any scenario is timed, so model-load cost is never
folded into a scenario's runtime; it is recorded separately with `purpose: "warm-up"` and is never
scored. Per call, `generation_seconds` is the provider's `eval_duration`, and everything else the
provider counted is reported as `load_and_prompt_eval_seconds` — model load **and** prompt
evaluation together, because the adapter does not expose `load_duration` separately. `load_seconds`
is therefore `null`: not zero, unknown. Isolating it would need the model owner to surface
`load_duration` and `prompt_eval_duration`.

## The baseline: what it does and does not show

`baseline.py` gives **the same model the same logs, the same traces and the same deploy history, in
one prompt**, with no loop, no tools and no checker. The single-call rule is enforced in code
(`SingleCall`), not promised in a comment.

**What the comparison shows:** the whole agent workflow — the loop, the tool allow-list, the evidence
discipline, the checker and the gate, together — against a single-prompt read of the same evidence.

**What it does not show:** which part of that workflow is doing the work. It does **not isolate the
loop alone.** The arms differ in several ways at once, so a gap between them cannot be attributed to
iteration, or to tool use, or to the checker, individually. No document may claim otherwise
(CONTRACT §5). Isolating a single component would need further arms that do not exist here.

The baseline is also scored with the **same** rubric, by the same person, in the same pass. It is not
handicapped and it is not flattered: it has no checker, so it has no citation validity, and that is
reported as `UNCHECKED` rather than as a good or a bad score.

---

## Running against a live model

### Strict mode — never silently replay

`agent/model.py` degrades to the replay adapter when a live one is unavailable. That is right for an
ordinary run and **wrong for an evaluation**: a live evaluation that quietly replays is fabricated
data. Both tools therefore have a strict mode where *the requested adapter is the adapter*.

```bash
python3 eval/baseline.py --bundles-root faults/scenarios --adapter ollama --strict \
    --model qwen2.5:7b --temperature 0 --seed 7 --context-length 8192 \
    --freeze-id held-out-freeze-1

python3 eval/harness.py --split held-out --require-adapter ollama --freeze-id held-out-freeze-1
```

`baseline.py --strict` aborts with **exit 4**, having written nothing, when the adapter that served
the call is not the one requested, when the adapter reports **zero live calls** (so no model
actually answered), or when the call fails. It also passes `strict=True` down to the adapter so the
refusal happens at the source as well.

`harness.py --require-adapter NAME` refuses to produce a report at all — **exit 4**, no file written
— unless every run in the set was actually served by `NAME` with at least one live call. It reads
`model_adapter`, which is always the adapter that *served* the call, never the one requested.

### What is recorded for every live call

Written to `evidence/model-calls/<run_id>.json`, beside the result rather than inside it:

| Field | |
|---|---|
| `adapter_requested` / `adapter_served` | what was asked for, and what actually answered |
| `model_name` / `model_version` | as the provider reports them |
| `parameters_requested` / `parameters_sent` / `parameters_effective` | what we wanted, what the adapter accepted, and what the provider says it used |
| `parameters_requested_but_not_applied` | parameters the adapter will not take — so a dropped seed never looks like an honoured one |
| `raw_response_text` | the response unmodified; the parsed diagnosis is derived from it, never a replacement for it |
| `runtime_seconds` / `provider_runtime_seconds` | our wall clock and the provider's own |
| `tokens` / `tokens_raw` | input and output counts when the provider gives them |
| `context` | prompt size against tokens actually read — see below |
| `tool_calls` | always `[]`; the baseline has no tools by construction |
| `failure` / `retries` | type, message and traceback. **A failed call is kept, never dropped** |
| `freeze`, `prompt_sha256`, `started_at` / `ended_at` | what it was run under, and when |

### Context truncation — check this before trusting any baseline number

A prompt longer than the model's context window is cut at the window **silently**. The call record
compares the prompt against the tokens the provider says it read, and both the record and stdout say
so when most of the evidence never arrived. A measured example, `stale-cache-01` on `qwen2.5:7b`:

```
prompt_chars 154913   estimated_prompt_tokens ~38728
input_tokens_reported 4098   context_window 8192   fraction_of_estimate_read 0.106
```

The baseline read about **a tenth** of the evidence. A baseline in that state has not been given
"the same evidence in one prompt" and must not be compared with the agent until the window is raised
or the prompt reduced. The token figure is a crude 4-characters-per-token estimate and is labelled as
one; it is only ever used to raise the question, never to adjust a number.

### Answer leakage

The prompt is searched, **before the call**, for the scenario id, its family, its `true_cause` and
the bundle's folder name. If any appears, `baseline.py` raises and exits 4 without sending anything:
a run on a leaking prompt measures nothing. Verified across all 18 catalogue scenarios — zero hits.
The space-separated form of a family ("slow query") is deliberately *not* a leak term: that is
ordinary log language and it occurs in real evidence by design.

### Which freeze a result was produced under

Ashwin's protocol is dev cases first, then freeze prompts, model configuration, scoring rules and
implementation, and only then the held-out set. Every report and every baseline record therefore
carries a `freeze` block: an optional `--freeze-id` label plus a **fingerprint computed from the
bytes of `eval/RUBRIC.md`, `eval/harness.py` and `eval/baseline.py`**. The fingerprint cannot be kept
accurate by remembering to pass a flag. If two result files disagree on it, they were not produced
by the same evaluation and their numbers are not comparable.

## Honest limits — read this before quoting any number

**The held-out set is small.** It currently holds **7** scenarios (the catalogue has 18 in total: 11
`dev`, 7 `held-out`). On 7 scenarios, **one case moves any rate by about 14.3 percentage points.**
The harness computes this figure for whatever set you actually ran and prints it as the first caveat
in both the text report and the JSON, so the limit travels with the result instead of living only
here.

Consequences, all of which are binding on any document that cites this harness:

1. **Report counts, not a percentage.** "3 correct, 2 incorrect, 1 correct abstention, 1 missed
   abstention, out of 7" is honest. "57% accurate" is not, on this sample.
2. **A difference of one or two cases between the arms is noise.** It is not evidence that the agent
   beats the baseline, and it is not evidence that it does not.
3. **Never merge the three numbers** into a composite score. They measure different things and two of
   them are not even decided by the same kind of judge.
4. **`unscored` is not a pass** and `unchecked` is not `valid`. Both appear in the output precisely so
   that an unfinished evaluation cannot be mistaken for a good one.
5. **5 scenarios carry `deliberate_failure: true`** and 3 carry `answerable: false`. The set is built
   to catch over-confidence, so a result on it is not a sample of ordinary incidents and should not
   be generalised to one.

The harness enforces what it can of this: no composite score is ever computed, the per-case
sensitivity is always printed, and anything nobody has judged is named as such.

---

## Interpretations

Points where the contract did not fully determine an implementation. Each is a reading, not a change
to the contract; if any is wrong, the fix belongs here and in `docs/CONTRACT-CHANGES.md`, not in a
silent edit.

1. **Where a run's claims and diagnosis live.** CONTRACT §2.5 fixes
   `evidence/runs/<run_id>/manifest.json` but not the filenames beside it. The harness reads claims
   from `claims.json`, else inlined in `proposal.json`, else the manifest; and the diagnosis from
   `proposal.json`, else `draft.json`, else the manifest. Finding none is reported, not fatal.

2. **Where `citation_status` comes from** (CONTRACT §2.2, §3.4; contract change **C-005**).
   `null` means **not yet checked** — it is not a verdict and is never read as one. For every claim
   carrying `null`, the harness runs the same pure function the gate uses,
   `agent.checker.verify()` (§3.3), and fills in that claim only. A status that *is* present is
   kept: it records what the checker concluded at the moment the gate ran, which is the moment an
   approval refers to. Provenance is reported as `status came from`: `claims on disk`,
   `agent.checker.verify()`, or both. If the checker is missing, raises, returns no verdict, or ever
   sets a `support_label`, its output is discarded and those claims are reported **unchecked**,
   never verified. `--no-checker` turns the fallback off, leaving them unchecked.

   The harness cannot tell a forged verdict from a real one, so a placeholder written by anything
   other than the checker is read at face value. That is why C-005 fixed the *loop* rather than
   making the harness distrust the disk. `tests/test_harness.py::TestLoopCheckerHarnessRoundTrip`
   pins loop, checker and harness to the same counts on a real run folder so the three cannot drift
   apart again.

3. **Who decides "the diagnosis matches `true_cause`".** Comparing two free-text sentences is a
   judgment, so a human writes `diagnosis_verdict` in the label file; absent, the outcome is
   `unscored`. **No fuzzy or keyword matching is used anywhere** — that would be a guess wearing a
   number's clothes. Two cases *are* decided in code because the catalogue already settles them:
   abstentions (split by `answerable`), and a confident answer on an `answerable: false` scenario,
   which is incorrect by definition (RUBRIC.md rule D4).

4. **What counts as an abstention.** `stop_reason: insufficient_evidence` in the manifest, or an
   explicit marker ("I don't know", "insufficient evidence", "unable to determine", …) in the
   one-sentence diagnosis. The **same rule is applied to both arms** so neither is advantaged, and the
   baseline prompt explicitly offers "I don't know yet" as an allowed answer. The rule is a string
   match and can misfire; a human can correct it per run with `abstained_override`, which is recorded.

5. **More than one run for a scenario.** The last `run_id` in sort order is used, and the fact is
   reported in `problems`.

6. **Claims that cite nothing.** Counted in their own `uncited` bucket and included in the citation
   denominator, so citing nothing can never raise the citation score.

7. **Where results are written.** `results/` (CONTRACT §7: artifacts live under `evidence/` or
   `results/`). The harness writes nothing into a run folder, so it cannot disturb the evidence it is
   measuring.

## Running the tests

```bash
python3 -m unittest tests.test_harness tests.test_baseline -q
```

151 tests, offline and deterministic: no network, no model call, no wall clock. The clock is injected
wherever a duration or a timestamp is recorded. Every fixture is built in a temporary directory, so
the tests never write the project's real `evidence/`, `results/` or `eval/labels/`; the round-trip
test copies a run folder before touching it.

The suite must also pass with deprecations treated as errors, which is how it stays working on an
interpreter newer than ours:

```bash
python3 -W error::DeprecationWarning -m unittest
```

Timestamps use `datetime.now(timezone.utc)`, never `utcnow()`, and render through `ISO_Z_FORMAT`
(`%Y-%m-%dT%H:%M:%SZ`). The fixed width is load-bearing: `agent/tools/read_deploys.py` and
`faults/generate.py` compare these strings lexicographically, which is only chronological when every
timestamp is the same length. `TestTimestampShape` pins the shape, the UTC conversion of an aware
non-UTC instant, and the absence of a deprecation warning. It mirrors
`tests/test_tools.py::TestTimestampShape`; the formatter is duplicated rather than imported so that
the evaluation does not fail to run whenever the agent package fails to import — if one changes,
change both.
