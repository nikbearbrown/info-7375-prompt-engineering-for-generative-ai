# FILTER.md v1.4 and the gate changes: the recovery from Hemanth's predicted failures (Dec 16, 2026)

**Hemanth's decision, verbatim:** "leave the signature limit, fix all the others". The details and the re-trigger are in [CONTROLLED-FAILURE.md, sections 3–5](../CONTROLLED-FAILURE.md) says: "## 5. The recovery Hemanth chose, and the re-trigger".

## Effect on the Dec 16 run (same responses)

| | v1.3, budget 10 (`ad6476c6`, approved 12:50) | v1.4, budget 15, Applied AI first (`c0514566`) |
|---|---|---|
| skipped by the filter | 1,143 | 1,142 |
| queue | 48 | 49 |
| skip rate | 94.9% | 94.8% |
| proposed | 10 | **15** |
| Applied AI postings proposed | 0 | **2** (ranks 1–2) |
| Hemanth's 10 approved postings in the list | 10 | **10** (ranks 3–12) |
| postings Hemanth hasn't seen | — | **5** (ranks 1, 2, 13, 14, 15) |

## Hemanth's verdicts on the 5 new postings

**Hemanth's reply (Dec 16, about 1:12 PM), verbatim:**

> 1. drop, coz 3+ years, 2 drop 3+years experience, 3 keep, 4 and 5 keep

Claude's reading, shown to Hemanth before the narrow: Hemanth numbered the five new postings 1–5, which are ranks 1, 2, 13, 14 and 15.

| Rank | Posting | Years asked | Hemanth |
|---|---|---|---|
| 1 | Applied AI Architect, Commercial | 3 | **drop**: "3+ years" |
| 2 | Applied AI Architect, Startups | 3 | **drop**: "3+years experience" |
| 13 | Integrations Engineer, GTM Systems | none stated | keep |
| 14 | Product Engineer, Finetuning | none stated | keep |
| 15 | Legal Operations Engineer | none stated | keep |

**What this shows:**
- **H5 worked as designed:** the Applied AI postings now reach Hemanth.
- **But Hemanth drops them for experience:** both ask for 3 years, which is under v1.4's cut-off of 4. So Hemanth's real limit at review is lower than the rule: today they kept every posting asking 2+ years or nothing, and dropped every 3+ and 4+ one.
- That's a candidate for R17 = 3. It is **not** applied, because Hemanth hasn't decided it. It's listed under "Not checked".

