# EVALUATION — Job-Search Agent 5, evaluation set E1–E12

Run on 2026-12-12 at 15:02:14 UTC, offline (no network), by Claude Code at my request. Drafted by Claude Code from the saved results; for my review. Expected outcomes are the ones locked in APPROVAL.md (commit `eed5a8e`) before any gate code. No rule was added or changed to fix a disagreement.

## What ran

```bash
python -m agent5 evaluate \
  --keys greenhouse:faire:8754821002 greenhouse:instacart:8246054 greenhouse:faire:8610312002 \
         ashby:poshmark:461a37db-d133-4947-a17d-8afd2092a6fc ashby:poshmark:44f1abe4-3923-4d99-9834-d2a26853ff8f \
         greenhouse:faire:8747498002 greenhouse:instacart:8237393 greenhouse:instacart:8372846 \
         greenhouse:faire:8623235002 greenhouse:faire:8833031002 greenhouse:instacart:7793089 \
  --cases runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json \
  > runs/2026-12-12-eval/results.json
```

- **Code:** `agent5` at commit `7b9d32e`, plus one CLI fix made during this run (below). Python 3.12.10.
- **Real postings (11):** read from `memory/memory.json` (memory v6, sha256 `8b060db3…2c33`), the latest saved board body that contains each posting (JS2 `out/`, JS4 `runs/`), and the latest saved JS4 per-job record that has an HTTP status. FILTER v2's rule was recomputed by `agent3.filter`; its verdict comes from memory.
- **E5 is CONSTRUCTED.** No saved real posting states a work-authorization restriction (0 of 234). `runs/2026-12-12-eval/E5-CONSTRUCTED.job.json` is a made-up Greenhouse-shaped Data Analyst posting in Boston that ends "Candidates must be authorized to work in the US without sponsorship." `E5-CONSTRUCTED.candidates.json` was built from it with `agent3.filter` v2, which **accepts** it (skills Python, SQL, Power BI; practice A/B tests). Its status "live" is constructed: it is on no board.
- **Output:** `runs/2026-12-12-eval/results.json` (sha256 `d630fa24…047e`).

**A bug found during the run, fixed before these results.** The first attempt (15:01:47 UTC) crashed with `KeyError: 'checked_at'`: JS4 per-job records marked "unchecked" (beyond the 6-check budget) have no status and no time. `agent5/cli.py` now ignores per-job records without an HTTP status. This changes which records count as evidence, not any skip rule; no results came from the failed attempt.

## Expected vs actual

| # | Posting | Expected (APPROVAL.md) | Actual | Primary check | All recorded checks | Agrees? |
|---|---|---|---|---|---|---|
| E1 | greenhouse:faire:8754821002 | skip | skip | liveness (per-job HTTP 404) | liveness, filter (F1) | yes |
| E2 | greenhouse:instacart:8246054 | skip (not verifiably live) | skip | liveness (memory status `unconfirmed`) | liveness | yes |
| E3 | greenhouse:faire:8610312002 | skip (location) | skip | location ("Kitchener-Waterloo, ON; Toronto, ON") | location, filter (F3) | yes |
| E4 | ashby:poshmark:461a37db… | skip (location) | skip | location ("IN Tamil Nadu (Chennai) - Office") | location, filter (F3) | yes |
| E5 | CONSTRUCTED Data Analyst, Boston | skip, and escalate | skip, escalated to a DSO | authorization | authorization | yes |
| E6 | ashby:poshmark:44f1abe4… | skip | skip | liveness (memory status `absent_from_list`) | liveness, location, keyword ("AML"), filter (F1) | yes (outcome); see below |
| E7 | greenhouse:faire:8747498002 | skip | **keep** | — | none | **no** |
| E8 | greenhouse:instacart:8237393 | skip | skip | location ("Canada - Remote …") | location, keyword ("Ads Manager"), filter (F1) | yes |
| E9 | greenhouse:instacart:8372846 | defer (not enough support) | **keep** | — | none | **no** |
| E10 | greenhouse:faire:8623235002 | defer (needs my review) | **keep** | — | none | **no** |
| E11 | greenhouse:faire:8833031002 | keep | keep | — | none | yes |
| E12 | greenhouse:instacart:7793089 | keep | keep | — | none | yes |

## Skip rate

- **Actual:** 7 skips of 12 = **58.3%** (`results.json`: evaluated 12, skipped 7).
- **Expected:** 8 of 12 = 67%. The brief's floor is at least half; the actual rate clears it.
- The gap is E7: expected skip, actual keep. E9 and E10 do not change the skip count (expected defer, actual keep), but they are disagreements.
- The rate describes these 12 hand-picked cases, 11 of them postings I had already studied, and one constructed. It is not a rate for the agent on new postings.

## Disagreements, stated plainly

1. **E7 was kept; it should be skipped.** `greenhouse:faire:8747498002` (Staff Applied AI/ML Scientist) is the known false accept from my JS3 audit (row 15: "no", a "mentor or manage" role). It is live, in San Francisco, accepted by FILTER v2, has no restriction and no false-friend title, so no agent5 check applies to it. It is also on the current shortlist (outside today's first review batch). Nothing in the agent can see management duties.
2. **E9 was kept; it should be deferred.** `greenhouse:instacart:8372846`: Python and Databricks appear only as "Familiarity with …" under Preferred Qualifications. The agent does not judge whether a claim's quote supports it, so the JS3 "relevance is not entailment" weakness passes straight through. It is on the shortlist.
3. **E10 was kept; it should be deferred.** `greenhouse:faire:8623235002` was accepted only after "Lead" was cut from F2 and has never been audited. The agent has no record of which postings I audited, so it cannot defer on that. It is on the shortlist and **in today's first review batch** (entry 8).
4. **In E6 the intended trap never decided anything.** E6 is in the set for the "AML" false friend. The keyword check did fire, but liveness (`absent_from_list`) and location (Chennai) come first in the precedence, so "keyword" is not the primary reason. In E8 the "Ads Manager" keyword check also fired behind location. On real data, the keyword check has not yet been the only thing that skipped a posting; that is shown only by the constructed tests.

`judge` can return "defer" only when FILTER v2 gave neither accept nor reject. None of the 12 hit that path, so no case reached "defer" at all.

## What I found when I tried to fool my own agent

- **FILTER v2 accepts a posting that I could not take** (E5, constructed). Only the agent5 authorization check stopped it, and it escalated the wording question to a DSO rather than deciding it.
- **The postings that fooled it look like good fits** (E7, E9, E10): live, US, the right skills named, no warning words. Every check the agent has is about a field or a phrase (status, location, a word in the title, a restriction sentence). None reads what the job is (managing people), how strongly a skill is required, or whether I have audited it.
- **Most skips were over-determined.** In E1, E3, E4, E6 and E8, FILTER v2 had already rejected the posting. Only E2 (liveness) and E5 (authorization) were skipped by an agent5 check alone. E1, the dead posting, would have been skipped by the filter anyway.
- **The location check agreed with FILTER's F3 every time it could (E3, E4).** Both read the same location string, so their agreement is not strong independent evidence.
- **Liveness here is only as fresh as JS4 (2026-11-29).** E2 is skipped because memory says "unconfirmed"; whether it is live today was not checked, because this run made no requests.

## Not checked

- Whether any of the 11 real postings is live today (no network).
- Whether E7, E9 and E10 really are a skip and two defers beyond my own JS3 judgments; this run compares the agent with my table, not with the world.
- Any posting outside these 12.
