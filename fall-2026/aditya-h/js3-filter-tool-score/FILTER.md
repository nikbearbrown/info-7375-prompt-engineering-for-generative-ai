# FILTER — Job-Search Agent 3: the filter and the evidence rules, written before the build

**Author:** Aditya Hasija · **Written:** 2026-11-30, before any JS3 code · **Filter version:** `filter-v1.2` (see the change record)

**Provenance:** Aditya chose, in the Claude Code chat on 2026-11-30:
- the role words: the JS1 five plus Aditya's JS2 additions (growth manager, business analyst, AI product);
- the keep rule: score ≥ 4 and US;
- the abstention cases: no posting text, and experience unclear;
- the tool capability: `score_posting`.

Claude Code drafted the text, the per-rule reasons, the topic-word groups and the wrong versions from those answers, and checked which text fields each job board returns. **Approval:** Aditya approved this in chat ("Approved") on 2026-11-30, before any JS3 code.

**Started from:** my JS2 collector (`../js2-loop-tools-diff/`, copied into `jobwatch2/` here so this folder runs on its own) and my JS1 rule `title-us-v1`. I also used Lectern's `keywords.json` / `audit_rejects.py` (`fall-2026/nik-bear-brown/lectern/`) as a reference for two ideas: the filter as a document that records every change, and a uniform random sample of rejects plus near-misses. No Lectern code is copied.

## 1. The filter (`filter-v1.0`)

A posting from the collection is scored on three fields only: its **title**, its **location fields**, and its **posting text**.

| part | rule | points | reason (one line each) |
|---|---|---|---|
| **Role words** (title only; v1.2 adds `product management`, `product program`, `product engineer`) | the title contains, as a phrase (no letter right before or after it), any of: `product manager`, `product analyst`, `product operations`, `product strategy`, `product owner` | **3** | JS1's five product-family phrases; Maya's two jobs are PM titles. |
| | … or `growth manager` | 3 | Aditya's JS2 reflection: growth roles run product funnels, which matches Maya's "funnel analytics" skill. |
| | … or `business analyst` | 3 | Aditya's JS2 reflection: an analyst path that uses Maya's SQL / Power BI skills. |
| | … or `ai product` (e.g. "AI Product Builder", "AI Product Lead") | 3 | Aditya's JS2 reflection: Maya's current title is "AI Product Manager". |
| | Role points are counted **once**, even if several role words match. | max 3 | A title isn't more relevant for repeating itself. |
| **Topic groups** (posting text only) | 1 point for each **group** with at least one word in the text (matched as a phrase, case-insensitive): | 1 each, **max 4** | Groups, not words, so synonyms ("AI", "LLM") can't stack points. |
| | **AI:** `AI`, `artificial intelligence`, `machine learning`, `LLM`, `generative`, `GenAI` | 1 | Maya's current role: AI product management. |
| | **Payments:** `payments`, `payment`, `fintech`, `billing`, `checkout` | 1 | Maya's NTT DATA role: payment platform. |
| | **Platform/API:** `API`, `APIs`, `developer platform`, `integrations` | 1 | Maya's bullet: "API-first payment integration workflows". |
| | **Analytics:** `SQL`, `analytics`, `funnel`, `experimentation`, `A/B` | 1 | Maya's skills: SQL, Power BI, funnel analytics. |
| | **Health/science:** `healthcare`, `life sciences`, `scientific`, `biotech` | 1 | Maya's profile target: healthtech and scientific software. |
| **US location** (required) | an office/country field is the US (Greenhouse `offices` = `US` / `US-…`; Ashby `addressCountry` = United States; Lever `country` = `US`), **or** the location text contains a US marker from JS1 (`US`, `USA`, `United States`, `Remote-US`, `New York`, `NYC`, `San Francisco`, `SF`, `Seattle`, `Chicago`, `Atlanta`, `Boston`, …) | gate | Maya lives in Boston and is open to US remote. If there's no US evidence, the posting is rejected with "location not US / unknown". |
| **Keep** | **a role word AND score ≥ 4 AND US** (v1.1) | threshold **4** | A role word alone (3) isn't enough; it also needs at least one topic that matches Maya's background. Topics alone never keep a posting: that is Aditya's chosen option, "a role word plus at least one topic word". |
| **Ranking** (shortlist order) | score descending, then `published` date descending, then posting id ascending | — | Deterministic: the same input always gives the same order. |

**Not part of the filter:** seniority words, salary and visa sponsorship (unchanged from JS1). Years of experience is **not** filtered on; it's handled as a *claim* in §2.

**Change record.** Every rule added, cut or rejected after measuring is logged here with a date, the measurement behind it, and a new version number. A rule is never changed silently.

| version | date | change | measured by |
|---|---|---|---|
| `filter-v1.0` | 2026-11-30 | initial | — (written before any data was run through it) |
| `filter-v1.1` | 2026-11-30 | **keep now requires a role word.** The v1.0 text "score ≥ 4 AND US" would keep a title with no role word whose text hits 4 topic groups (e.g. "Software Engineer" mentioning AI, payments, APIs, SQL and healthcare). That contradicts the option Aditya chose ("a role word plus at least one topic word"). | caught by `test_topics_without_role_rejected` and the ranking test, both written from Aditya's choice, **before any collected posting was filtered**. It was a transcription error in the gate, not a measured rule change. |
| `filter-v1.2` | 2026-11-30 | **added** role words `product management`, `product program`, `product engineer` | reject audit (`audit/REPORT.md`): Aditya judged #40 "Product Management, Research", #5 "Manager, Product Program Management" and #30 "Product Engineer, Cyber" worth Maya's time, and v1.1 rejected all three. Measured on all 2,736 postings: +1, +1 and +2 kept. Decided by Aditya. |
| — (rejected) | 2026-11-30 | **considered and rejected:** `product designer` (+29 kept), `strategy & operations` (+18), `program manager` (+100) | the same measurement. Aditya judged program-manager titles #9 and #17 not worth her time; +100 and +18 would mostly add titles like them, and +29 designer roles are a different job family for a PM persona. **Known cost:** #7 "Product Designer, Payments" and #42 "GTM Strategy & Operations" stay missed. Decided by Aditya. |
| — (measured, not changed in the filter) | 2026-11-30 | **false friend:** the `payments` group matched in **747 of 767** Stripe postings, mostly from Stripe's company description | `audit/REPORT.md`; the score experiment tests a candidate fix (points only for topics in role sentences) on the held-out labels |

## 2. Evidence rules (the source-grounded shortlist)

Every shortlisted posting gets a justification made of **claims**. Each claim is labeled against **the posting's own text and fields**, never against the résumé or any outside knowledge:

| claim | **supported** when | **contradicted** when | **insufficient** when |
|---|---|---|---|
| C1 "It is a product-family role" | a role word matched in the **title** | never: the title is the source | — (it couldn't be shortlisted without it) |
| C2 "It is in the US" | a US office/country field, or a US marker in the location text | every location field names only non-US places | none of the fields gives location evidence |
| C3 "The work involves ⟨topic⟩" (one claim per matched group) | the topic word appears in a sentence that **describes the role's work or requirements**: the sentence contains `you`, `you'll`, `you will`, `this role`, `responsib`, `experience`, `will own`, `will lead` or `will build` | — | the word appears **only** in sentences about the company, benefits or legal boilerplate. **This is "relevance is not entailment":** the word scored a point, but the text doesn't show the *job* involves it. |
| C4 "Maya's ~2–3 years of PM experience fits" | the text states a minimum of **≤ 4 years** ("2+ years", "3–5 years") | the text states a minimum of **≥ 5 years** ("5+ years", "8+ years of product management") | the text states no years requirement. Then the agent must say **"I cannot tell"** for this claim. |

**Abstention ("I cannot tell"):**
- **No posting text** (the body is empty or missing): the agent doesn't score the posting and doesn't reject it. It puts it in a separate **cannot-tell** list with the reason "no posting text". A score without text would be a guess dressed up as a number.
- **Experience unclear:** C4 is labeled **insufficient**, and the shortlist entry says "I cannot tell whether the experience requirement fits" instead of claiming a fit.
- In every other case the agent answers. A posting with **no location evidence** is **rejected** ("location not US / unknown"), not abstained. That was Aditya's choice; it's the JS1/JS2 behavior.

**Claude, when used (§4 of the README, the score experiment),** is held to the same rules. Its claims are labeled with this table. A Claude claim the text doesn't support is shown as unsupported, never repaired.

## 3. Expected sources

| board | system | fields the agent must see | if it's missing |
|---|---|---|---|
| `greenhouse/stripe`, `greenhouse/anthropic` | Greenhouse, fetched with `?content=true` | `title`, `location.name`, `offices[].name`, `content` (HTML, unescaped to text), `first_published` | no `content` → cannot-tell; no location → reject "location unknown" |
| `ashby/openai`, `ashby/notion` | Ashby | `title`, `location`, `secondaryLocations`, `address…addressCountry`, `descriptionPlain`, `publishedAt` | same |
| `lever/palantir` | Lever | `text`, `categories.allLocations`, `country`, `descriptionPlain` + `lists[].content` + `additionalPlain`, `createdAt` | same |

- **A board that fails to collect** is reported as "not collected" with its error. Its postings are **not** counted as rejected: they were never seen.
- **The JS2 demonstration boards** (`stripe-js2-bad`, `ramp`) are not in the JS3 collection.

## 4. Wrong versions (my tests must catch these)

1. **False-friend substring match.**
   - *What it does:* matches topic or role words inside other words, or for the wrong reason. Examples: `AI` inside "maintain", `API` inside "rapid", `SQL` inside "NoSQL", "product manager" in a body sentence like "partner with product managers".
   - *Why it looks right:* every true match still matches.
   - *Test:* fixed texts with expected group sets. "maintain rapid NoSQL" gives no groups; a body-only "product managers" mention gives no role points.
2. **Wrong ranking.**
   - *What it does:* sorts ascending, ranks by topic count alone (ignoring role points), or breaks ties by input order.
   - *Why it looks right:* the shortlist contains the right postings.
   - *Test:* a fixture with known scores and dates has an exact expected order, and the same order when the input is reversed.
3. **No-text posting rejected or scored.**
   - *What it does:* a posting with an empty body gets a score from its title alone (3, rejected) instead of "cannot tell".
   - *Why it looks right:* it's a tidy reject.
   - *Test:* an empty-body PM posting in the US must land in cannot-tell, not in rejects.
4. **Entailment collapse.**
   - *What it does:* C3 is labeled supported whenever the word appears anywhere in the text.
   - *Why it looks right:* the word *is* in the text.
   - *Test:* a posting whose only "payments" is in "Stripe is a financial infrastructure platform … payments" boilerplate must give C3(payments) = insufficient.

## 5. Where the numbers come from (filled in by the score report, as declared here)

- **Hand-set by Aditya on 2026-11-30, through the options chosen in chat:** role points 3, topic point 1 per group, topic cap 4, threshold 4.
- **Hand-set by Claude Code, in this draft, for Aditya's approval:** the C4 year cut-offs (≤ 4 supported, ≥ 5 contradicted) and the C3 role-sentence cue words.
- **Inherited from JS1:** the US markers and the phrase-matching rule.
