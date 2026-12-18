# EVALUATION-FINAL — the held-out run

Run once on 2026-12-18T00:48:45+00:00 by Claude Code at Nishant U's request, with `python -m heldout.evaluate_final`. The labels are Nishant U's, committed before unsealing (commit `37d9ce5c`); answers.csv sha256 `e638b077fcb6…`. The sealed mapping matched SEAL.json (`9d2aa23acc86…`). The agent is `agent5.final_judge`: FILTER v2, then the evaluate skip checks. It judged each posting from its saved capture body (listed on 2026-12-17 counts as live); no new request was sent.

**No tuning after this.** Any change to the agent from here on is development; these numbers stay as they are.

## What this set can and cannot measure

All 20 of Nishant U's labels are **not fit**. So this held-out set **can only measure wrong keeps** (the agent keeping a posting Nishant U labeled not fit), **not missed fits** (the agent skipping a posting Nishant U would keep). It says nothing about whether the agent finds real fits. How the agent handles genuine fits is shown separately below, from development and known cases. Those are not held-out evidence.

## Confusion counts

Rows: the agent's verdict. Columns: Nishant U's label. A label maps to a verdict (fit and 'fit, sponsorship not stated' → keep; not fit → skip; unknown → defer).

| Agent \ label | fit | fit, sponsorship not stated | not fit | unknown | total |
|---|---:|---:|---:|---:|---:|
| keep | 0 | 0 | 0 | 0 | 0 |
| skip | 0 | 0 | 20 | 0 | 20 |
| defer | 0 | 0 | 0 | 0 | 0 |

**Agree: 20 of 20. Disagree: 0 of 20.**

By group: A 10/10 agree; B 6/6 agree; C 4/4 agree (A = the two new boards, the transfer test; B = new since 2026-12-12 on the three existing boards; C = untouched Instacart data-titled postings).

Which check produced each verdict (the first check that skipped it; FILTER rule in brackets):

| Group | Check | FILTER v2 | Postings |
|---|---|---|---:|
| A | filter | reject (F1) | 10 |
| B | filter | reject (F1) | 3 |
| B | location | reject (F1) | 3 |
| C | filter | reject (F2) | 1 |
| C | location | reject (F2) | 1 |
| C | location | reject (F3) | 2 |

16 of 20 were FILTER rejects under F1 (no target role word in the title). Agreement on postings that plainly sit outside the target roles is weak evidence. The set tests few borderline cases.

## Every disagreement

None.

## My guess vs the actual

Before the run, Nishant U guessed 2 of 20 disagreements, "mostly borderline roles with overlapping AI/ML skills" (CONTRACT-FINAL.md item 4). Actual: **0 of 20**.
Disagreement titles: none.

## Genuine fits — development and known cases, NOT held-out evidence

These postings were used while building the agent, or constructed for testing. They show how it treats postings judged as fits. They are **not** held-out results and are not counted above.

| Posting | Title | Source | Agent | Reason |
|---|---|---|---|---|
| `greenhouse:faire:8396231002` | Strategy & Analytics Senior Lead - Multiple Openings | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8610263002` | Senior Applied AI/ML Scientist - Compass  | JS3 audit: my_relevant=yes | skip | dead: the saved per-job check returned HTTP 404 |
| `greenhouse:faire:8618124002` | Senior Applied ML/AI Scientist - Search | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8660923002` | Senior Applied ML/AI Scientist - Search | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8801507002` | Senior Applied AI/ML Scientist - Brand Growth | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8804205002` | Senior Product Analytics Engineer - Ads | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8806617002` | Staff Data Infrastructure Engineer | JS3 audit: my_relevant=yes | skip | not verifiably live: memory status is 'unconfirmed' |
| `greenhouse:faire:8828560002` | Senior Finance Analytics Engineer | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8831888002` | Senior Applied AI/ML Scientist - Listing Quality | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8832899002` | Senior Applied AI/ML Scientist - Retailer Growth | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8833031002` | Senior Analytics Engineer - Retailer Growth | JS3 audit: my_relevant=yes; E11 (JS5 evaluation, expected keep) | keep | no skip check applied |
| `greenhouse:faire:8845103002` | Senior Applied AI/ML Scientist - Marketplace Quality | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8856357002` | Senior Applied AI/ML Scientist - Search Ranking | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8923085002` | Strategy & Operations Senior Lead | JS3 audit: my_relevant=yes | skip | FILTER v2 rejected it (F1) |
| `greenhouse:instacart:7778693` | Staff Software Engineer,  Data Governance & Foundations | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:instacart:7793089` | Senior Machine Learning Engineer, Operations Research | JS3 audit: my_relevant=yes; E12 (JS5 evaluation, expected keep) | keep | no skip check applied |
| `greenhouse:instacart:8234282` | Senior Software Engineer II - Ads Quality  | JS3 audit: my_relevant=yes | skip | not verifiably live: memory status is 'unconfirmed' |
| `greenhouse:instacart:8302177` | Insights Manager II, Retail Insights | JS3 audit: my_relevant=yes | skip | not verifiably live: memory status is 'unconfirmed' |
| `greenhouse:faire:9003` | Data Scientist | DELIBERATE-FAILURES F4 | keep | no skip check applied |

## Limits

- **20 postings, one labeler.** A difference of one posting is 5 percentage points. Nothing here estimates a rate for the wider job market.
- **Sizes set after the capture.** The sample was cut from 35 to 20 after the capture and after Claude Code had built and scanned the superseded 35-posting kit (heldout/RULES.md amendment). The 20 were drawn by rule only, with the same seed.
- **The Instacart leak.** Group C (heldout/pool_c.json) comes from Instacart postings already saved in the development memory. They were never touched by hand, but every one already had the FILTER v2 verdict 'reject' there, and the filter was built on these same boards. So group C is not independent of development (RULES.md).
- **Company shown.** The kit showed each posting's company name, so labels may carry what Nishant U already knew about Faire, Instacart and Poshmark.
- **A text quirk.** FILTER v2's HTML stripping drops text after a literal '<' in a posting (seen 2026-12-17). It was not fixed, and the run used the filter as it is.
- **Labels only of one kind** (see above): the set cannot show missed fits.
- **Liveness at capture time only.** Postings listed on 2026-12-17 count as live; no per-job check was made.
- **Known gaps going in.** DELIBERATE-FAILURES.md showed before this run that the agent has no seniority rule, and reads people-manager words in titles only.
- **No tuning after this run.** Any change to the agent from here is development, not held-out.

---

Re-rendered once on 2026-12-18 from the saved `heldout/evaluation-final.json`, without judging again: the run wrote "he" for Nishant U, and lacked the breakdown by check. The agent was not run a second time and no verdict changed.
