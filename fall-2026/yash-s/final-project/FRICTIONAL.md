
# FRICTIONAL — Final Project

*Headings and prompts created by Claude Code on 2026-12-14. The predictions below are drafts for my review and confirmation before implementation. Results and observations will be recorded separately after testing.*

## How I fill this in

- I record each prediction **before** the work it predicts, and commit it. The commit hash provides evidence that the prediction came first.
- A prediction is a guess, not a result. An incorrect prediction is acceptable. I will not change an original prediction after seeing the outcome. Instead, I will add a dated note explaining what happened.
- If I cannot make a meaningful prediction, I will record "No prediction" and explain why.

---

## 2026-12-14: Predictions before implementation

At this stage, the preparation work covers the contract, evaluation design, test scenarios and project documentation. The final-project agent, approval gate and web interface have not been implemented. No final-project held-out evaluation or new live run has been completed.

**Preparation commit:** [Insert actual commit hash]

### 1. The evidence-bound gate

**1a.** When I review the first real batch of review cards, on how many cards will the card hash change between my seeing the card and my submitting a decision? Why might it change at all?

**My prediction:** I expect zero hash changes during a normal batch of up to ten cards. A hash could change if the underlying posting, score or evidence is updated during review. If that happens, I expect the system to reject the old card and require another review.

**1b.** Which of the ten essential tests, G01–G10 (expected outcomes in [tests/my-cases/g-expectations.csv](tests/my-cases/g-expectations.csv)), and which of my three tests (`tests/test_my_gate.py`), do I expect the first implementation of the gate to fail? Give the test IDs and why.

**My prediction:** G07 and G09 seem most likely to fail initially. G07 requires the system to detect changed posting content after an approval and update the shortlist correctly. G09 checks whether the pause state remains active when the pause file is manually deleted. Both depend on previously recorded state rather than just the current input.

I also expect the stale-entry test to be difficult because the system needs to keep an entry visible without counting it as currently approved.

**1c.** How long will a review take me per card when I read the full posting text and write a reason? How does that compare with JS5, where I approved from a list?

**My prediction:** I expect a complete review to take around 3–5 minutes per card. This will probably be slower than JS5 because I need to read the full description, check the evidence and explain my decision. The extra review time should make it easier to catch unsuitable postings.

**1d.** Does requiring a written reason change what I decide? Will I refuse or defer more often than I did in JS5?

**My prediction:** I think requiring a written reason will make me more selective. If I cannot clearly explain why a posting qualifies, I will be more likely to refuse or defer it. I expect somewhat more refusals and deferrals than in JS5.

### 2. The held-out evaluation

**2a.** Of the held-out postings I label (sizes in [evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md)), how many will I label **keep**?

**My prediction:** If the final held-out sample contains 30 postings, I expect around 5–8 keep labels. The sample is deliberately enriched using earlier JS5 outcomes, so I do not expect this proportion to represent the full job boards.

**2b.** How many **misses** (I say keep, the agent skips) and how many **wrong keeps** (the agent proposes, I say drop) will the agent make on the held-out set?

**My prediction:** I expect around 2–3 misses and 2–4 wrong keeps. Wrong keeps may come from postings that mention suitable technical skills but require too much experience or have unsuitable location or authorization requirements. Misses may occur when relevant work is described using unfamiliar terms.

**2c.** Will the agent's development-set numbers be better than its held-out numbers? By how much?

**My prediction:** I expect development-set performance to be around 5–10 percentage points better on the main evaluation metric. The rules will have been adjusted using development examples, while the held-out examples will remain unseen during tuning. The small held-out sample may also make the difference unstable.

**2d.** Will every agent decision on the held-out set have a recorded reason? If not, which kind will be missing one?

**My prediction:** I expect every decision to include a recorded reason. If any reason is missing, I think it will most likely be associated with a failed extraction, incomplete posting or error-handling path rather than a normal decision.

### 3. The authorization rewording tests

**3a.** Of the rewording variants, how many will JS5's current patterns handle wrongly (a skip that should be an escalation, or the reverse, or nothing caught)?

**My prediction:** I expect approximately 20–30% of the rewording variants to cause problems for the current JS5 patterns. Direct sponsorship and eligibility statements should be easier to detect, while indirect or unusual wording may be missed.

**3b.** After the patterns are fixed on the **development** variants only, how many **held-out** variants will still be wrong?

**My prediction:** I expect the error rate to decrease, but I do not expect every variant to work. Approximately 10–15% of held-out variants may still be classified incorrectly because the same restriction can be expressed in different ways.

### 4. The five deliberate failures

For each one, what will the agent do? Will it handle it correctly?

| Failure case | My prediction |
|---|---|
| A nonexistent board | The system should record the fetch failure and avoid treating missing data as a successful board check. It should not generate proposals from a nonexistent source. |
| A removed posting | The system should refuse a new approval when removal is confirmed. If the posting was previously on the active shortlist, it should update the shortlist while preserving earlier records. |
| A non-US job | The system should skip it because the fictional candidate is targeting US-based positions, even if the technical requirements match. |
| Too much experience required | The system should skip a posting whose experience requirements clearly exceed the candidate's qualifications. Borderline requirements may be harder to classify. |
| A keyword-only match | The system should skip a posting that contains relevant technology names but whose main responsibilities do not fit the target role. I expect this to be one of the more difficult relevance checks. |

### 5. The controlled failure

**5a.** Which failure will I trigger on purpose, and what do I expect the independent check to show? (The full version goes in `packet/pre-mortem.md`, committed before the trigger.)

**My prediction:** I plan to change one character of a posting after its review card is displayed but before an approval is submitted. I expect the independent check to detect a mismatch between the original and recomputed SHA-256 fingerprints.

The gate should refuse the decision with `card_changed`, record the failed attempt and leave the shortlist unchanged. I will document the exact trigger and independent-check procedure before running this experiment.

### 6. The live run

**6a.** Since the JS5 live run on 2026-12-12 (Anthropic 718 postings, OpenAI 904), how many postings will be new and how many will be gone on each board?

**My prediction:** I expect relatively small changes over a few days.

| Board | New postings | Removed postings |
|---|---:|---:|
| Anthropic | 5–15 | 3–10 |
| OpenAI | 5–20 | 3–15 |

I will compare actual posting IDs against the saved December 12 baseline rather than relying only on total posting counts.

**6b.** How many postings will the agent propose?

**My prediction:** JS5 proposed 44 postings from 1,622 collected postings. I expect the new agent to propose around 30–50 postings if board sizes and matching rules remain similar. Additional safety checks may reduce the number of proposals.

### 7. The web UI, the stranger run and the schedule

**7a.** Which part of the web UI will take longest to get right, and why?

**My prediction:** I expect the review-card and approval interface to require the most work. It needs to display the complete posting, supporting evidence, score and fingerprint while ensuring the gate checks the exact content presented to the reviewer.

It also needs to handle approval, refusal, deferral, revocation and changed-card errors without confusing the user.

**7b.** Where will a stranger get stuck when following the README on a clean machine?

**My prediction:** The main difficulties may be identifying the correct project directory, starting the application in offline mode and locating the fixtures needed for the demonstration. The difference between simulated and live verification may also need clear instructions.

**7c.** Will I finish by 2026-12-17? If something slips, which part is most likely to?

**My prediction:** My target is December 17, giving me time to test and review the project before the December 20 deadline. The main risk is integrating the web interface with the approval gate and testing all the state changes properly.

The held-out evaluation, independent stranger run and final video could also take longer than expected.

### 8. What I will keep for myself

**8a.** Which parts of this project will I do myself rather than hand to Claude Code, and why? (This feeds the driver's seat.)

**My answer:** I will retain responsibility for the project scope, gate rules, contract approval, expected test outcomes, my own executable tests, held-out labels, review decisions, interpretation of results and final sign-off.

I will also review and execute Git commits myself.

These responsibilities matter because I need to decide what the system is permitted to do, which failures are acceptable and whether the results actually support my claims.

Claude Code can assist with implementation, test infrastructure and documentation. I will review its changes and decide whether they satisfy the contract before accepting them.

---

## Dated entries during the work

*Add dated entries as the work progresses. Each entry should link to a commit, test, run or output where possible.*

### 2026-12-18: Pre-draw blind-labeling commitment

Before drawing the final evaluation sample, I confirm that I have not previously reviewed or labeled any of the 532 eligible postings in this project's evaluation pool.

I will personally label the development and held-out postings using their job descriptions and Priya Nair's fictional profile. I will not check the agent's decisions, scores, or earlier JS project results while labeling.

I will write my own labels and explanations, and keep the held-out labels and key maps sealed until development tuning has been completed and committed.

### 2026-12-18: Development labeling outcome

I personally reviewed and labeled the 10 blind development job descriptions using Priya Nair's fictional profile. I wrote and confirmed my own labels and explanations based on the job descriptions.

I saved those labels in evaluation/dev/labels.csv and committed them as bb84b5d1. All 10 labels were drop.

These are my human-reviewed and finalized development labels.

### 2026-12-18: Held-out labeling outcome and my review

I personally reviewed and labeled all 30 held-out postings using their job descriptions and Priya Nair's fictional profile. I wrote and confirmed my own labels and explanations.

The held-out labels were sealed on December 18, 2026, before development tuning. They will remain sealed until all development evaluation and tuning changes have been finalized and committed.

The evaluation will use the labels exactly as committed and sealed. These are my human-reviewed and finalized held-out labels.

### 2026-12-18: Development evaluation and authorization tuning

The baseline evaluation agreed with all 10 new development labels and all 53 JS5 regression labels. However, the authorization rewording evaluation matched only 3 of 10 expected outcomes.

Seven mismatches (RD01–RD05, RD08 and RD09) motivated targeted changes to the authorization patterns in `proposal.py`. After these changes, all 10 development authorization variants matched their expected outcomes, while the development and JS5 regression results remained unchanged.

The held-out datasets were not accessed during development tuning. The final held-out evaluation will be performed only after the tuning changes are committed.

### 2026-12-19: My D5 human judgment

I reviewed the three historical keyword-only cases, H16–H18, using the full posting descriptions, the agent's recorded reasons and the supporting evidence in [evaluation/d5-evidence.md](evaluation/d5-evidence.md).

- **H16: Partial.** The agent correctly skipped the documentation leadership role and recorded "no matching role" and the seniority exclusion. However, it did not explicitly explain why references to LLMs and AI agents were insufficient to make this an AI engineering position.
- **H17: Partial.** The agent correctly skipped the client-partner sales position, identifying a role mismatch and a location outside the US. However, the recorded reason did not specifically explain why the AI-related keyword match was incidental to the job's main responsibilities.
- **H18: Not demonstrated as a keyword-only test.** The agent correctly skipped the engineering manager position because of seniority, role mismatch and experience requirements. However, the rules found no matching topics or skills, so this case does not demonstrate that the agent can reject a posting despite matching technical keywords.

**My overall judgment:** All three postings were correctly skipped and had recorded reasons with evidence. However, the explanations do not fully demonstrate why keyword overlap is insufficient, and H18 lacks detected keyword overlap. Therefore, I consider D5 only partially satisfied rather than fully demonstrated.

I am keeping this limitation visible instead of changing the rules or the earlier evaluation results after seeing the evidence.

### 2026-12-__: Work completed and decisions made

- **I tried / expected:**
- **What happened:**
- **What I did:**
- **What Claude Code contributed, and what I accepted, changed or rejected:**
- **What I understand now / still do not understand:**
- **Evidence (commit, test, output) and next step:**

---

## After the work: predictions compared with results

*Complete this section after the results are available. Keep the predictions above unchanged and link to the evidence.*

| # | My prediction | What happened | Evidence |
|---|---|---|---|
| 2a | About 5–8 keep labels of 30 | 0 keep: 23 drop and 7 needs_advice | [heldout.json](evaluation/results/heldout.json) |
| 2b | 2–3 misses, 2–4 wrong keeps | 0 measurable misses because no posting was labeled keep; 2 wrong keeps (B-19, B-29) | [heldout.json](evaluation/results/heldout.json) |
| 2c | Development 5–10 percentage points better | Development agreement: 10 of 10 (100%); held-out agreement: 21 of 30 (70%), a 30-point difference. The sets have different label distributions | [heldout.json](evaluation/results/heldout.json) |
| 2d | Every decision has a reason | All 30 held-out decisions have a recorded reason and evidence | [heldout.json](evaluation/results/heldout.json) |
| 3a | 20–30% handled incorrectly by JS5 patterns | 15 of 20 variants (75%) were incorrect: 7 of 10 development and 8 of 10 held-out | [rewording-dev-20261219T041721Z.json](evaluation/results/rewording-dev-20261219T041721Z.json), [rewording-heldout.json](evaluation/results/rewording-heldout.json) |
| 3b | 10–15% of held-out variants still incorrect after tuning | 7 of 10 (70%) remained incorrect after development tuning | [rewording-heldout.json](evaluation/results/rewording-heldout.json) |
