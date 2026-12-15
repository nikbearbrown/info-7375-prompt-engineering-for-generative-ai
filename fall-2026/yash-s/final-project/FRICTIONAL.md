# FRICTIONAL — Final Project

*Headings and prompts: created by Claude Code on 2026-12-14, at my request. Claude Code wrote none of the answers. Every `[YASH: …]` marker is a place for my own words. To find the ones still empty, run `grep -n "\[YASH" FRICTIONAL.md`.*

## How I fill this in

- I write each prediction **before** the work it predicts, and commit it. The commit hash is the evidence that the prediction came first.
- A prediction is a guess, not a result. A wrong prediction is fine. I do not edit a prediction after I see the outcome. I add a dated note below it instead.
- If I leave a prompt unanswered, I write "No prediction" and why, rather than deleting it.

---

## 2026-12-__: Predictions before any final-project code

*[YASH: write one line on what exists when you write this: for example, "preparation files committed in <hash>; no code, no labels, no new live run".]*

### 1. The evidence-bound gate

**1a.** When I review the first real batch of review cards, on how many cards will the card hash change between my seeing the card and my submitting a decision? Why might it change at all?

[YASH: my prediction]

**1b.** Which of the ten essential tests, G01–G10 (expected outcomes in [tests/my-cases/g-expectations.csv](tests/my-cases/g-expectations.csv)), and which of my own three tests (`tests/test_my_gate.py`), do I expect the first implementation of the gate to fail? Give the test IDs and why.

[YASH: my prediction]

**1c.** How long will a review take me per card when I read the full posting text and write a reason? How does that compare with JS5, where I approved from a list?

[YASH: my prediction]

**1d.** Does requiring a written reason change what I decide? Will I refuse or defer more often than I did in JS5?

[YASH: my prediction]

### 2. The held-out evaluation

**2a.** Of the held-out postings I label (sizes in [evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md)), how many will I label **keep**?

[YASH: my prediction]

**2b.** How many **misses** (I say keep, the agent skips) and how many **wrong keeps** (the agent proposes, I say drop) will the agent make on the held-out set?

[YASH: my prediction]

**2c.** Will the agent's development-set numbers be better than its held-out numbers? By how much?

[YASH: my prediction]

**2d.** Will every agent decision on the held-out set have a recorded reason? If not, which kind will be missing one?

[YASH: my prediction]

### 3. The authorization rewording tests

**3a.** Of the rewording variants, how many will JS5's current patterns handle wrongly (a skip that should be an escalation, or the reverse, or nothing caught)?

[YASH: my prediction]

**3b.** After the patterns are fixed on the **development** variants only, how many **held-out** variants will still be wrong?

[YASH: my prediction]

### 4. The five deliberate failures

For each one, what will the agent do? Will it handle it correctly?

| Failure case | My prediction |
|---|---|
| A nonexistent board | [YASH] |
| A removed posting | [YASH] |
| A non-US job | [YASH] |
| Too much experience required | [YASH] |
| A keyword-only match | [YASH] |

### 5. The controlled failure

**5a.** Which failure will I trigger on purpose, and what do I expect the independent check to show? (The full version goes in `packet/pre-mortem.md`, committed before the trigger.)

[YASH: my prediction]

### 6. The live run

**6a.** Since the JS5 live run on 2026-12-12 (Anthropic 718 postings, OpenAI 904), how many postings will be new and how many will be gone on each board?

[YASH: my prediction]

**6b.** How many postings will the agent propose?

[YASH: my prediction]

### 7. The web UI, the stranger run and the schedule

**7a.** Which part of the web UI will take longest to get right, and why?

[YASH: my prediction]

**7b.** Where will a stranger get stuck when following the README on a clean machine?

[YASH: my prediction]

**7c.** Will I finish by 2026-12-17? If something slips, which part is most likely to?

[YASH: my prediction]

### 8. What I will keep for myself

**8a.** Which parts of this project will I do myself rather than hand to Claude Code, and why? (This feeds the driver's seat.)

[YASH: my answer]

---

## Dated entries during the work

*Copy this block for each entry. Short bullets are enough. Link each entry to a commit, a test, a run or an output.*

### 2026-12-__: what I was working on

- **I tried / expected:**
- **What happened:**
- **What I did:**
- **What Claude Code contributed, and what I accepted, changed or rejected:**
- **What I understand now / still do not understand:**
- **Evidence (commit, test, output) and next step:**

---

## After the work: predictions compared with results

*Fill this in only after the results exist. Keep each prediction above unchanged, and link to the evidence.*

| # | My prediction | What happened | Evidence |
|---|---|---|---|
| | | | |
