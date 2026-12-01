# What moves the score (Chapter 9)

## 1. Where every number comes from

| number / object | value | origin |
|---|---|---|
| role points | 3 | **hand-set**: Aditya's chosen option, 2026-11-30 (FILTER.md) |
| topic point per group | 1 | **hand-set**: Aditya |
| topic cap | 4 | **hand-set**: Aditya |
| keep threshold | score ≥ 4, plus a role word and US | **hand-set**: Aditya. The role-word requirement is v1.1, a transcription fix. |
| role words | 5 + 3 + 3 phrases | **inherited** from JS1 (5); **hand-set** by Aditya from the JS2 reflection (3); **chosen after measuring** on the reject audit (3, v1.2) |
| topic groups and their words | 5 groups | **hand-set** by Claude Code in the FILTER.md draft, from Maya's résumé, and approved by Aditya |
| US markers and the phrase-matching rule | — | **inherited** from JS1 `title-us-v1` |
| C4 cut-offs | ≤ 4 supported, ≥ 5 contradicted | **hand-set** by Claude Code, approved by Aditya |
| C3 role-sentence cue words | `you`, `experience`, `this role`, … | **hand-set** by Claude Code, approved by Aditya |
| audit and held-out seeds | 20261130, 20261201 | **hand-set** (dates) |
| Claude context length | 3,000 characters of text | **hand-set** by Claude Code (cost versus coverage) |
| Claude prompt p1 / p2 | `prompts/` | **hand-written** by Claude Code; p2 adds three rules taken from FILTER.md |
| model | `sonnet` (reported as `claude-sonnet-5-5`) | **inherited** from JS1/JS2 |

**Nothing here was fitted on labels.** No weight was learned. The closest thing to fitting is the three v1.2 role words, which were chosen by looking at the audit labels. That's why they're measured on the held-out set, never on the audit.

## 2. The measurement

- **Labels:** `audit/heldout.csv`, 30 postings. They were **drawn before any change was measured** (seed 20261201, commit `d1c6bdec`) and judged by Aditya without seeing any result: 10 Y and 20 N. None of them was in the audit.
- **Calls:** every Claude call was a fresh `claude -p` conversation from an empty folder, made on 2026-11-30 between 19:57 and 20:00 EST. Replies are in `experiments/results/*.jsonl`.
- **Recompute:** `python3 experiments/run_variants.py score` recalculates every number below from the saved replies.
- **Scoring:** a reply counts only if the validator accepts it, meaning valid JSON whose every evidence quote appears verbatim in the context Claude was given. Invalid replies count as disagreement.

| variant | **the one object changed** | agrees with Aditya /30 | Y found /10 | false Y | cannot_tell or invalid |
|---|---|---|---|---|---|
| filter-v1.1 | — (deterministic baseline) | 30 | 10 | 0 | 0 |
| filter-v1.2 | **the filter file**: +3 role words from the audit | 30 | 10 | 0 | 0 |
| filter-v1.2 + role-sentence topics | **the filter file**: topic points only from sentences about the role (a fix for the `payments` false friend) | 29 | 9 | 0 | 0 |
| **B-baseline** (Claude) | — (p1, title + location + text, sonnet, no tools) | 21 | 1 | 0 | 0 |
| prompt-p2 | **the prompt**: three explicit rules added | **29** | **10** | 0 | 1 invalid |
| context-title-only | **the context**: no posting text | 18 | 1 | 0 | 5 cannot_tell |
| setting-model-haiku | **a setting**: the model | 20 | 0 | 0 | 0 |
| tools-jobscore | **the tool list**: jobscore offered over MCP | 16 | 0 | 0 | 4 invalid |

### 2b. A validator artifact, corrected after the run

Two of the "quote not verbatim" rejections were my **validator's** fault, not Claude's: the posting text had a typographic apostrophe (`We’re`), and Claude quoted it with a straight one (`We're`). Validator v2 folds typographic marks to ASCII. It was test first: `test_typographic_apostrophes_and_dashes_fold` failed, then passed. I re-validated the **saved** replies (`python3 experiments/run_variants.py rescore-v2`, no new calls; output in `experiments/results/rescore-validator-v2.md`):

| variant | agree /30 as run (v1) | agree /30 re-validated (v2) | invalid v1 → v2 |
|---|---|---|---|
| B-baseline | 21 | 21 | 0 → 0 |
| prompt-p2 | 29 | **30** | 1 → 0 |
| context-title-only | 18 | 18 | 0 → 0 |
| setting-model-haiku | 20 | 20 | 0 → 0 |
| tools-jobscore | 16 | 17 | 4 → 3 |

The table in §2 shows the numbers **as run**. This table shows the same replies under the corrected validator. Neither changes any conclusion below.

## 3. What each change shows

- **The filter file (v1.1 → v1.2): no measurable difference.** None of the 30 held-out postings has one of the three new titles. **The held-out set can't show v1.2 is better.** It only shows v1.2 didn't make anything worse on these 30.
- **The false-friend fix costs a real Y.** Counting topics only from role sentences dropped "Product Manager, Enterprise Identity" (Aditya: Y): its only topic words were outside the role sentences. This is why the fix was **not adopted**. The false friend inflates scores, but removing it the obvious way hides a posting Aditya wanted.
- **The prompt: the largest effect measured.**
  - B found only **1 of 10** Y's. In its reasons it read "lives in Boston, open to US remote" as excluding onsite SF/NYC roles (verbatim, from one reply: "The role requires 3 days a week in SF or NYC (she is in Boston and wants US remote)"), and it rejected on years of experience.
  - p2 states that US or US-remote is enough and lists the role families, and it found **10 of 10** with no false Y.
  - The persona text didn't change. Only the instructions about how to read it changed.
- **The context (no posting text) made it worse** (18), and Claude chose `cannot_tell` 5 times. That's the abstention we'd want when the text is missing.
- **The setting (sonnet → haiku):** 20 versus 21, and 0 versus 1 Y found. **Within noise:** JS1's sampling showed about 1 flip in 20 repeated calls, and this is one sample per posting.
- **The tool list:** offering jobscore **changed behavior without being used**. Every one of the 30 server transcripts (`runs/mcp/claude/`) shows `initialize` and `tools/list` but **no `tools/call`**, yet agreement fell from 21 to 16, and 4 replies broke the JSON contract. That fits the tool definition changing the context Claude reads. I did not test *why*.

## 4. Honest limits

- **Thirty labels, one labeler.** One posting is 3.3 points of agreement. Only the prompt effect (21 → 29) is large next to that.
- **One sample per (variant, posting) pair.** Run-to-run variation wasn't re-measured here.
- **Single-object changes from one baseline.** No interaction was tested, e.g. whether p2 + haiku behaves like p2 + sonnet.
- **The held-out postings were stratified on filter-v1.1's decisions** (10 kept, 10 near-misses, 10 random), so agreement isn't a population rate.
- **The held-out labels are shaped like the filter.** Aditya's 10 Y's are exactly the 10 postings filter-v1.1 kept, and prompt p2's three rules restate the filter's role and US rules. So "p2 agrees 29–30/30" largely measures **agreement with labels that already agree with the filter**, not independent proof that p2 judges postings well. It does show the size of the baseline's disagreement: B's onsite and seniority reading of the persona really does differ from Aditya's. The deterministic filter scoring 30/30 here is near-tautological for the same reason.

## 5. Persistence is not proof of training

- **Nothing in this system was trained.** No weights were updated: every Claude call ran with `--no-session-persistence`, from an empty folder, as a fresh conversation.
- **Why p2's behavior persists:** if every future session behaves like p2, the reason is that **the prompt file changed**, and every call reads it again. The same goes for the filter file, the context builder and the tool list. A changed behavior that repeats across sessions shows that a *stored input* changed, not that the model learned anything.
- **The converse also holds.** When Claude Code saw the persona gap in jobscore and pointed it out, that didn't "teach" anything either. The fix exists because I edited the description, and a new session reads it.
