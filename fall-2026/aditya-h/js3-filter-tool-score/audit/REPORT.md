# Reject audit (Chapter 7) — filter-v1.1 on the 2026-11-30 collection

## What was audited

- **Collection:** `runs/20261201T003105Z-daac8f`, collected live on 2026-11-30 at 19:31 EST from 5 boards (Greenhouse stripe/anthropic, Ashby openai/notion, Lever palantir). That's **2,736 postings**, and every one had posting text.
- **The filter:** `filter-v1.1` kept **60**, rejected **2,676**, and marked 0 as cannot-tell. Of the rejects, 1,776 were "no role word in title" and 900 were "location not US / unknown".
- **The sample:** drawn by `audit/draw_sample.py` (seed `20261130`) and **committed before any verdict** (`9d2c9a36`). It has three parts:
  - **A.** 30 rejects drawn uniformly at random. This is the only part that supports a rate.
  - **B.** 15 closest calls: the 3 kept postings at exactly the threshold, 6 rejects with a role word, and 6 near-miss titles.
  - **C.** 10 kept postings drawn at random.
- **The hand verdicts** (`audit/sample.csv`, column `hand_verdict`) are **Aditya's**, given in chat on 2026-11-30. The rule was: "is this worth Maya's time? A product or product-adjacent role she could realistically apply to, in the US." Aditya applied it by judgment, *not* by the filter's rules.

## Results

| part | n | filter agreed with Aditya | filter wrong | which |
|---|---|---|---|---|
| A random rejects | 30 | 27 | **3** (false negatives) | #5 "Manager, Product Program Management", #7 "Product Designer, Payments", #30 "Product Engineer, Cyber" |
| B closest calls | 15 | 13 | **2** (false negatives) | #40 "Product Management, Research", #42 "GTM Strategy & Operations, Frontier" |
| C random kept | 10 | 10 | **0** (false positives) | — |

**The closest calls, in detail:**
- **Kept at exactly 4:** 3 of 3 were judged Y.
- **Rejected only for location:** 6 of 6 were judged N (London, Dublin, Toronto, Singapore). The US gate agreed with Aditya every time.
- **Near-miss titles:** 2 of 6 were judged Y, and the filter missed both.

## What the sample can honestly say

- **Rejects:** the filter missed 3 of 30 randomly drawn rejects. The point estimate is 10%, but **the 95% Wilson interval is 3.5%–25.6%**. Applied to all 2,676 rejects, that's **somewhere between about 93 and 686** rejected postings Aditya might have wanted. A sample of 30 can't narrow that range, so **"10% of rejects are misses" is not a measured rate**. This is an estimate with a wide interval, and it holds only for this collection, this day, and Aditya's judgment.
- **Kept:** 0 of 10 random kept postings were wrong. That doesn't show the kept list is clean: with n = 10, the 95% interval still runs from 0% to 27.8%.
- **Closest calls:** these were chosen on purpose, so they say *where* the filter fails (titles it doesn't know), not *how often*.
- **What one judge can't show:** a single labeler means no agreement rate exists. A different reader might call "Product Designer, Payments" a no for a PM.

## False friends (words that matched for the wrong reason)

1. **`payments` in Stripe's company description.** The `payments` topic group matched in **747 of 767** Stripe postings. **717** of them contain the same boilerplate sentence ("…use Stripe to accept payments…"), and for **300** the word appears *only* outside sentences about the role. That gives nearly every Stripe posting a free topic point.
   - **Consequence, measured:** *no* US role-word posting in the whole collection scored exactly 3. Every one picked up at least one topic point, so the "needs a topic word" half of the keep rule **never rejected anything**.
   - **Clearest single case:** "Staff Product Manager, Custom Objects" (`greenhouse/stripe:8315951`) was kept at exactly 4. Its only topic is `payments`, from the boilerplate (see `shortlist/SHORTLIST.md` #62).
2. **"product" inside "Production".** My own near-miss selection in `draw_sample.py` used a plain substring test on titles, so it pulled in #41 "Software Engineer, Internship - Production Infrastructure". The filter itself uses phrase matching and isn't affected. **The audit's sampling code had the false-friend bug the filter was tested against.** Noted, not fixed: it only changed which near-misses were shown.

## Rules added, cut, or rejected after measuring

These are recorded in the FILTER.md change record; every decision was Aditya's.

| rule | measured on all 2,736 | decision | reason |
|---|---|---|---|
| add `product management` | +1 kept (#40) | **added** (v1.2) | a precise fix |
| add `product program` | +1 kept (#5) | **added** (v1.2) | a precise fix |
| add `product engineer` | +2 kept (#30, "Senior Product Engineer, Education") | **added** (v1.2) | small and on target |
| add `product designer` | +29 kept | **rejected** | a different job family for a PM persona; #7 stays missed |
| add `strategy & operations` | +18 kept (mostly sales/marketing S&O) | **rejected** | mostly titles judged N; #42 stays missed |
| add `program manager` | +100 kept | **rejected** | Aditya judged program-manager titles #9 and #17 N |
| fix the `payments` false friend | — | **not changed in the filter**; tested as one change in the score experiment | measuring it needs labels this audit didn't use for tuning |

**After v1.2:** 64 kept. Of the 5 audit misses, 3 are fixed and 2 (#7, #42) are knowingly left.

**Caveat:** v1.2 was tuned on this same audit sample, so **re-scoring the audit sample with v1.2 is not evidence** that v1.2 is better. The held-out set (`audit/heldout.csv`, 30 postings, drawn before any rule change and labeled by Aditya without seeing any result) is where changes get measured; see `SCORE-REPORT.md`.
