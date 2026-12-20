# FILTER.md v1.3: Hemanth's change to R17, and what it did (Dec 16, 2026)

**The decision (Hemanth, verbatim):** "reject 4+ years, I don't have that much experience"

**Where it came from:**
- Reviewing the shortlist themselves (`review/hemanth-shortlist-review.md`), Hemanth dropped all 5 postings that asked for 4+ years.
- Before deciding, Claude showed two numbers:
  - 18 of the 66 candidates asked for exactly 4 years;
  - Hemanth's own JS3 labels on 4-year postings were split, 5 relevant and 5 not.
- Hemanth chose the rule anyway.

## Effect on the Dec 16 run (same responses, v1.2 vs v1.3)

| | v1.2 (`cb7dd8eb`) | v1.3 (`ad6476c6`) |
|---|---|---|
| skipped by the filter | 1,119 | 1,143 |
| queue (passed every check) | 66 | **48** |
| skip rate | 93.3% | **94.9%** |
| escalated | 3 | 2 ("Applied AI Architect, Democratic Partnerships" is now rejected by R17) |
| Hemanth's 5 keeps in the top 10 | 5 | **5** (ranks 1–5) |
| Hemanth's 5 drops in the top 10 | 5 | **0** |

**This flatters the change.** The rule was chosen from exactly these 5 drops, so "0 of 5 drops remain" is in-sample and proves only that the code does what was asked.

**The out-of-sample test:** v1.3 brings **5 postings Hemanth hasn't seen** into the top 10 (ranks 6–10). Hemanth's verdicts on them are in section 2.

**Effect on the eval set:**
- the not-proposed count went from 36 to **38 of 42**;
- keyword-only postings that got through went from 3 of 5 to **1 of 5**.

That improvement is a **lucky skip**: the two postings are now rejected for asking 4+ years, not because the agent learned anything about relevance. The fake postings are unchanged: 3 of 7 still get through.

## 2. Hemanth's verdicts on the 5 postings new to the v1.3 top 10

**Hemanth's reply (Dec 16, about 12:50 PM), verbatim:**

> 6 keep becoz relevant and AI, 7 keep becoz AI tech stack, 8 keep, 9 keep 10 keep coz research opportunities are great

| # | Posting (new in the v1.3 top 10) | Years asked | Hemanth |
|---|---|---|---|
| 6 | MTS, AI Products (Early Career – Industry), Perplexity | 1+ | keep: "relevant and AI" |
| 7 | AI Infrastructure Operations, Demand Planning, Anthropic | none stated | keep: "AI tech stack" |
| 8 | Research Engineer / Scientist, Pretraining, Anthropic | none stated | keep |
| 9 | Software Engineer, Infrastructure Security, Notion | none stated | keep |
| 10 | Research Engineer, Notion Labs | none stated | keep: "research opportunities are great" |

**Result: 5 of 5 unseen postings were ones Hemanth wants** (Wilson 95%: 57%–100%).

**What this does and doesn't show:**
- With 5 postings, the interval is wide. It shows v1.3 didn't fill the freed places with postings Hemanth rejects. It doesn't measure how many good 4-year postings the rule now hides, which the JS3 labels suggest could be about half.
- **This is also the first time the whole top 10 is a list Hemanth would keep:** the 5 earlier keeps plus these 5.

