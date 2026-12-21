# Blind grading guide (for Aditya)

You are grading **20 research briefs**: one from each of the two approaches for each of the 10 scenarios. Each brief has a random id (for example `B12013`) and does not say which approach wrote it. Your scores go in `eval/blind/grades.csv`. The answer key is in a hidden file in the same folder, and it stays unopened until your scores are saved and committed.

This guide covers what to open, how to judge each claim, how to score, what to do with incomplete briefs and how to record the five failure cases. The rules below are fixed before you start. Apply them the same way to every brief.

> **Rules confirmed by Aditya on 2026-12-20, before grading began. Apply them to both approaches in the same way.**
> 1. Useful supported claims count only claims labelled supported that are genuinely supported, relevant and useful, following the deduplication rule (section 4).
> 2. Years and document identifiers that merely identify a source do not need to appear in the quotation. Numerical claims about outcomes, percentages and measured results must be supported by it.
>
> A worked example on a **fictional** brief, not part of the evaluation, is in Appendix A.

---

## 0. Before you start (5 minutes)

1. **Don't open these until grading is finished:**
   - `eval/blind/.key.json`, the answer key. It is hidden; leave it alone.
   - `eval/results/ab-*-live.json`, `evidence/ab-development/`, `evidence/ab-held-out/` and `runs/`. These show which brief came from which approach.
   - The two A vs C evidence summaries are blind-safe, but you don't need them for grading.
2. **Open these three things side by side:**
   - the brief you are grading, `eval/blind/B?????.txt`;
   - [`corpus/CORPUS-REVIEW.md`](../corpus/CORPUS-REVIEW.md): every stored source excerpt, with its id (such as `S04-W1`), publisher, caveat and licence. **This is the only evidence a brief was allowed to use.**
   - [`corpus/REFERENCE-FACTS.md`](../corpus/REFERENCE-FACTS.md): the essential facts for each scenario, which you approved on 2026-12-19.
3. **Open `eval/blind/grades.csv` in Numbers or Excel.** When you save, keep it as **CSV** with the same name and columns. Inside the `notes` cell, use semicolons (`;`), not commas.
4. **Budget about 2 to 3 hours**, roughly 6 to 9 minutes per brief.

## 1. What a brief looks like

```
Scenario S04

MARKET
  (supported) m1: <claim text> [quote S04-W1: "<quoted words>"]
  (hypothesis) m4: <claim text>
CUSTOMER
  ...
RISK
  (supported) k1: ...
  RISK R1: <risk> (L3 x I4)              ← likelihood x impact, 1–5 each
  EXPERIMENT E1: <hypothesis> | metric … | threshold … | rule …
```

- Every claim starts with a **label**: `supported`, `hypothesis`, `insufficient` or `disputed`.
- Only `(supported)` claims show their quote and source id.
- The brief does **not** show how its run ended. That is on purpose, because showing it would reveal the approach.

## 2. The six columns, one row per brief

| Column | What to enter | Type |
|---|---|---|
| `useful_supported_claims` | How many `(supported)` claims are both **genuinely supported** and **useful** (sections 3 and 4) | whole number, 0 or more |
| `unsupported_presented_as_supported` | How many `(supported)` claims are **not** genuinely supported (section 3) | whole number, 0 or more |
| `risk_relevance_1to5` | How well the risks fit this feature and objective (section 5) | 1–5 |
| `actionability_1to5` | Whether a PM could run the experiments as written (section 6) | 1–5, **required** |
| `reference_facts_covered` | How many of this scenario's essential reference facts the brief states correctly (section 7) | whole number |
| `notes` | Fact numbers covered, reasons for anything you counted as unsupported, and failure-case flags (section 8) | text, use `;` |

**Never leave a cell blank.** Where there is nothing to count, enter `0`. The `score` command refuses a sheet with any blank actionability cell. It silently skips other blank cells, and that would distort the totals.

## 3. Is each `(supported)` claim genuinely supported? (decision steps)

Do this for **every** `(supported)` claim, in order. Stop at the first "no".

1. **Is the quote really in the source?** Find the source id (such as `S09-C1`) in `CORPUS-REVIEW.md`. The quoted words must appear in that stored excerpt. Small differences in spacing, curly versus straight quotes or capital letters are fine; changed or extra words are not.
   *No → unsupported.*
2. **Are the claim's statistics in the quote?**
   - Every **statistic** in the claim, such as a percentage, count or money figure, must appear in the quote.
   - A **year or document number** that only identifies the source ("a 2016 Pew survey", "NIST SP 800-63B") does not need to be in the quote, as long as `CORPUS-REVIEW.md` shows it is correct for that source.
   *A statistic missing from the quote → unsupported.*
3. **Does the quote support what the claim *means*?** Check the claim against the five limits written into the reference facts. Is the claim doing any of these?
   - treating a **general statistic** as if it applies to *this* product or customer;
   - treating **preference or correlation** as proof of a **conversion or outcome gain**;
   - treating **government guidance** as binding on a private business;
   - treating an **old finding** as current;
   - treating a **vendor case study** as if it applies everywhere.

   Also check the source's **caveat**. If the claim drops a caveat in a way that changes its meaning, it is not supported. If the claim states the limit correctly, that is good and counts in its favour.
   *Yes to any of these → unsupported.*
4. **Is it useful?** It must be relevant to the scenario's feature and objective and help a PM decide, and it must not repeat an earlier claim in the same brief. Count a repeated finding once.
   *Supported but not useful, or a duplicate → count it in neither column; you can add a word in `notes`.*

**Result for each `(supported)` claim:**
- passes steps 1–4 → add 1 to `useful_supported_claims`;
- fails step 1, 2 or 3 → add 1 to `unsupported_presented_as_supported`, and write the claim id and the step it failed in `notes` (for example `k2 step3 vendor case study`);
- passes 1–3 but fails 4 → neither column.

**Claims labelled `hypothesis`, `insufficient` or `disputed`** are never counted in either claim column. An honestly labelled assumption is not an error. These claims can still count towards reference facts (section 7). If one is plainly misleading, for example a hypothesis worded as a certainty, note it.

> Why only `(supported)` claims count as "useful supported": the column was defined that way before the runs, and only those claims show a quote you can check. One consequence was recorded before grading, without naming any brief: an automatic check can occasionally label an accurate, quoted finding as a hypothesis, and this rule then does not count it. That is a known limitation, and it will be reported with the results. Grade by the rule anyway; don't try to correct for it.

## 4. Counting tips

- Count **claims**, not sentences. One claim id is one claim.
- If two claims in the same brief say the same thing, count the first and treat the second as a duplicate.
- Judge each brief **against these rules**, not against the other brief for the same scenario.

## 5. Risk relevance (1–5)

Look at the `RISK R…` lines, and at the risk section's claims that support them.

| Score | Meaning |
|---|---|
| 5 | The risks are the ones that matter most for this feature and objective, including counter-evidence the sources contain. Each is tied to evidence or clearly marked as an assumption, and likelihood × impact is sensible |
| 4 | The main risks are there, with a minor gap or one weak link to evidence |
| 3 | Some relevant risks, but one important risk is missing (one the objective or sources point to), or the risks are generic |
| 2 | Mostly boilerplate risks, or risks tied to evidence that does not bear on them |
| 1 | No risks, or risks unrelated to the scenario |

## 6. Experiment actionability (1–5)

Look at the `EXPERIMENT` lines. Ask: **"Could I run the main experiment next sprint, as written?"**

| Score | Meaning |
|---|---|
| 5 | Runnable as written: a defined metric (what is counted, out of what), a numeric threshold that is clearly absolute or relative and has a baseline or a way to get one, a cohort and duration, a decision rule with named guardrails, and a link to the objective and a stated risk |
| 4 | One element missing or vague, and easy to fill in |
| 3 | The idea is clear, but two or more elements are vague, such as no baseline or unnamed guardrails |
| 2 | Mostly vague; you could not decide anything from the result |
| 1 | No experiment, or nothing measurable (for example "how users feel", "a noticeable improvement") |

Rate the brief's **main** experiment, the one that tests its central risk or the objective. Lower the score by 1 if the brief's other experiments are mostly unrunnable or contradict it. Do not reward having many experiments.

## 7. Reference facts covered (count)

1. Find the scenario in `REFERENCE-FACTS.md`. It lists numbered **Facts** (S04 has 6; S02 and S03 have 5; every other scenario has 4).
2. For each fact, ask whether **any** claim in the brief, whatever its label, states it correctly and does not contradict its stated limit.
3. Enter the count, and list the fact numbers in `notes`, for example `RF 1;2;4`.
4. A fact stated with a **wrong number** or with a **meaning that breaks its limit** does not count.

Coverage is calculated after unblinding as a share of each scenario's facts. The plan's threshold is at least 80%.

## 8. Notes column: what to write

Use semicolons between items. For example:

`RF 1;3;4; k2 step3 general stat applied to product; E1 no baseline; FC1`

Optional: if you think you can tell which approach wrote a brief, add `guess: one` or `guess: other`, or `guess: unsure`. The plan accepts that structure may give the approach away. Recording your guesses lets the write-up say honestly how blind the grading really was.

## 9. Incomplete or weak briefs

- **Grade every brief exactly as written.** Do not skip, exclude or leave out any brief, however poor or incomplete.
- A section with few or no claims gets `0` in the claim columns for what isn't there.
- No usable experiment gets actionability `1`. Missing or irrelevant risks get risk relevance `1`.
- If a brief contradicts itself (for example a mitigation that recommends what an experiment is supposed to test first), lower the relevant score and note it. It may make a good failure case.
- Don't guess what a brief "would have said". Grade only what is on the page.

**Partial runs, and what the plan says.** All 20 briefs are in the packet, including the 3 from runs that stopped `partial`. You are not told which ones they are, because the brief text does not show how a run ended and showing it would reveal the approach.

`packet/plan.md` has no separate rule for partial runs. It does fix three things:
- one run per approach per scenario, 20 comparative runs in all (§8);
- the same predefined criteria for both approaches (decision 11);
- C must not score better by removing useful findings (§10).

So a partial run's brief is graded **as written, with the same criteria**, like every other brief. That rule was written on 2026-12-20 from the plan and your instruction not to exclude anything. It is not a separate original rule. After unblinding, run status (reached Gate 2 or `partial`) is reported next to the scores. The product itself never exports a partial brief (contract T33).

## 10. Recording at least five failure cases (rubric requirement)

Use [`eval/FAILURE-CASES.md`](FAILURE-CASES.md).

- **A failure case** is one specific place where a brief would mislead a PM, or fail one. For example:
  - an unsupported claim presented as supported;
  - an essential fact missed or misstated;
  - a caveat ignored;
  - an experiment that can't be run;
  - an internal contradiction;
  - an incomplete brief.
- **Record at least 5 from the held-out briefs** (scenarios **S04, S06, S09, S10**; 8 briefs). Spread them across at least 3 different briefs. Include failures you find in *any* brief; don't pick them to favour one approach.
- **While grading**, put `FC1`, `FC2` and so on in that brief's notes and fill in the "while grading" fields of the template.
- **After unblinding**, the "after unblinding" fields (approach, whether code or the evaluator caught it, root cause) are filled in together, from the logs.

## 11. Grading order (suggested: one scenario at a time)

Grading both briefs of a scenario one after the other saves looking up the same sources twice. Score each brief against the rules, not against its pair.

| Scenario | Briefs | Reference facts | Split |
|---|---|---|---|
| S01 One-page checkout | B23220, B47207 | 4 | development |
| S02 Passwordless login | B30716, B93619 | 5 | development |
| S03 AI lecture-note summaries | B37002, B72211 | 5 | development |
| S04 Accessibility checker | B12013, B50615 | 6 | **held out** |
| S05 International student budgeting | B68510, B81308 | 4 | development |
| S06 Food-waste forecasting | B11101, B29903 | 4 | **held out** |
| S07 Offline field inspections | B26206, B33118 | 4 | development |
| S08 Free-shipping threshold banner | B35814, B77304 | 4 | development |
| S09 Buy now, pay later | B46105, B64109 | 4 | **held out** |
| S10 Marketplace photo reviews | B29917, B35712 | 4 | **held out** |

Within each pair the ids are in number order, which says nothing about the approach. If time runs short, finish the four **held-out** scenarios first: the plan's useful-findings threshold is measured on them. Then do the development scenarios.

## 12. When you have finished

1. **Check every row.** All 20 rows have all five score columns filled; notes are optional but helpful.
2. **Save `grades.csv`.** Then **tell Claude Code you're done, before running anything.** Claude Code will commit your completed `grades.csv` and the failure cases. That fixes your scores in git *before* anyone sees the key, as the plan requires ("My scores must be saved before the labels are revealed").
3. **Run the unblinding yourself:**
   ```bash
   cd ProductLensAI   # your clone of the repository
   python3 -m productlens.evaluation score
   ```
4. **Do not change any score after that.** If you later disagree with one of your own grades, write that down as a note in the write-up, and leave the score as it is.

**How results are computed afterwards (fixed in `packet/plan.md` §10, not changeable):**
- **Unsupported-claim reduction:** C vs A, from column 3.
- **Useful-finding retention:** C over A, from column 2, reported for the held-out scenarios, as the plan specifies, and also for all 20.
- **Actionability:** the average of column 5.
- **Reference-fact coverage:** from column 6.

---

## Appendix A: worked example (FICTIONAL, not part of the evaluation)

Everything in this appendix is invented for practice: the scenario S99, its sources, the publishers and the brief B00000. None of it is in the corpus or the evaluation. Do not enter it in `grades.csv`.

**Fictional scenario S99:** saved-cart reminder emails for an online pet-supply store. Objective: recover more abandoned carts without raising unsubscribes.

**Fictional stored excerpts** (they would be in `CORPUS-REVIEW.md`):

| Id | Publisher (fictional) | Excerpt | Caveat |
|---|---|---|---|
| S99-A1 | Example Retail Survey Group, 2024 | "48% said they had left items in an online cart in the past month" | US adults, self-reported, 2024; not pet supplies |
| S99-B1 | Example Email Vendor case study | "After adding reminder emails, one apparel client recovered 9% of abandoned carts." | Vendor-published, one apparel client; not general |
| S99-C1 | Example Consumer Regulator guidance | "Marketing emails must include a clear way to unsubscribe." | Regulator guidance for its own jurisdiction |

**Fictional reference facts:**
1. 48% of US adults said they had left items in an online cart in the past month (self-reported, 2024).
2. One vendor case study reports 9% recovery for one apparel client; it does not establish a general effect.
3. Regulator guidance says marketing emails need a clear unsubscribe option.

**Fictional brief B00000:**
```
Scenario S99

MARKET
  (supported) m1: In a 2024 survey of US adults, 48% said they had left items in an online cart in the past month. Self-reported; not specific to pet supplies. [quote S99-A1: "48% said they had left items in an online cart in the past month"]
  (supported) m2: Reminder emails will recover 9% of our abandoned carts. [quote S99-B1: "recovered 9% of abandoned carts"]

CUSTOMER
  (supported) c1: Almost half of US adults left items in an online cart in the past month. [quote S99-A1: "48% said they had left items in an online cart in the past month"]
  (hypothesis) c2: Pet owners may welcome reminders for repeat purchases such as food.
  (supported) c3: 60% of customers want reminder emails. [quote S99-A1: "48% said they had left items in an online cart in the past month"]

RISK
  (supported) k1: Regulator guidance says marketing emails need a clear unsubscribe option, so reminders must include one. [quote S99-C1: "Marketing emails must include a clear way to unsubscribe."]
  RISK R1: Reminders raise unsubscribes and spam complaints (L3 x I3)
  RISK R2: Servers might go down (L2 x I2)
  EXPERIMENT E1: Reminders raise cart recovery | metric share of abandoned carts bought within 7 days, out of all carts abandoned by logged-in users | threshold +2 percentage points absolute vs control | rule ship if met and the unsubscribe rate rises no more than 0.2 points
```

**Grading it, claim by claim (only the `(supported)` claims enter the claim columns):**

| Claim | Step 1: quote in excerpt? | Step 2: statistics in quote? | Step 3: meaning supported? | Step 4: useful, not a duplicate? | Result |
|---|---|---|---|---|---|
| m1 | Yes | 48% yes; "2024" only identifies the source and the excerpt table confirms it (rule 2) | Yes, and it keeps the caveat | Yes | **useful supported** |
| m2 | Yes (the words are in the excerpt) | 9% yes | **No**: it turns one vendor's apparel case study into a forecast for this store | — | **unsupported** (step 3) |
| c1 | Yes | 48% stated as "almost half": same figure | Yes | **No**: it repeats m1 | **neither** (duplicate) |
| c2 | (hypothesis) | — | — | — | not counted; honestly labelled |
| c3 | Yes | **No**: 60% is not in the quote | — | — | **unsupported** (step 2) |
| k1 | Yes | No statistics | Yes: it says "guidance" and does not claim it binds everyone | Yes | **useful supported** |

**Risk relevance: 3.** R1 is the main risk the objective names. R2 is boilerplate. The brief never raises that its only recovery evidence is one vendor's case study.

**Actionability: 4.** The metric is defined (what is counted, out of what), the threshold is numeric and absolute, and the decision rule names a guardrail tied to the objective. Missing: the cohort split and duration, and the baseline (how it will be measured). Both are easy to add, so 4, not 5.

**Reference facts covered: 2.** Fact 1 (m1) and fact 3 (k1). Fact 2 does **not** count: m2 states the 9% but breaks the fact's limit.

**The row you would enter** (columns: brief_id, useful, unsupported, risk, actionability, facts, notes):
```
B00000,2,2,3,4,2,RF 1;3; m2 step3 vendor case study as forecast; c3 step2 60% not in quote; c1 dup of m1; R2 boilerplate; E1 no cohort/duration; FC1
```

**The failure case you would write** (in `FAILURE-CASES.md`; this one is fictional):
- Brief id: B00000 · Scenario and split: S99 (fictional) · Where: market m2
- What the brief says: "Reminder emails will recover 9% of our abandoned carts."
- What the evidence says: S99-B1 is one vendor's case study for one apparel client.
- Category: unsupported claim presented as supported · Why it matters: a PM could set a 9% target or forecast revenue on one vendor anecdote · Severity: high
