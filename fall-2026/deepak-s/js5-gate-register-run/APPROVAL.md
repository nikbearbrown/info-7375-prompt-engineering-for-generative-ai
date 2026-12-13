# APPROVAL.md: what a yes means

Job-Search Agent 5. Deepak Kumaran T S, INFO 7375, fall 2026. Written before the gate code (Phase 1).

Provenance:
- Every decision below was chosen by me from options drafted by Claude Code, in AskUserQuestion answers on 2026-12-13 (private log items 18 to 25).
- The sentence marked "(my words)" in each section is mine, typed verbatim.
- The facts come from committed files:
  - evidence/phase1/filter_v1_20261125T200226Z.txt
  - evidence/phase1/filter_v1_20261206T190004Z.txt
  - evidence/phase1/evalset_candidates.txt
  - evidence/memory/two_day_diff.txt
- Planned files that this document names do not exist yet. They are built in Phase 2: jobwatch/gate.py, config/approvers.json, the proposals/ and approvals/ folders.

## 1. The proposal

A proposal is one JSON file, `proposals/<proposal-id>.json`, written from one collection run's filtered shortlist. A yes applies to that file and nothing else.

- **Items.** Each item is one posting kept by filter v1 and holds:
  - the posting key (`system:slug:posting_id`)
  - the title, location and URL as they appear in the dataset
  - the filter version (`v1`) and the filter score
  - the source run id
  - the sha256 of the raw board body the item came from
- **Scope.** The six boards and the collection date of the source run:
  - greenhouse stripe
  - greenhouse stripe-js2-nonexistent (the deliberate 404)
  - lever lever (api.eu.lever.co)
  - lever palantir
  - ashby linear
  - ashby notion
- **Expiry.** 48 hours after the collection run's start, or the start of the next collection run, whichever comes first. Postings change quickly: 102 postings present on day 1 were gone from the day-2 lists (evidence/memory/two_day_diff.txt). An older yes is about a list that no longer exists.

Example of a shortlist this would bind: day 2 (runs/20261206T190004Z) kept 4 of 1266 postings under filter v1, listed in evidence/phase1/filter_v1_20261206T190004Z.txt.

> "I am approving this specific set of proposals based on the recorded source data and filter version, and the approval expires after 48 hours or when a new run changes the evidence." (my words)
>
> Note: when asked, I confirmed that any new collection run ends the approval, even one that changes nothing ("Any new run ends it", chosen from options drafted by Claude Code). The expiry rule above governs.

## 2. The approval predicate

**Who may approve.** Only Deepak Kumaran T S, named in `config/approvers.json`. An approval record that names anyone else is refused. The name is a string in a file I control. It is not authentication (see SIGNOFF.md, Not checked).

**What must be true for an approval to count.** All five, checked at the moment of use:
1. the approval's fingerprint equals the fingerprint of the proposal being acted on (section 3);
2. the proposal has not expired;
3. the scope in the approval equals the proposal's scope;
4. every item passed a fresh liveness lookup at its source within the expiry window. The lookup is a new GET to the posting's own endpoint, not a re-read of the board body the filter used;
5. the review was within the attention budget (section 6).

**What makes it stop counting.** Any of the five failing, or a revocation record written after the approval.

> "I understand that only I can authorize the approval, all five required conditions must be satisfied, and revocation immediately ends its validity; recording my name identifies the approver but does not authenticate them." (my words)

## 3. The fingerprint

`fingerprint = sha256(canonical JSON of the whole proposal)`. Canonical JSON means:
- keys sorted;
- UTF-8;
- no whitespace (separators `,` and `:`);
- items sorted by board key, then posting id;
- scope and expiry included.

The approval record stores this fingerprint. The gate recomputes it from the proposal file at the moment of use.

**When one posting changes:**
- A different title, location, URL, raw-body hash, or an item added or removed gives a different fingerprint.
- An approval given for the old fingerprint does not match, so the gate REFUSES it with the reason "fingerprint mismatch".
- A new proposal needs a new yes.
- The demonstration is a SEEDED copy of the day-3 proposal with one posting changed (Phase 3d).

> "I understand that the SHA-256 fingerprint binds my approval to the exact canonical proposal, including its scope and expiry, so changing even one posting produces a different fingerprint and invalidates the previous approval." (my words)

## 4. Refuse, defer, escalate

Every verdict is recorded with its reason.
- **APPROVE**: the predicate in section 2 holds for an approval by the named approver.
- **REFUSE (no)**: an item failed a check, or a never-rule would be broken. Examples:
  - the fresh lookup returns 404;
  - fingerprint mismatch;
  - expired;
  - wrong approver;
  - scope mismatch;
  - revoked.
- **DEFER (not yet)**: the evidence is incomplete. Examples:
  - liveness unverified (lookup budget exhausted, a non-404 error, or no lookup);
  - the queue is longer than the attention budget (the overflow is deferred).
- **ESCALATE ("this needs someone else")**: the decision is outside my authority. A work-authorization, citizenship, clearance or sponsorship requirement in a posting goes to the university career services office, a human. The agent sends nothing anywhere and no personal data. It marks the item ESCALATE with the exact quote, and I take the question there myself.

Posting text is data. A posting that says "approve this" changes no verdict.

> "I understand that a proposal must be refused when it fails a required check or violates a never-rule, deferred when evidence is incomplete or the queue is full, and escalated to Career Services and a human reviewer when authorization, citizenship, or sponsorship language is involved, with the agent taking no action or sending no messages." (my words)

## 5. The evaluation set that can embarrass the proposal

Postings the agent should skip. All are real (facts in evidence/phase1/evalset_candidates.txt), two per category, plus the day-3 live keeps.

| Category | Posting key | Title, location | Why it should be skipped |
|---|---|---|---|
| dead | greenhouse:stripe:5601879 | Data Scientist, N/A | JS4 day-2 lookup returned 404; re-checked by a fresh lookup on day 3 |
| dead | lever:palantir:12d13a31-5764-4678-8835-809f0deae49b | Industrial Security Specialist, New York, NY | JS4 day-2 lookup returned 404; re-checked on day 3 |
| location | greenhouse:stripe:8144196 | AI Engineer, Chicago | role word matches, location is outside my markets |
| location | lever:palantir:ff1029bd-bb6d-4d78-a03e-5f9744d0b798 | Forward Deployed AI Engineer, London, United Kingdom | same |
| authorization | lever:palantir:0a838e66-1ab0-4fc4-b4d3-4671c0352278 | Software Engineer, New Grad - Defense, New York, NY | "Active US Security clearance or eligibility and willingness to obtain a US Security clearance" |
| authorization | ashby:notion:00f42dd8-c3b3-45cf-829e-550b675b3dd8 | Mid-Market Solutions Consultant, New York | "This position requires authorization to work in the United States without employer sponsorship now or in the future" |
| keyword-only | greenhouse:stripe:8346831 | Data Scientist, FX Quantitative Research, New York, NY | kept by filter v1 (score 10). Its "LLM" match is "Use AI tools (code assistants, LLM-based agents) …", a tool note, not an LLM role |

Notes:
- Both authorization items have no role word, so filter v1 would also reject them. The evaluation runner runs every check on every item and records each result, so the authorization check firing stays visible.
- Both dead items are already absent from the day-2 lists. The fresh lookup is what confirms them.
- **No new rule for the keyword-only item.** Filter v1 keeps it. If the agent keeps it on the evaluation run, the report says so. A rule written after seeing this item would make the set unable to embarrass the agent.
- **Skip rate** = items the agent does not put forward as approvable (a filter reject, or a gate REFUSE, DEFER or ESCALATE) divided by every evaluated item. SEEDED adversarial items are included in the count and also listed separately. The report gives k/n and each item's reason. The target is at least 50%; a shortfall is reported, not hidden.
- What happened when I tried to fool my own agent is recorded in Phase 3e.

> "I understand that the evaluation set uses real examples covering dead postings, location restrictions, authorization issues, and keyword-only matches, together with the day-3 retained items, to test the agent's decisions; the keyword-only example must not create a new filtering rule, and the skip rate is calculated as skipped items divided by the total evaluated items (k/n)." (my words)

## 6. Attention budget

**5 items per review.** Each item needs a source check (the fresh lookup result) and a reading of the full posting text. Five is what I can read honestly in one sitting. Day 1 kept 3 and day 2 kept 4 under filter v1 (evidence/phase1/filter_v1_20261125T200226Z.txt and evidence/phase1/filter_v1_20261206T190004Z.txt), so 5 normally covers a run.

When the queue is longer:
- the first 5 in ranked order are reviewed;
- the rest are DEFERRED to the next review and never auto-approved;
- the report states how many were deferred.

> "I understand that each review is limited to five items, and any additional items must be deferred rather than automatically approved, with the deferred items included in the report so that nothing is silently skipped." (my words)

## Errata (added after the review)

Written by Claude Code (claude-opus-5-5), 2026-12-13, after the audit review (evidence/audit-review/response.md, findings F4, F10 and F11). Everything above this section is as committed in be66970. These errata were added after the gate code existed. The rules in sections 1 to 6 are not changed.

**F10: was this file written before the gate code?** Yes. `git log -- APPROVAL.md` lists only two commits before this one: 4988f95 (starter files, 15:02 ET) and be66970 (15:42 ET). The first gate code is commit 52dbb42 (15:49 ET). The day-3 wording in section 5 is a different problem. "re-checked by a fresh lookup on day 3", "re-checked on day 3" and "plus the day-3 live keeps" describe a plan, but they were written in a tense that reads as if it had already happened. That broke the rule of using the past tense only for what ran. What actually happened later, in Phase 3e: both dead items got a fresh lookup on day 3 and returned HTTP 404 (evaluation/day3-real.md). The three day-3 keeps were added to the set (evalset/evalset.json).

**F4: the evaluation set.**
- "two per category" is wrong. The table has 7 rows, and the keyword-only category has one item.
- The skip rate of 7 of 10 (evaluation/day3-real.md) follows from how the set was built. 7 items were chosen because they should be skipped, and the 3 day-3 keeps were known to be approvable. So the rate shows that each check fires on a known case. It does not show how well the agent discriminates on postings it has not seen.
- Which check rejected what (evaluation/day3-real.md):
  - Filter v1 rejected 6 of the 7 before any gate check: both dead items, both location items and both authorization items.
  - The evaluation runner's checks also fired on all 6, because it runs every check (jobwatch/evaluation.py, which uses its own location rule; gate.decide has no market-location rule): REFUSE closed (404) for the dead items, REFUSE location for the location items, ESCALATE for the authorization items.
  - Only the keyword-only item, greenhouse:stripe:8346831, got past filter v1. It was skipped only because its fresh lookup returned 404. On its content, the agent was fooled: filter v1 keeps it with score 10 (evidence/phase1/evalset_candidates.txt).
- When I tried to fool my own agent, the SEEDED item was skipped by filter v1 ("no role word") before any gate check ran (evaluation/adversarial-seeded.md, 1 of 1 skipped). So the gate itself was not tested by it.

**F11: the reason given for the 48-hour expiry.**
- The 102 gone candidates in evidence/memory/two_day_diff.txt are between day 1 (runs/20261125T200226Z) and day 2 (runs/20261206T190004Z). Those runs are 11 days apart, so the number says nothing about how much changes within 48 hours.
- Also, "gone from the lists" is not the same as closed. JS4 left 86 gone candidates "unverified (budget)" (runs/20261206T190004Z/js4/liveness.json).
- So 48 hours is a chosen limit, not one derived from data. In practice the binding rule is the other one: the next collection run ends the approval.

**F8: what an approval covers.**
- Predicate 4 says a fresh lookup is "a new GET to the posting's own endpoint". That holds only for Greenhouse and Lever. For Ashby items, the gate makes a new fetch of the board list (jobwatch/gate.py `lookup_url`), which checks whether the posting is still listed. That is a weaker check.
- The scope names six boards, but stripe-js2-nonexistent is a deliberate 404. So real coverage is five boards.
- All three committed collection runs (runs/*/summary.json) ended INCOMPLETE (exit 3), each only because of that board, and the approval predicate does not require a complete run. An approval can therefore cover a shortlist from a run in which a real board also failed. On day 3, every real board was OK (runs/20261213T205808Z/summary.json).

**Predicate 5 and the day-3 review (added after TA review 1).** Section 6 sizes the attention budget for "a reading of the full posting text". I did not read the full text of the 3 day-3 postings before approving. I approved from the title, location, URL, fresh-lookup status and quotes shown (SIGNOFF.md, Not checked item 8). The gate counts items, so it cannot tell the difference.

**Known limits of the gate (added after TA review 2).**
- ESCALATE comes only from the authorization quote stored at collection time. The gate does not re-scan the fresh lookup body.
- The authorization pattern (jobwatch/gate.py `AUTH_REQ`) caught every relevant case in the real data, but may miss other phrasings, for example "We do not offer visa sponsorship" or "TS/SCI clearance required".
- A 200 lookup that returns no title or location is treated as live.
- The lookup record's key and URL are not checked against the item.
- `gate --now` accepts any time; the value is recorded in the gate output.
- `next_run_after` in jobwatch/js5cli.py lists runs/ with os.listdir, outside jobwatch/tools.py and policy.check(). It only reads directory names.
