# Development split: what the two experiments produced

**Generated 2026-12-18 from `results/dev-A.json` and `results/dev-B.json`.** Development split
only — eleven scenarios.

> **Header corrected 2026-12-19.** It read: *"The held-out split has not been run and will not be
> until the freeze checklist is complete and Ashwin authorises it"* and *"nobody has done them
> yet"*. Both were true on 2026-12-18 and are now false. The held-out split ran on 2026-12-18
> after the freeze, and **both human passes closed on 2026-12-19 — 35 of 35 claims, 30 of 30
> diagnosis verdicts**. The held-out numbers are in
> [FINAL-RESULTS.md](FINAL-RESULTS.md); this document remains the development split only.
>
> The tables below are regenerated from the **scored** reports where a figure changed, and the
> dev split's human passes had already closed on 2026-12-18, so nothing in them moved.

**One number here is computed by code: citation validity.** Claim support and diagnosis accuracy
are a person's job against the frozen rubric. Nothing below says the agent "won" — on this split
it got **1 of 22** diagnoses right.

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
| claims with every citation verified | **18 / 18 claims** | — |
| citation references behind those claims | 37 | — |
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

### The ten fully comparable scenarios — the matched comparison

**This is the comparison experiment B exists to make.** Identical bytes to both arms, nothing
trimmed on either side. `slow-query-01` is excluded and reported separately below, because the
baseline's prompt there was trimmed and the two arms did not read the same evidence.

| | agent (B) | baseline (B) |
|---|---|---|
| runs | 10 | 10 |
| **L1** quotations (no identifier) | — *quotes by record id, so L1 and L2 coincide* | **26 distinct** (202 emitted), in 10 of 10 responses; 25 found in the evidence, 1 not |
| **L2** structured citations | **6** | **0** |
| **L3** verified citations *(code)* | **6 / 6** | — *not applicable, no checker on this arm* |
| **L4** human-assessed support *(Ashwin, `rubric-v1`, 2026-12-18)* | **1 supported · 3 partial · 2 unsupported** · 0 unscorable · 0 unscored | *no claims to score* |
| **diagnosis** *(Ashwin + code)* | 0 correct · **5 incorrect** · 3 abstained on answerable scenarios · 2 produced no diagnosis (`tool_error`) | **1 correct** · 5 incorrect · 1 abstention · **3 unparseable** |

Both diagnosis columns sum to 10.

**The matched comparison, in one line:** given byte-identical evidence, the agent produced six
citations that all resolved and one of which fully carried its claim; the baseline produced
twenty-six quotations that nothing could check, and got one more diagnosis right. Neither arm is
good at diagnosis. Only one of them can be audited.

### The eleven-run descriptive summary

The same arms over all eleven scenarios, including `slow-query-01`. **This is description, not
the matched comparison** — it is here because the arms ran eleven scenarios and dropping one
from view would hide it.

| | agent (B) | baseline (B) |
|---|---|---|
| runs | 11 | 11 |
| **L1** quotations | — | **27 distinct** (454 emitted), in 11 of 11 responses; 26 found, 1 not |
| **L2 / L3** | 6 / **6 verified** | 0 / — |
| **L4** human-assessed support | 1 supported · 3 partial · 2 unsupported | *no claims* |
| **diagnosis** | 0 correct · 5 incorrect · 4 abstentions · 2 no diagnosis | 1 correct · 5 incorrect · 1 abstention · 4 unparseable |

The only figures that move between the two tables are the ones `slow-query-01` contributes: one
agent abstention, one baseline parse failure, and one baseline quotation. **No claim-support or
citation figure moves at all**, because that scenario produced no claims in either arm.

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
| **1 · citation validity** *(code)* | **18 / 18 claims verified** (37 citation references) · 0 missing · 0 mismatched | n/a — no checker on this arm |
| **2 · claim support** *(human)* | **8 supported · 5 partial · 5 unsupported** · 0 unscorable · 0 unscored | no claims |
| **3 · diagnosis** *(human + code)* | **1 correct · 9 incorrect** · 1 abstained on an answerable scenario | **11 parse failures** — no diagnosis to judge |
| reportable as clean | yes | **no** — 11 of 11 prompts hit the provider's input-token ceiling |

### Experiment B — matched evidence

| | agent | baseline |
|---|---|---|
| runs | 11 | 11 |
| **1 · citation validity** *(code)* | **6 / 6 claims verified** (26 citation references) · 0 missing · 0 mismatched | n/a — no checker on this arm |
| **2 · claim support** *(human)* | **1 supported · 3 partial · 2 unsupported** · 0 unscored | no claims |
| **3 · diagnosis** *(human + code)* | **0 correct · 5 incorrect** · 4 abstained on answerable scenarios · **2 produced no diagnosis** (`tool_error`) | **1 correct · 5 incorrect** · 1 abstention · 4 parse failures |
| reportable as clean | yes | yes |

Buckets sum to 11 in every arm. `produced no diagnosis` is **not** `unscored` and **not** an
abstention — see C-021.

### What the scoring actually showed

**The unit is the claim, not the reference.** `citation_validity.claims_total` counts Claim
records. Each claim cites one or more evidence ids, and `agent.checker.verify()` takes the worst
status among them (`_RANK` in [agent/checker.py](../agent/checker.py)), so a claim is `verified` only
when **every** id it cites resolves. The counts therefore are:

| | claims | citation references behind them | references per claim |
|---|---|---|---|
| experiment A, agent | 18 | **37** | 1 to 9 |
| experiment B, agent | 6 | **26** | 1 to 14 |

Written out so that "18 / 18" is not read as eighteen individual references. It is eighteen
claims, carrying thirty-seven references between them, and all thirty-seven resolved — the
stronger statement, but not the one the number says on its face. (In B, 26 references cover 25
distinct evidence ids: `dev-exhausted-connection-pool-02-b1` cites `ev-0054` twice.)

**18 of 18 claims verified, and 5 of those 18 claims are unsupported.** That is the single
most useful thing in this table. A verified citation means the record exists and the quoted span
is in it; it says nothing about whether the record supports the sentence attached to it. The two
numbers were always defined to mean different things, and the gap between 100% and 44%
supported is the measurement of that difference rather than the assertion of it.

**Experiment B is starker: 6 of 6 claims verified, 1 supported.** Every one of the 26 references
resolved; one claim in six was fully carried by what it cited.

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

1. **n = 11, one model, temperature 0, one machine, one sample per cell.** Development split,
   which the design has already been shaped against. Nothing here is a held-out result, and
   run-to-run variance is unmeasured — nothing was run twice.
2. **The baseline is not an ablation of the loop.** It is the same model given the same evidence
   in one prompt, with no loop, no tools and no checker. It does not isolate which of those three
   accounts for the difference.
3. **Claim support and diagnosis accuracy rest on one person's judgement**, made once, in
   listed order, without a second scorer. There is no inter-rater agreement figure because there
   was one rater. The rubric was frozen on 2026-12-14, before any run, and every label carries a
   rule id and a note — that is a check on *consistency*, not on *correctness*.
4. **Experiment A's baseline arm is not a clean result.** All eleven prompts hit the provider's
   input-token ceiling and were silently cut. Its eleven parse failures describe a prompt the
   model never finished reading, and the harness refuses to call that arm clean.
5. **No baseline number exists above L1 in either experiment**, so citation validity and claim
   support have nothing to be compared against. Only the agent arm has them, which is a fact
   about what a single-prompt arm can produce, not a gap in the scoring.
6. **Diagnosis accuracy is low in both arms, and the agent did not beat the baseline on it.**
   Nothing here supports a claim that this agent diagnoses incidents well.
7. **P-1 only.** Both experiments ran under the original prompt. The `P-1`/`P-2` comparison
   **completed on 2026-12-18** and is reported separately in `docs/PROMPT-VERSIONS.md`; its runs
   are declared under experiment `P2`, are not scored by the harness, and their numbers are
   never combined with A or B. Ashwin closed D6 on 2026-12-18: `P-1` stays the default, on
   operational reliability and consistency, explicitly not on accuracy.

## Reproducing

```bash
python3 -m eval.harness --split dev --experiment A --run-manifest eval/RUN-MANIFEST.json --baseline results/baseline --labels eval/labels --out results/dev-A.json
```

```bash
python3 -m eval.harness --split dev --experiment B --run-manifest eval/RUN-MANIFEST.json --baseline results/baseline-B --subsets evidence/subsets/B --labels eval/labels --out results/dev-B.json
```

`--labels eval/labels` is what picks up the human scoring. Omit it and both reports come back
with claim support and diagnosis `unscored` — correctly, since without it the harness has read
nobody's judgement.

Experiment A still reports problems: a report containing eleven truncated baseline runs is not a
clean result and the harness refuses to call it one.

The arms themselves: `scripts/run_dev_arms.sh [A|Bbase|Bagent]`.
