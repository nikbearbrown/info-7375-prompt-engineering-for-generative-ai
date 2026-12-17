# Arm parity — what is held equal between the two arms, and what is not

**Owner:** the evaluation side (`eval/harness.py`, `eval/baseline.py`).
**Companion documents:** `eval/SELECTION-RULE.md` (rule `MS-1`), `docs/CONTRACT-CHANGES.md`
C-007 and C-010, `eval/RUBRIC.md`.

The two arms are:

* **the agent arm** — `agent/loop.py`, a tool-using loop over several prompts;
* **the baseline arm** — `eval/baseline.py`, one prompt, no loop, no tools, no checker
  (CONTRACT §5).

This file exists because "we gave both arms the same evidence" is the kind of claim that is
easy to write and hard to check. Everything below is either **held equal by construction**
(one function, called by both) or **stated as a difference**. Nothing is held equal by
somebody remembering a number.

Every claim here has a command under it. If a command's output disagrees with the prose,
the prose is wrong.

---

## 0. Which comparison a number belongs to

There are two comparisons and they are never merged (`SELECTION-RULE.md` §1).

| | **Experiment A — full bundle** | **Experiment B — matched evidence** |
|---|---|---|
| What the baseline gets | as much of the bundle as fits, deliberately uncapped | the `MS-1` subset, capped at the shared prompt budget |
| What the agent gets | whatever its tools fetch, budgeted per prompt by `agent/context.py` | the same materialised `MS-1` subset directory |
| What it measures | the whole agent workflow against a single prompt that **cannot hold the evidence** | two ways of using **identical bytes** |
| Honest summary | not like-for-like; reach is part of the result | reach removed; the agent's main advantage is removed with it |

Every record this side writes carries `experiment` and, in experiment B, `selection_rule`.
A number quoted without saying which experiment it came from is not a result.

```
python3 -c "import json,glob,sys; [print(p, json.load(open(p)).get('experiment'), json.load(open(p)).get('selection_rule')) for p in sorted(glob.glob('results/baseline/*.json'))]"
```

---

## 1. Held equal by construction

### 1.1 The input-token ceiling

Both arms get their ceiling from **one function**, `agent.model.input_token_ceiling(config)`.
`eval/` does not keep a second copy of the arithmetic; `eval/harness.py::context_budget` is a
thin accessor that raises `ContextBudgetUnavailable` rather than compute a fallback.

* agent arm: `agent/loop.py` calls `model_module.input_token_ceiling(model_config)`.
* baseline arm: `eval/baseline.py::context_ceiling_tokens` →
  `harness.context_budget_for_num_ctx` → the same function.

Verify — this patches the ceiling and asserts **both** arms move:

```
python3 -m unittest tests.test_harness.TestBothArmsShareOneContextBudget -v
```

Verify the value in use:

```
python3 -c "import sys; sys.path.insert(0,'eval'); import harness; print(harness.context_budget_for_num_ctx(8192))"
```

At `num_ctx` 8192 that prints a ceiling of **4096 input tokens** and a prompt budget of
**6553 characters**. Ollama reads a prompt in full up to `num_ctx/2` input tokens and
silently caps there (C-007, corrected); the fraction lives in
`agent/model.py::INPUT_CEILING_FRACTION`.

### 1.2 The character budget and the density it assumes

`agent.model.prompt_char_budget(config)` — called by both arms **with no `safety` argument**,
so both take that function's own default. `eval/harness.py::CONTEXT_SAFETY_DEFAULT` is
deliberately `None` so that `eval/` cannot carry a competing default.

The budget assumes **2.0 characters per token**, which is denser than the **2.26** measured
across this project's prompts, and then keeps 80% of that. Budgeting at the measured mean
would put half of all prompts over the ceiling. Both numbers are recorded in every
`run-config.json` as `chars_per_token_assumed` and `chars_per_token_measured`.

> **Naming trap.** In `agent/model.py`, `safety` is the *fraction of the budget kept*
> (default `0.80`), not a margin removed. Passing `0.05` would mean a budget of five
> percent, not a five-percent haircut.

### 1.3 `num_ctx` itself

Both arms resolve it through `agent.model.ollama_config()`, so the same environment
(`TRACECASE_OLLAMA_NUM_CTX`) moves both. Each run records the resolved value.

```
python3 -c "
import json,glob
for p in sorted(glob.glob('evidence/runs/*/run-config.json'))+sorted(glob.glob('results/baseline/*.json')):
    o=json.load(open(p)); c=o.get('run_config',o)
    print(p, c.get('num_ctx'), c.get('input_token_ceiling'), c.get('prompt_char_budget'))"
```

Every line must show the same three numbers. A line that differs is a run that was not
under the same constraint as the others, whatever any document says.

### 1.4 The telemetry object

Both arms write the **same keys**, per model call:

`prompt_chars`, `prompt_char_budget`, `prompt_tokens`, `input_token_ceiling`, `truncated`,
`completion_tokens`, `latency_s`, `load_duration_s`, `prompt_eval_duration_s`,
`eval_duration_s`, `total_duration_s`, `served_by`, `call_deadline_s`, `evidence_total`,
`evidence_included_full`, `evidence_included_ref`, `evidence_omitted`,
`evidence_omitted_ids`, `evidence_duplicates_dropped`, `model_error`.

The agent writes one per step into `evidence/runs/<run_id>/steps.json`; the baseline writes
one per call into `model_calls[].telemetry` in `results/baseline/<run_id>.json`. The harness
aggregates them through **one** function, `harness.summarise_telemetry`, so neither arm can
be summarised by a different rule than the other.

```
python3 -m unittest tests.test_baseline.TestBaselineRecordsTheSameTelemetry -v
```

### 1.5 Truncation is decided the same way, and it is three-valued

`truncated` is `True`, `False`, or **`None` meaning nobody counted**. Both arms decide it
with `agent.model.was_truncated(prompt_tokens, config)`. A replayed run reports no token
count, so its honest answer is `None`.

The harness treats `None` as **not shown to be clean**, not as clean. A run is reportable as
a clean result only when every step recorded a token count and none reached the ceiling.

```
python3 -m unittest tests.test_harness.TestTruncationFlagsTheRun tests.test_harness.TestFlaggedRunsAreNeverAveragedIn -v
```

### 1.6 Abstention, scoring, and the three numbers

Both arms go through `harness.detect_abstention` and the same `evaluate_arm`. Claim support
is read from human label files for both and is never computed. `support_label` is never
written by code, in either arm.

---

## 2. Not equal — and why, stated rather than engineered away

### 2.1 The agent reads more evidence in total. This is the big one.

The agent sees evidence **incrementally, over several prompts**. Each prompt is under the
same ceiling as the baseline's one prompt, but across eight steps the agent can read far more
total evidence than one prompt can hold.

**This asymmetry is real, it is inherent to the comparison, and it is not a defect to be
fixed.** It is the thing experiment A measures. If the agent wins in experiment A, a large
part of the reason is reach, not reasoning, and no document may describe experiment A as
like-for-like (C-007; `SELECTION-RULE.md` §1).

Experiment B exists to remove exactly this advantage — and in doing so it removes the agent's
main reason to exist, which `SELECTION-RULE.md` §4.6 says plainly. **Neither experiment alone
is the answer. Both are reported, side by side, never averaged.**

To see the size of the asymmetry rather than argue about it:

```
python3 -c "
import json,glob
for p in sorted(glob.glob('evidence/runs/*/steps.json')):
    t=[s.get('telemetry') or {} for s in json.load(open(p))]
    t=[x for x in t if x]
    if t: print(p, 'steps', len(t), 'max evidence_total', max(x.get('evidence_total') or 0 for x in t))"
```

### 2.2 "One evidence record" means different things in the two arms

* Agent: an `EvidenceRecord` (CONTRACT §2.1), minted by a tool call and carrying an
  `evidence_id`.
* Baseline: one addressable unit of the bundle — a numbered log line, a trace file, the
  deploy file — identified as `logs/api.log:12`, `traces/t-0001.json`, `deploys/deploys.json`.

So `evidence_total` and `evidence_omitted` are **comparable in kind, not in unit**. Do not
subtract one arm's count from the other's. Use them within an arm, to see what that arm did
not get to read.

### 2.3 The two prompts have different fixed overheads, so the budget converts differently

The shared number is a budget for the **whole prompt**. Each arm then works out how much of
that is left for evidence, and they do it differently because their prompts differ:

* Agent: measures its own fixed text exactly — instructions, tool list, inventory, journal —
  and hands `budget − fixed` to `agent/context.py::plan`.
* Baseline: converts with a **measured 1.20× render overhead**
  (`eval/baseline.py::PROMPT_RENDER_OVERHEAD`) for line-number prefixes, file headers and
  section banners, because `MS-1`'s budget is denominated in *evidence characters read off
  disk*, not in rendered prompt characters.

The overhead factor is an estimate; the cap is not. In experiment B the finished prompt is
**also** hard-capped at `prompt_char_budget`, so an optimistic estimate surfaces as a
recorded truncation rather than as a silently over-long prompt.

### 2.4 The agent has a reference tier and a dedupe pass; the baseline has neither

`agent/context.py` quotes some records in full, names others in one line, and drops exact
duplicates (59 of 116 on the preserved run). The baseline quotes whatever fits, in bundle
order, and has no notion of a duplicate. So for the baseline arm
`evidence_included_ref` and `evidence_duplicates_dropped` are structurally `0` — that is a
fact about the arm, not a missing measurement.

### 2.5 Experiment A does not cap the baseline's prompt, on purpose

In experiment A the baseline is given the whole bundle and is **expected** to overrun the
ceiling. That overrun *is* C-007's finding. Capping it would delete the measurement. Those
runs come back from the harness flagged `TRUNCATED` and not reportable as clean results, and
that is the correct outcome, not a bug.

In experiment B the cap is applied (`run_config.budget_enforced_on_prompt: true`).

```
python3 -c "
import json,glob
for p in sorted(glob.glob('results/baseline/*.json')):
    o=json.load(open(p)); c=o.get('run_config') or {}
    print(p, o.get('experiment'), 'capped' if c.get('budget_enforced_on_prompt') else 'uncapped', c.get('any_step_truncated'))"
```

### 2.6 The baseline has no checker, so it has no citation validity

CONTRACT §5. Its citations are **unchecked**, which is not **valid**. The harness reports it
as unchecked and never as a pass.

### 2.7 Step budget

The agent runs up to 8 steps (C-010); the baseline is one prompt by construction. So
`step_budget` is `8` and `1`, and `time_budget_s`, `per_call_timeout_s`, `min_evidence` and
`max_tool_errors` are `null` in a baseline `run_config` — they have no meaning for a single
call. Null means "does not apply", not "zero".

### 2.8 `MS-1`'s budget value has moved; the rule has not

`SELECTION-RULE.md` §4a measured the catalogue at a **65,000**-character budget and said in
terms that this was "the figure these numbers were measured at; it is not a recommendation",
and that the budget must come from the measured context behaviour of the model actually in
use. It now does: `derive_budget_chars` returns `prompt_char_budget / 1.20`, which at
`num_ctx` 8192 is **5,460 evidence characters**.

**The rule `MS-1` is unchanged** — same tiers, same stride, same ordering, same code path,
same id. Only the budget it is given has changed, which §4a explicitly contemplates. The
retention figures in §4a were measured at 65,000 characters and **do not describe the current
budget**; every run writes its own `subset.json` with the budget it actually used, and those
manifests, not §4a, are what a result must be read against.

```
python3 -c "
import json,glob
for p in sorted(glob.glob('**/subset.json', recursive=True)):
    o=json.load(open(p)); print(p, o.get('selection_rule'), o.get('budget_chars'))"
```

---

## 3. How a reader checks the whole thing from the recorded files

In order. Each step either passes or names the file that disagrees.

```
# 1. the suite, including the parity and truncation regressions
python3 -m unittest
python3 scripts/verify_suite.py

# 2. the ceiling and budget currently in force, from agent/model.py
python3 -c "import sys; sys.path.insert(0,'eval'); import harness; print(harness.context_budget_for_num_ctx(8192))"

# 3. every run, both arms, under the same three numbers
python3 -c "
import json,glob
rows=[]
for p in sorted(glob.glob('evidence/runs/*/run-config.json')):
    c=json.load(open(p)); rows.append(('agent',p,c.get('num_ctx'),c.get('input_token_ceiling'),c.get('prompt_char_budget')))
for p in sorted(glob.glob('results/baseline/*.json')):
    c=(json.load(open(p)).get('run_config') or {}); rows.append(('baseline',p,c.get('num_ctx'),c.get('input_token_ceiling'),c.get('prompt_char_budget')))
for r in rows: print(*r)
print('DISTINCT CONFIGS:', {r[2:] for r in rows})"

# 4. the report, which flags any truncated run before it shows a number
python3 eval/harness.py --split all --experiment A --out results/eval-A.json

# 5. eval/ keeps no second copy of the ceiling arithmetic
grep -n "num_ctx.*// 2" eval/*.py   # must print nothing
grep -n "context_budget_for_num_ctx\|harness.context_budget" eval/baseline.py
```

Step 3's `DISTINCT CONFIGS` must be a set of size one. If it is not, the arms were not run
under the same constraint and no comparison between them is meaningful. An **empty** set
means no run has been recorded under the telemetry yet — not that the arms agree. Runs made
before `run-config.json` existed produce no line at all; the harness reports them as
"no telemetry recorded", which is unknown, not clean.

---

## 4. What this document does not establish

Stated now so it is not claimed later.

1. **It does not show the two arms are equally hard.** It shows they are under the same
   context constraint. Experiment A is deliberately unequal in reach (§2.1); experiment B is
   deliberately unequal in the other direction (§2.2 of `SELECTION-RULE.md` — it takes away
   the agent's job).
2. **It does not validate the 2.26 chars/token density** beyond this project's own prompts,
   this model (`qwen2.5:7b`) and this Ollama build. It is a measurement, not a fact about
   tokenizers.
3. **It does not cover prompt wording.** The two arms ask different questions in different
   words, because one is a tool loop and one is not. Nothing here makes the prompts
   equivalent and nothing should claim they are.
4. **It cannot certify a run nobody measured.** A replayed or offline run reports
   `truncated: null`. The harness calls that unknown and holds it out of the clean aggregate.
   Unknown is not clean, and it is also not evidence of a problem — it is the absence of a
   measurement.
5. **No parity claim here survives a change to `agent/model.py`'s ceiling functions without
   re-running the suite.** That is the point of asserting it in a test rather than writing it
   down.
