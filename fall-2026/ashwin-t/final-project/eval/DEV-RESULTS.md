# Development split: what the two experiments produced

**Generated 2026-12-18 from `results/dev-A.json` and `results/dev-B.json`.** Development split
only — eleven scenarios. The held-out split has not been run and will not be until the freeze
checklist is complete and Ashwin authorises it.

**One number here is computed by code: citation validity.** Claim support and diagnosis accuracy
are a person's job against the frozen rubric, and nobody has done them yet. They are reported as
`unscored`, which is not a zero and is not a pass. Nothing below says the agent "won".

---

## What was run

| | experiment A | experiment B |
|---|---|---|
| evidence | the full scenario bundle, unclipped | the MS-1 subset, both arms pointed at the same bytes |
| `num_ctx` | 8192 | 32768 |
| per-call deadline | 240s | 600s |
| agent runs | `dev-<scenario>-a1` (11) | `dev-<scenario>-b1` (11) |
| baseline runs | `<scenario>-baseline` (11) | `<scenario>-baseline-b` (11) |
| prompt | P-1 | P-1 |

All four arms cover the same eleven scenarios, declared in `eval/RUN-MANIFEST.json` — 44 entries,
nothing on disk undeclared. Experiment A and experiment B are scored separately and their numbers
are never combined.

## Experiment A: the comparison does not hold

**The baseline never got a fair prompt.** All eleven runs sent the whole bundle — 155,938
characters for `stale-cache-01` — against an input-token ceiling of 7,168, and the provider
silently discarded the overflow.

```
baseline arm: 11 of 11 run(s) hit the input-token ceiling and were TRUNCATED
```

Two fields in each baseline record say different things and must not be read as one:
`prompt_truncated: false` means *the harness* did not trim it, which experiment A deliberately
never does; `any_step_truncated: true` means the *provider* cut it anyway. A prompt nobody
counted the tokens of is not a prompt that fit.

| | agent (A) | baseline (A) |
|---|---|---|
| runs | 11 | 11 |
| truncated | 0 | **11** |
| produced a diagnosis | 10 | **0** |
| claims made | 18 | 0 |
| citations verified | **18 / 18** | — |
| mismatched or missing citations | 0 | — |

Agent outcomes: 10 `supported`, 1 `insufficient_evidence`. Nine conclusions carried an action and
all nine were `revert_deploy` — see `eval/ANCHORING.md` for why that is not by itself evidence of
anchoring, and `docs/PROMPT-VERSIONS.md` for the prompt change made because of it.

**So experiment A measures nothing about the agent versus a single prompt.** The baseline lost
most of its evidence before the model saw it. That is the finding, and it is the reason experiment
B exists rather than a disappointing result to be worked around.

## Experiment B: the comparison holds, and the arms differ in kind

> **Corrected 2026-12-18.** Two numbers and one sentence in this section were wrong. The
> originals are struck through below rather than deleted, and the full working is in
> [`docs/BASELINE-CITATION-CORRECTION.md`](../docs/BASELINE-CITATION-CORRECTION.md).
> No agent number moved.

Both arms read **the same bytes** — the MS-1 subset written once by the baseline arm and handed to
the agent arm unchanged — **on ten of the eleven scenarios**. On `slow-query-01` the baseline
prompt was trimmed by our own budget: 380 characters of 54,398, **0.70%**. Small, and still a
difference: on that one scenario the matched-evidence premise does not hold, so it is reported
separately below and not inside the matched comparison.

### The ten fully comparable scenarios

Identical bytes to both arms, nothing trimmed on either side.

| | agent (B) | baseline (B) |
|---|---|---|
| runs | 10 | 10 |
| stopped `supported` / produced a substantive diagnosis | 5 | **6** |
| explicit abstention | 3 `insufficient_evidence` | 1 (*"I don't know yet"*) |
| `tool_error` | 2 | 0 |
| response unparseable | 0 | **3** |
| **L1** quotations (no identifier) | — *quotes by id* | **26 distinct** (202 emitted), in 10 of 10 responses; 25 found in the evidence, 1 not |
| **L2** structured citations | **6** | **0** |
| **L3** verified citations | **6 / 6** | — *not applicable* |
| **L4** human-assessed support | pending | pending |

### `slow-query-01`, reported on its own

The baseline lost 380 characters to trimming; the agent arm read the subset whole. Both arms
failed on it anyway — the agent stopped `insufficient_evidence` with no claims, and the baseline's
response looped the string `"slow query"` 252 times until the token budget cut the JSON off
mid-array, so it was recorded as a parse failure. **Nothing here depends on the 0.70%**, and
nothing is concluded from it either.

### What the arms actually did

~~Given identical evidence, the single-prompt baseline produced more diagnoses than the agent —
and cited nothing, in any run, not once. Its outputs are assertions.~~

**Corrected.** The baseline quoted the evidence in **every single response** — across all eleven
scenarios, 454 quotation strings, 27 distinct, 26 of which are in the bytes it was given (25
verbatim, 1 once the logs' JSON escaping is undone) and 1 of which is not. What it never produced was a
*citation*: a quotation carrying a record id that something could resolve. `claims: 0` is true and
"cited nothing" is false, and the second does not follow from the first.

The difference is not that one scored higher. It is that **the baseline's pointers cannot be
checked by anything, and the agent's are checked by code.** One baseline quotation —
`worker heartbeat queue depth increased` — does not occur in the evidence at all; it is a message
glued to a field name with a word added. Nothing in that arm could have caught it. The agent's
equivalent mistake, a `cites` entry naming a record that does not exist, is refused by
`agent.checker.verify()` before it reaches a human.

That is the argument of the project stated as a measurement, and it is a better statement of it
than the sentence it replaces, because it is true: an unsupported diagnosis is cheap, an
unaddressed quotation is cheap and looks expensive, and the expensive part is the resolvable
citation.

### The cost, stated plainly

The agent did **worse** on the subset than on the full bundle: 5 supported against 10, with four
abstentions and two tool errors. MS-1 at this budget retains roughly 20–37% of log lines
(`eval/SELECTION-RULE.md` §4c). Less evidence, more abstention. An abstention on an answerable
scenario is not a success, and four of them is a real cost of the matched design — it buys a valid
comparison and it pays for it in conclusions.

Two `tool_error` runs are not explained. They are not counted as abstentions anywhere.

## The prompt comparison, which is neither experiment

A third set of 11 runs exists on the same development scenarios:
`dev-<scenario>-p2`, the same scenarios under prompt version `P-2` at
experiment A's exact settings. It is **not** a third experiment and is not
scored by the harness — it is declared in `eval/RUN-MANIFEST.json` under
experiment `P2` only so that every run folder on disk is accounted for.

Headline, with the caveats that belong to it in `docs/PROMPT-VERSIONS.md`:
changing only the worked example took `revert_deploy` from 9 of 9 to 2 of 6
and `restart_worker` from 0 to 4, while conclusions fell 10→6, abstentions
rose 1→4 and claims fell 18→7. The example was steering the action; removing
it made the outputs worse on this split. Both halves are the result.

Its numbers are never combined with experiment A's or experiment B's.

## The three numbers, scored

**Pass 1 and pass 2 completed by Ashwin on 2026-12-18**: 24 claim-support labels against
`rubric-v1` with the catalogue closed, then 21 diagnosis verdicts with it open. `unscored` is
**0** in every arm of both experiments. Every label carries a rule id and a note.

### Experiment A — full evidence

| | agent | baseline |
|---|---|---|
| runs | 11 | 11 |
| **1 · citation validity** *(code)* | **18 / 18 verified** · 0 missing · 0 mismatched | n/a — no checker on this arm |
| **2 · claim support** *(human)* | **8 supported · 5 partial · 5 unsupported** · 0 unscorable · 0 unscored | no claims |
| **3 · diagnosis** *(human + code)* | **1 correct · 9 incorrect** · 1 abstained on an answerable scenario | **11 parse failures** — no diagnosis to judge |
| reportable as clean | yes | **no** — 11 of 11 prompts hit the provider's input-token ceiling |

### Experiment B — matched evidence

| | agent | baseline |
|---|---|---|
| runs | 11 | 11 |
| **1 · citation validity** *(code)* | **6 / 6 verified** · 0 missing · 0 mismatched | n/a — no checker on this arm |
| **2 · claim support** *(human)* | **1 supported · 3 partial · 2 unsupported** · 0 unscored | no claims |
| **3 · diagnosis** *(human + code)* | **0 correct · 5 incorrect** · 4 abstained on answerable scenarios · **2 produced no diagnosis** (`tool_error`) | **1 correct · 5 incorrect** · 1 abstention · 4 parse failures |
| reportable as clean | yes | yes |

Buckets sum to 11 in every arm. `produced no diagnosis` is **not** `unscored` and **not** an
abstention — see C-021.

### What the scoring actually showed

**18 of 18 citations verified, and 5 of those 18 claims are unsupported.** That is the single
most useful thing in this table. A verified citation means the record exists and the quoted span
is in it; it says nothing about whether the record supports the sentence attached to it. The two
numbers were always defined to mean different things, and the gap between 100% and 44%
supported is the measurement of that difference rather than the assertion of it.

**Experiment B is starker: 6 of 6 verified, 1 supported.** Every citation resolved; one claim in
six was fully carried by what it cited.

**Diagnosis accuracy is low in both arms, and the agent did not beat the baseline on it.**
1 of 10 judged for agent A, 0 of 5 for agent B, 1 of 6 for baseline B. The project's claim was
never that a 7B model diagnoses production incidents well — it is that an agent which cites,
abstains and refuses to release without a human is safer than one that answers confidently. The
scored numbers support the second claim and give no support at all to the first.

**The agent's most common failure mode is naming a real deploy that is not the cause.** Nine of
the ten experiment-A verdicts are `incorrect`, and the notes repeatedly say the diagnosis found
a genuine change and attached the wrong mechanism to it. That is the same anchoring story as
`eval/ANCHORING.md` §3, visible from a different direction.

**The baseline's one correct diagnosis is `queue-backlog-01`** — it read the deserialization
error straight out of the log and said so. The agent, given the same bytes, proposed a deploy.
A single-prompt read of the evidence beat the loop on that scenario, and the table says so.

## What these numbers do not establish

1. **Claim support is unscored.** 18 claims in A and 6 in B have been checked for *citation
   validity* — the record exists and matches. Whether the claim is supported *by* the record is a
   human judgement against `eval/RUBRIC.md` and has not been made.
2. **Diagnosis accuracy is unscored.** No verdict has been entered against ground truth for any
   run in either experiment.
3. **n = 11, one model, temperature 0, one machine.** Development split, which the design has
   already been shaped against. Nothing here is a held-out result.
4. **The baseline is not an ablation of the loop.** It is the same model given the same evidence
   in one prompt, with no loop, no tools and no checker. It does not isolate which of those three
   accounts for the difference.
5. **P-1 only.** Both experiments ran under the original prompt. The P-1/P-2 comparison is
   separate and in progress.

## Reproducing

```bash
python3 -m eval.harness --split dev --experiment A --run-manifest eval/RUN-MANIFEST.json --baseline results/baseline --out results/dev-A.json
```

```bash
python3 -m eval.harness --split dev --experiment B --run-manifest eval/RUN-MANIFEST.json --baseline results/baseline-B --subsets evidence/subsets/B --out results/dev-B.json
```

Both exit 1 (partial). For experiment A that is correct and expected: a report containing eleven
truncated baseline runs is not a clean result and the harness refuses to call it one.

The arms themselves: `scripts/run_dev_arms.sh [A|Bbase|Bagent]`.
