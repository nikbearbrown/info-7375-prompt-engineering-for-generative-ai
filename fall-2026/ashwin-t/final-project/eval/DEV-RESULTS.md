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

Both arms read **the same bytes** — the MS-1 subset written once by the baseline arm and handed to
the agent arm unchanged. Ten of eleven baseline prompts fit.

| | agent (B) | baseline (B) |
|---|---|---|
| runs | 11 | 11 |
| produced a diagnosis | 5 | **7** |
| claims made | 6 | **0** |
| citations verified | **6 / 6** | — |
| produced any citation at all | 5 runs | **0 runs** |

Agent outcomes: 5 `supported`, 4 `insufficient_evidence`, 2 `tool_error`. Four conclusions carried
an action, all `revert_deploy`.

**The difference is not that one scored higher. It is that the two arms do different things.**
Given identical evidence, the single-prompt baseline produced more diagnoses than the agent — and
cited nothing, in any run, not once. Its outputs are assertions. The agent produced fewer
conclusions and every claim attached to one resolved to a record that exists and matches.

That is the whole argument of the project stated as a measurement: an unsupported diagnosis is
cheap, and the expensive part is the citation.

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
