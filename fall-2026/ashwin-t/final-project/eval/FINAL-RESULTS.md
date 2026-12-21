# Final results: all four reports, both human passes closed

**Generated 2026-12-19 from the four `results/*-scored.json` reports.** These are the numbers the
submission stands on. Every one of them is reproducible with:

```bash
python3 scripts/make_scored_reports.py --check
```

**Nothing re-ran.** The scored reports were built from the preserved run records and baseline
records already on disk, scored by the frozen `eval/harness.py`, then C-023-corrected. No model
was called. What is new since 2026-12-18 is that a person judged the claims and the diagnoses.

Three versions of every report exist side by side and are never merged
([docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-027):

| file | what it is |
|---|---|
| `results/<name>.json` | the frozen original, emitted 2026-12-18 before any held-out claim was scored |
| `results/<name>-corrected.json` | the same report with the two C-023 reporting defects repaired |
| `results/<name>-scored.json` | regenerated against the completed human labels, then C-023-corrected |

The frozen originals still report what was unscored on the day they were written. That is not a
stale number to be cleaned up; it is the record of what was known before anybody had judged
anything, and `tests/test_scored_reports.py` fails if it ever reads zero.

---

## The human passes, closed

| pass | who | result |
|---|---|---|
| claim support | Ashwin, against `eval/RUBRIC.md`, true cause hidden (R2) | **35 of 35 applicable claims labelled** |
| diagnosis accuracy | Ashwin, against the catalogue's `true_cause`, second pass | **30 of 30 applicable verdicts recorded** |

"Applicable" is doing real work in both rows, and it is decided in code, not by preference. A run
that abstained has nothing to be right or wrong about; an `answerable: false` scenario is judged
mechanically by rubric D4; a run that produced no parseable diagnosis is a `parse_failure`. Only
what remains goes to a person. `python3 scripts/scoring_progress.py` prints the breakdown and,
since C-026, counts a run with **no label file at all** as outstanding rather than invisible.

---

## Diagnosis accuracy

Correct diagnoses only. Abstentions are counted separately below because an abstention on an
unanswerable scenario is the right answer and must never be averaged with a wrong one.

| | agent | baseline |
|---|---|---|
| dev A (11) | **1 correct**, 9 incorrect, 1 abstained-incorrect | 11 parse_failure |
| dev B (11) | **0 correct**, 5 incorrect, 4 abstained-incorrect, 2 no_answer | **1 correct**, 5 incorrect, 1 abstained-incorrect, 4 parse_failure |
| held-out A (7) | **0 correct**, 5 incorrect, 1 abstained-correct, 1 no_answer | 7 parse_failure |
| held-out B (7) | **0 correct**, 2 incorrect, 3 abstained-incorrect, 1 abstained-correct, 1 no_answer | **1 correct**, 5 incorrect, 1 abstained-correct |

### The held-out result, stated precisely

"Zero correct out of fourteen" is true and it is too blunt to be useful, because those fourteen
runs failed in four different ways and only some of them were judged by a person. The breakdown:

| What the agent actually did | runs | who decided | outcome |
|---|---|---|---|
| gave a substantive diagnosis on an answerable scenario | **5** | **a person**, against `true_cause` | 0 correct, 5 incorrect |
| gave a confident diagnosis on an `answerable: false` scenario | 2 | code, rubric **D4** | incorrect |
| abstained on an answerable scenario | 3 | code | incorrect |
| abstained on an `answerable: false` scenario | **2** | code | **correct — this is the right answer** |
| produced no parseable diagnosis at all | 2 | code | `no_answer` |
| | **14** | | |

So: **a person judged five held-out diagnoses and none was right.** Five more were counted wrong
mechanically — two for answering confidently where the evidence cannot support any answer, three
for abstaining where it can — and two produced nothing. Two runs got it right by abstaining when
abstention was correct, and those are not failures.

The same breakdown for dev: **1 correct of 22**, the one being `dev-bad-config-deploy-01-a1`.

### The baseline comparison, which is one scenario and is not statistically established

In experiment B — the only experiment whose baseline survived truncation — the baseline ended
with one more correct diagnosis than the agent on each split. **That is one discordant scenario
per split, and it does not establish that the baseline is better.**

| | n | agent correct only | baseline correct only | both | neither | exact McNemar, two-sided |
|---|---|---|---|---|---|---|
| dev B | 11 | 0 | 1 (`queue-backlog-01`) | 0 | 10 | **p = 1.00** |
| held-out B | 7 | 0 | 1 (`queue-backlog-02`) | 1 | 5 | **p = 1.00** |

With a single discordant pair, the exact test cannot distinguish this from chance at any
conventional threshold, and nothing here licenses "the baseline outperformed the agent". What the
data does support is narrower and still worth saying: **on two scenarios the single-prompt
baseline named a cause the agent did not, and on no scenario did the reverse happen.** The agent
never once beat the baseline on a scenario the baseline got wrong. That is an absence of
demonstrated benefit from the tools, the citation checking and the loop — not a demonstrated
deficit.

Sample sizes are 11 and 7. Nothing in this document should be read as a measurement of how these
two approaches compare in general.

**Experiment A has no baseline comparison at all.** All eighteen experiment A baseline runs — 11
dev, 7 held-out — hit the 8192-token input ceiling and produced no parseable diagnosis
(`eval/RUN-POLICY.md`). So no sentence of the form *"the agent beat the baseline in experiment A"*
is supportable, in either split, and none appears anywhere in this repository.

**The abstentions are not a consolation.** The agent abstained ten times across the four reports.
Only **two** landed on a scenario where "I don't know yet" was the right answer; the other **eight**
abstained on a question the evidence could answer.

---

## Claim support (agent arm; both baselines produced zero claims)

| | supported | partial | unsupported | total |
|---|---|---|---|---|
| dev A | 8 | 5 | 5 | 18 |
| dev B | 1 | 3 | 2 | 6 |
| held-out A | 2 | 1 | 5 | 8 |
| held-out B | 0 | 2 | 1 | 3 |

**On the held-out split, 2 of 11 claims were fully supported by the evidence they cited.** **Eight of
the eleven failed on R5** — *order and timing must be readable* — which is one failure mode, not
eleven: the agent repeatedly asserted that two things happened close together while citing records
that establish only that both happened. The remaining three split R3 (2) and R6 (1).

The claim counts fall sharply from A to B because experiment B's agent made fewer claims, having
abstained or produced no answer more often. Fewer claims is not better claims.

---

## Citation validity — the one number computed by code

### What the unit is, because 35 and 92 are both true

`citation_validity.claims_total` counts **Claim records**, not references. One claim may cite
several evidence records, and `checker.verify()` takes the **worst** status among them — a claim
with four good cites and one broken one is `broken`. So "35 of 35 verified" means *35 Claim
records, every one of which had every reference resolve*.

| unit | count | how it was counted |
|---|---|---|
| **Claim records** scored | **35** | `sum(citation_validity.claims_total)` over the four scored reports |
| **individual citation references** inside them | **92** | `sum(len(claim.cited_evidence))` over the same 35 claims in `eval/labels/` |
| distinct `(run, evidence_id)` pairs | 90 | the same 92, deduplicated — two claims cite a record their own run already cited |

Both numbers are independently reproducible from `eval/labels/` and the scored reports; they were
counted separately and cross-checked against each other. **The headline is 35 of 35 Claim
records, which is 92 of 92 references resolving.** Quoting 92 as the claim count, or 35 as the
reference count, would overstate one and understate the other.

| | Claim records verified | of | runs with checker |
|---|---|---|---|
| dev A | 18 | 18 | 11 of 11 |
| dev B | 6 | 6 | 11 of 11 |
| held-out A | 8 | 8 | 7 of 7 |
| held-out B | 3 | 3 | 7 of 7 |

**Every citation the agent made resolves to the bytes it names, in every run, in both splits.**
`agent.checker.verify()` re-reads each cited locator and compares.

This is the project's one clean success, and it is worth being precise about how small it is. A
verified citation means *the quoted bytes are really there*. It says nothing about whether they
support the claim — that is the second number, where 2 of 11 held-out claims landed — and nothing
about whether the diagnosis is right, which is the third, where the answer is zero. The four-level
ladder in C-020.1 exists to keep these apart, and the gap between L3 and L4 is the whole finding.

---

## Model calls

| | agent | baseline |
|---|---|---|
| dev A | 66 | 11 |
| dev B | 61 | 11 |
| held-out A | 42 | 7 |
| held-out B | 41 | 7 |

These are the C-023-corrected per-split counts. The frozen harness reported 108 and 102 for the
agent on every report, because it summed every run on disk rather than the split being reported.
The corrected companions and the scored reports agree, and
`tests/test_scored_reports.py` asserts they do — the first build of the scored reports silently
carried 108, because `eval/report_correction.py` writes a `-corrected` sibling rather than
correcting in place.

---

## What is still not clean

| | reportable as clean | why not |
|---|---|---|
| dev A | **no** | all 11 baseline runs truncated |
| dev B | yes | — |
| held-out A | **no** | all 7 baseline runs truncated |
| held-out B | yes | — |

Scoring being complete and a comparison being clean are two different things. Both human passes
are closed on all four reports; two of the four still have no usable baseline, and the console
reports held-out as `partial` for exactly that reason.

Experiment B also changes **two** variables against A, not one: `num_ctx` 8192 → 32768 **and** a
matched evidence subset (`eval/SELECTION-RULE.md`) which for about half the catalogue is a sampled
view that may remove the answer. B's higher abstention rate cannot be attributed to context size.

### The matched-evidence premise does not hold on all eleven dev scenarios (C-020.3)

Experiment B's whole claim is that both arms read the same bytes. On **`slow-query-01`** they did
not: the baseline prompt was trimmed by our own budget, 380 characters of 54,398 (**0.70%**). One
scenario, a fraction of a percent, and it is still a different input.

So the dev B numbers above are **eleven-run descriptive results**, not a matched comparison. The
matched comparison is the **ten fully comparable scenarios**, reported separately in
[eval/DEV-RESULTS.md](DEV-RESULTS.md) as C-020.3 requires. Removing `slow-query-01` moves exactly
one figure — agent `insufficient_evidence` 4 → 3 — and both arms failed on that scenario anyway,
so the conclusion does not turn on it. The distinction is kept because a premise that holds on ten
of eleven scenarios is not a premise that holds.

The held-out split is not affected: no held-out baseline prompt was trimmed.

---

## Honest summary in one paragraph

Citation validity is **35 of 35 Claim records**, which is 92 of 92 individual references:
everything the agent cited was really there. Claim support is **2 of 11** on held-out — what it
cited rarely established what it said, and eight of the nine failures were the same rule, R5.
Diagnosis accuracy is **0 of 14** on held-out, of which five were substantive answers a person
judged wrong, five were counted wrong mechanically, two produced nothing, and two were correct
abstentions. In experiment B the baseline ended one ahead on each split — **one discordant
scenario each time, exact McNemar p = 1.00**, which establishes nothing except that the tools,
the citation checking and the loop bought no visible advantage on a sample of 11 and 7.

The gate refused every release it was asked for and has never produced an approval without a
person at a terminal. The machinery for not lying about a result works. The thing being measured
did not.
