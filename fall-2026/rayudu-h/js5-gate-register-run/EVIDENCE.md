# EVIDENCE.md: the tool evidence matrix (Chapter 11)

Every claim the agent makes about a posting that Priya would rely on, the check behind it, the failure that check catches, and why the check fails **differently** from whatever produced the claim.

The claims (S6) come from Claude: `claude -p`, `claude-sonnet-5-5`, one fresh call per posting, at most 10 per run (`js4/claims.py`). The checks (S7, S10) are code in `js4/checks.py` and `js4/reconcile.py`. They read the source: the raw JSON, the structured fields, and the posting's own sentences.

## The matrix

| Claim | Produced by | Check | Failure the check catches | Why it fails differently from the producer |
|---|---|---|---|---|
| **still live** | the notes ("listed" on an earlier day) | **S5:** Greenhouse job endpoint `GET /v1/boards/anthropic/jobs/{id}` gives 200 = live, 404 = gone. Ashby has no per-job endpoint on the allow-list, so absence from a full listing that passed the shrink guard gives the weaker **"gone (absent from listing)"** | memory saying "live" for a posting that's gone (**fresh is not true**) | memory records the past; the endpoint answers now, from the employer's system |
| **new** | S4: today's keys minus the notes' keys, from the parser (`providers.parse`) | **S10:** recount from the raw JSON with an **independent reader** (`checks.raw_ids`: `json.load`, the job ids, Ashby `isListed` filtered), and compare with the report and the trace | a miscounted or edited report; a parser that merges or drops jobs | it doesn't go through the parser or the report: it reads the raw file the run saved, by its SHA-256 |
| **location / remote** | Claude reads the prose | the **structured `location` field** (`checks.check_location`) | Claude calling a role "remote" because the text mentions remote teammates | the field is the employer's own data, not a reading of prose |
| **sponsorship** | Claude reads the prose and gives a quote | **code reads every sentence that mentions "sponsor"**: a negation means "no", an affirmation "yes", both means "conflicting" (`checks.sponsorship_in_text`, PLAN.md v2 R3) | a summary that keeps "we do sponsor" and drops "however, we aren't able to…" | a regex over sentences can't paraphrase; it sees the "not"/"aren't able" the model skipped |
| **pay** | Claude reads the prose | a **regex over the source text** for "$X–$Y" (`checks.pay_in_text`) | rounded, converted or invented numbers | it reads the digits as printed |
| **experience required** | Claude reads the prose | **FILTER.md R17's years reader** (code; ranges count by their lower bound) | a model missing or inflating "5+ years" | a different reader of the same text: deterministic code, the one that gates the filter |
| every quoted claim | Claude | the quote must be **verbatim** in that posting (`checks.check_quote`) | invented or borrowed quotes | string search, not a reading. **It proves only that the quote exists, not that it supports the claim (review R3)**, which is why the claims above also have content checks |

## The checks that ran (Dec 6, 2026, EST)

| Check | Run | Result |
|---|---|---|
| **S10 reconcile, with a planted error** (SEEDED) | `python -m js4 plant-error runs-js4/2026-12-06T223202-live-day2` copied the day-2 run and changed the report to say **99** new Anthropic postings; the trace and the raw file say **103** | **caught:** `greenhouse:anthropic new: report 99, recomputed 103`, and the same against the trace. Status: refused (`runs-js4/…-SEEDED-planted-error/reconcile.json`) |
| S10 reconcile, real runs | both runs (day 1 replay, day 2 live) | `ok`: every board's today / new / gone-candidates and the PLAN.md SHA-256 equal the independent recount |
| **S5 liveness** (live, day 2) | 8 Greenhouse job lookups (the per-worker budget) | **8 of 8 returned HTTP 404 → "gone"**. Example: `greenhouse:anthropic:5138042008` "Product Support Specialist", which the notes listed with last seen 2026-11-20 |
| **Sponsorship reader against Claude** (day 2) | 10 claims | **8 contradicted.** On 8 Anthropic postings Claude said **"yes"** while quoting "We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate." The reader finds both sides, so it says "conflicting". 2 verified ("not stated") |
| Pay regex against Claude (day 2) | 10 claims | 10 verified (e.g. Claude "$500,000 — $850,000 USD", regex $500,000–$850,000) |
| Experience reader against Claude (day 2) | 10 claims | 10 verified |
| Location field against Claude (day 2) | 10 claims | 10 verified |

**The most useful result.**
- The sponsorship claim is the one Priya, an F-1 OPT holder, would rely on most.
- The model got it wrong 8 times out of 10, **while quoting the very sentence that contradicts it**. A quote check alone would have passed all 8.
- These 8 claims are written to the notes as `contradicted`, never as fact (PLAN.md section 4).

## What this does not show

- **No check covers role fit or skills.** Those are FILTER.md's word matches, evaluated in JS3.
- **The location check knows only the structured field.** "Remote within the US" written in the text but not in the field would read as "other".
- **The pay regex reads the first range in the text.** A posting with two ranges (two levels or two cities) is checked against the first.
- **Ashby "gone" is only "absent from a listing".** No per-job endpoint on the allow-list could confirm it.
- **The shrink guard (PLAN.md v2 R5)** never fired in the real runs. It was then triggered on purpose (SEEDED, 11:07 PM): the day-2 Anthropic response cut to 3 jobs, replayed against a copy of the real notes (`runs-js4/2026-12-06T230757-replay-SEEDED-shrink-guard`).
  - Result: board **"unverified: 3 postings vs 666 in the notes"**, and **0 of the Anthropic memories changed**.
  - A unit test now covers it (`test_shrink_guard_stops_a_board_that_suddenly_shrinks`).
  - **Side finding:** both workers still wrote a new notes version with zero changes (4 → 6). The version moved though nothing changed. That's harmless, but it's noise in the history.
