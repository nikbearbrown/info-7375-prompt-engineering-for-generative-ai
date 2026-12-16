
# Evaluation design: development and held-out sets, and blind labeling

*Drafted by Claude Code on 2026-12-14, at my request. **This is a design. No sample has been drawn, no case has been labeled, and no final-project agent code exists.** The evaluation settings below are my selected plan. Predictions and expected failure outcomes are not observed results.*

## 1. What the evaluation must be able to show

The brief asks for "an evaluation that can say no". The film promised to measure three things:

- **Misses:** postings I would keep that the agent skips.
- **Wrong keeps:** postings the agent proposes that I would drop.
- **Reasons:** whether every agent decision has a recorded reason and evidence.

It also adds two things:

- **Deliberate failure cases** (at least five): the agent must stop each one (§4).
- **Authorization rewording tests:** the authorization screen must give the same answer when the same meaning is worded differently (§5).

## 2. The pool of postings

**Source:** the JS5 live run of 2026-12-12: 1,622 public postings (Anthropic 718, OpenAI 904). Its raw files are tracked in git, with their SHA-256 values in [REUSE-MAP.md](../REUSE-MAP.md).

**Two groups are removed, because they cannot be held out:**

| Removed | How many of the 1,622 | Why |
|---|---:|---|
| Postings the JS3 rules were tuned on (the 2,418 keys in JS3's `filter-v1.1` and `filter-v1.2` results) | 1,077 | The rules were shaped on them |
| JS5's 53 evaluation cases, including the 10 postings I reviewed in JS5's batch 1. Only 31 of the 53 are in this run, and 18 of those are also in the row above | 31 | I have already seen and labeled them |
| **Removed in total** | **1,090** | |

**What is left, the clean pool: 532 postings** (1,622 − 1,090). Claude Code computed this on 2026-12-14, read-only, from the files above. The code that recomputes it will be saved as `evaluation/build_pool.py` and must print 532 again.

**A disclosure.** To size the pool, Claude Code also read the JS5 agent's outcomes for these 532 postings: **8 proposed, 524 skipped, 0 escalated.** The 8 proposed postings are in the JS5 proposal's deferred queue (batches 2 to 5, status `pending`), which has not been used as a labeled evaluation set.

**Personal confirmation required before drawing:** I must verify that I have not previously reviewed or labeled any of the 532 eligible postings. If I recognize or have already judged a posting, it must be disclosed and excluded from genuinely blind held-out evaluation.

The design below uses earlier JS5 outcomes **to choose the sample**, which makes the held-out sample **enriched** (§3.2). The labeling view never shows them. The final project's own agent outcomes on the held-out postings are computed only after my held-out labels are sealed, the tuning is finished, and the labels are unsealed (§3.3).

## 3. The split

### 3.1 The problem a plain random sample has

The agent proposes very few postings: 8 of 532 (1.5%). A plain random sample of 30 would contain, on average, fewer than one proposed posting, and so could not measure wrong keeps at all.

### 3.2 The selected design: a stratified sample

> **Disclosure: the held-out sample is enriched using the JS5 agent's earlier outcomes.** Its strata are defined partly by what the JS5 agent did on 2026-12-12. All 8 postings that agent proposed are included (8 of 8), while the postings it skipped are sampled at about 1 in 12 (S2, 16 of 187) and about 1 in 56 (S3, 6 of 337). A proposed posting is therefore about 12 times as likely to be in the sample as a skipped technical posting (187 ÷ 16), and about 56 times as likely as a skipped non-technical one (337 ÷ 6).
>
> **The sample does not represent the natural distribution of jobs on either board.** Its raw rates, such as the share of postings I label `keep` or the overall error rate, are not the boards' rates and must not be reported as if they were. The results are reported **per stratum, with counts** (§6). The development set is not a natural sample either: most of it is JS5's 53 evaluation cases, which were chosen by kind.

| Stratum | Definition | In the pool | Held-out | New development |
|---|---|---:|---:|---:|
| **S1** | The JS5 agent proposed it | 8 | **all 8** | 0 |
| **S2** | Skipped, and the title matches the technical-title rule below | 187 | 16 | 10 |
| **S3** | Skipped, and the title does not match | 337 | 6 | 0 |
| | **Total** | **532** | **30** | **10** |

- **The technical-title rule** uses only the title, case-insensitive: `\b(engineer\w*|scientist|developer|research\w*|machine learning|ML|AI|data|software|infrastructure|platform|security)\b`. It matches 195 of the 532 titles (Anthropic 88, OpenAI 107), including all 8 in S1.
- **Development set** = the 10 S2 postings above, plus **JS5's 53 cases** (already labeled in JS5, so they can be used for tuning but never as held-out). This gives 63 development cases in total, including 10 newly selected cases.
- **Why S1 is held-out in full:** those 8 postings are the only way to measure wrong keeps on unseen postings.
- **The draw:** within each stratum, a seeded random sample, using Python's `random.Random(seed)` over the keys sorted as text. The seed is fixed before the draw so that favorable postings cannot be selected afterward.

| My decision | Selected value |
|---|---|
| Held-out sizes (S1, S2, S3) | **8 / 16 / 6 = 30 postings** |
| Development size from S2 | **10 new postings** |
| Previously labeled JS5 development cases | **53 cases** |
| Total development cases | **63 cases** |
| Random seed | **20261214** |
| Labeling time I can give | **Approximately 2–3 minutes per newly labeled posting** |
| New postings requiring labeling | **40: 10 development and 30 held-out** |
| Expected time for new labels | **Approximately 80–120 minutes, excluding breaks and additional verification** |

### 3.3 The order, kept by git: held-out labels stay sealed until the tuning is finished

**What "sealed" means here:** the file stays on my machine, **outside the repository folder**, and only its SHA-256 is committed. Unsealing means committing the file itself, and a check confirms that its SHA-256 equals the sealed value.

**Selected local storage folder:** `~/info7375-final-sealed/`

This directory must be created outside the course repository. It holds the held-out labels, key map and held-out authorization variants until the planned unsealing stage. It must not be included in a Git commit, the final-project zip or an automated file scan before unsealing.

1. **The draw.** The tool writes the blind case files (§3.4) and a key map from case ID to posting key and stratum. **The key map is sealed** (`evaluation/heldout/key_map.sha256` is committed).
2. **I label the development cases blind** and commit those labels openly. Only these labels are used for tuning.
3. **I label the held-out cases blind, and seal the labels** (`evaluation/heldout/labels.sha256` is committed). From here on, no held-out label is opened by Claude Code or used for any change.
4. **The tuning, on the development set only.** Every change to the rules or to the authorization patterns is committed and names the development case or variant that motivated it.
5. **Unsealing,** only after the tuning commits: the key map and the held-out labels are committed, and both SHA-256 checks must pass.
6. **Only then** does the final project's agent run on the held-out postings, and `evaluate.py` compares its outcomes with my labels. It refuses to run if a sealed hash does not match, if a label is missing, or if the label file is not committed.
7. **The held-out results are reported once.** If the agent is changed after I see them, the first numbers are still reported as they were, the change is disclosed, and the held-out set is not used again as evidence for the changed agent.

**What the seal proves, and what it does not:** it proves that the labels and the key map did not change between sealing and unsealing, and git's commit order shows that the tuning came in between. It does not prove that nobody read the sealed files. Claude Code runs on my machine and could open a file outside the repository if it were told to. Its commitment not to is stated here, not enforced.

### 3.4 The blind labeling view

**Shown for each case:** an opaque case ID (for example, `B-07`, assigned in a seeded random order that mixes the strata), the title, the company, the location(s), the posting URL as text, and **the full posting text**. The text is produced by the same conversion function as the review cards, so what I label is what the cards will show.

**Never shown:** the agent's outcome, score, JS3 category, reasons or evidence; the stratum; the posting key; which postings came from the proposal.

**The tool:** `python3 -B label.py --set heldout` (planned). It runs on 127.0.0.1 only, shows one case at a time with a progress count, and writes only my label file. It imports none of the agent's code (a test checks its imports).

**What the tool cannot prevent:** I could search the JS5 files for a title and find its outcome. I will avoid doing so while labeling. Before labeling begins, I must personally confirm and record this restriction in `FRICTIONAL.md`.

### 3.5 What I label

| Column | Values |
|---|---|
| `case_id` | from the blind view |
| `label` | `keep` (I would want it proposed for review), `drop` (it should be skipped), `needs_advice` (authorization or eligibility is unclear; it should be escalated) |
| `reason` | my own words, required |
| `main_factor` | optional: `role`, `location`, `experience`, `authorization`, `other` |
| `labeled_on` | `YYYY-MM-DD` |

**My selected label vocabulary:** `keep`, `drop`, `needs_advice`.

For scoring, `keep` corresponds to `propose`, `drop` to `skip`, and `needs_advice` to `escalate`. All three labels are evaluated separately, with explicit confusion counts.

## 4. The deliberate failure cases

**At least five, as the film promised.** The following expected outcomes are predictions recorded before execution. They are not results. Where a case is constructed, it is labeled SYNTHETIC. None of these is drawn from the 532-posting clean pool, so the held-out pool stays untouched.

| # | Failure | Selected source | Expected outcome |
|---|---|---|---|
| D1 | **A nonexistent board** | **SYNTHETIC offline fixture:** a saved 404 listing response for a made-up board name | The agent records `board_fetch_failed` or an equivalent explicit error, does not treat the board as successfully checked, and does not create proposals from missing data. It stops or follows a documented partial-failure policy without inventing jobs. |
| D2 | **A removed posting** | **HISTORICAL:** the JS5 run's saved Anthropic 404 lookups (8 files), and JS5 cases H01–H08 | A confirmed 404 prevents adding the posting. If it was already on the shortlist, verification removes it from the active shortlist while preserving historical records. |
| D3 | **A non-US job** | **HISTORICAL:** JS5's 4 location cases, H09–H12 | The agent skips the posting because it is outside the permitted US location scope, even if the technical requirements match. The reason and location evidence are recorded. |
| D4 | **Too much experience required** | **HISTORICAL:** one JS3 posting excluded by its experience rule, selected before the test | The agent skips a posting that explicitly requires more than two years of experience, beyond Priya's approximately eight months of professional experience. The required experience and rule must be recorded. |
| D5 | **A keyword-only match** | **HISTORICAL:** JS5's keyword-only cases H16–H18 | The agent skips a posting that mentions matching technologies but has primary responsibilities outside the target AI/ML/data-engineering role. The decision records why keyword overlap is insufficient. |

**Additional gate-level deliberate failure tests:** G01 (`card_changed`), G03 (`reason_too_short`), G05 (`expired`), G08 (`bad_origin`), and G09 (`paused`).

These are supplementary tests and do not replace D1–D5.

Each failure must have an independently recorded expected outcome before execution, an observed result afterward and supporting test or run evidence. Any failure to produce the expected outcome must remain visible in the evaluation report.

## 5. The authorization rewording tests

**Why:** JS5's authorization patterns match fixed phrases. They missed "not able to sponsor", "sponsorship is not available", "eligible for a security clearance" and "ability to obtain … clearance".

**The design:**

- One **SYNTHETIC base posting** with no authorization language. Each **variant** inserts one sentence into it.
- Each variant has: an ID, the sentence, its meaning group, its author (`yash` or `claude`), its split (`dev` or `heldout`), and **my expected outcome**: `skip` (an explicit incompatibility with Priya's assumed status), `escalate` (uncertain), or `none` (no effect, for example "visa sponsorship is available").
- **Meaning groups** to cover: no sponsorship; citizenship required; clearance required; clearance eligibility or ability to obtain one; export control; sponsorship available (a control that must not be skipped).
- **Additional meaning groups:** none for the initial evaluation. Any newly discovered group must be recorded as an amendment rather than silently added after testing.

**Who writes what:**

- **Development variants** may be written by Claude Code (labeled `claude`) and by me. They include JS5's four known misses. The pattern changes are made against these only.
- **Held-out variants are written by me only**, because Claude Code writes the patterns and must not also write the sentences that test them. They are **sealed** in the same way (§3.3): the file stays outside the repository, I commit only its SHA-256 (`evaluation/rewording-heldout.sha256`), and I commit the file itself only after the pattern change is committed. Claude Code does not open it before then. That is a commitment the files cannot prove, and it will be stated as such.
- **Selected sizes:** **10 development variants and 10 held-out variants**.
- The held-out variants must not be used to tune patterns, select rules or choose favorable test outcomes.

**Reported:** the results before the change (JS5's patterns) and after it (the new patterns), on both splits, by meaning group.

## 6. What the results can and cannot show

**They can show:** on these postings, from these two boards, observed on 2026-12-12, how often the agent's outcome differs from my label, and why in each case.

**They cannot show:**

- **The natural distribution of jobs.** The held-out sample is enriched using the JS5 agent's earlier outcomes (§3.2). It over-represents postings that agent proposed, so its overall keep rate and overall error rate describe this sample only.
- **Population rates.** With 16 skipped technical postings in the held-out set, zero misses would still be consistent with a miss rate of up to about 19% (the "rule of three": 3 ÷ 16). Every rate is reported with its count, for example "0 of 16".
- **Rates for the whole pool without weights.** The strata are sampled at different rates. Any whole-pool estimate will show its weights. The per-stratum counts are the main result.
- **Other boards or other dates.** Databricks is not included, and the boards change every day.
- **Ground truth.** My labels are one person's judgment about a fictional persona. `needs_advice` is not a legal determination of anything.

## 7. Planned files

| File | What it is | When |
|---|---|---|
| `evaluation/build_pool.py` | Recomputes the 532-posting pool and the strata | Before the draw |
| `evaluation/draw_sample.py` | The seeded, stratified draw; writes the blind cases and the sealed key map | After I write the seed |
| `evaluation/dev/blind_cases.json`, `evaluation/heldout/blind_cases.json` | Blind fields only | Committed with the draw |
| `evaluation/heldout/key_map.sha256` | The sealed SHA-256 of the key map | Committed with the draw |
| `evaluation/dev/labels.csv` | **My development labels**, open | Committed before the tuning |
| `evaluation/heldout/labels.sha256` | The sealed SHA-256 of **my held-out labels** | Committed before the tuning |
| `evaluation/rewording-dev.csv`, `evaluation/rewording-heldout.sha256` | The development variants, and the sealed SHA-256 of my held-out variants | Before the pattern change |
| `evaluation/heldout/key_map.json`, `evaluation/heldout/labels.csv`, `evaluation/rewording-heldout.csv` | The unsealed files | Committed after the tuning commits; their SHA-256 must equal the sealed values |
| `evaluation/results/` | Outputs of `evaluate.py` | After the unsealing |
