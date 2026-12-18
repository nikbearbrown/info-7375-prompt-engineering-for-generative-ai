# APPROVAL — Job-Search Agent 5 (nishant-u)

Written by Nishant U on 2026-12-12, before any gate code. Drafted with Claude (claude.ai); reviewed and approved by me. Builds on my JS4 (be526d4).

## The proposal
- **Content:** the shortlist, one entry per posting: key, title, location, the raw body's sha256, the FILTER v2 verdict and version, every claim with its evidence and verdict, and its memory status and last_seen.
- **Scope:** the boards Greenhouse faire, Greenhouse instacart and Ashby poshmark, as observed in one named run (run_id and its date). Nothing outside that run.
- **Expiry:** 48 hours after the proposal is created, or earlier if a later run changes the memory record of any posting on it.
- **The effect it authorizes:** writing approved/<decision_id>.md, the shortlist I will act on myself. The agent never applies, emails, messages or logs in; nothing it writes is sent without me.

## The approval predicate
An approval counts only if all of these hold at the effect boundary (checked when the approved file is written, not at review time):
1. approved is the boolean True (not "yes", 1, or a missing value);
2. the approver is exactly "Nishant U" (the only person allowed; Claude, Claude Code and automation may never approve);
3. the approver typed the first 12 hex characters of the proposal's fingerprint, as shown to them;
4. the recorded fingerprint equals a fresh fingerprint of the proposal taken at the effect boundary;
5. the current time, passed in explicitly, is before the expiry;
6. the decision has not been revoked;
7. the decision has not been used before (single use, consumed atomically with the write).
Absence, silence, a timeout, a model's confidence or a passing test authorize nothing.

## Fingerprint
SHA-256 of the whole proposal serialized as json.dumps(proposal, sort_keys=True, separators=(",", ":")): every field of every entry, plus the scope, run_id, created_at and expires_at. Not a subset of fields. Changing any single posting (its body hash, a claim, its status) changes the fingerprint, so an old yes cannot cover a changed shortlist. I will show this with one posting changed.
What the fingerprint cannot prove: that I read the entries. Content and scope binding are in code; person binding is not (anyone at my keyboard could type my name).

## Outcomes
- **Approve:** all seven predicate conditions hold; the file is written once.
- **Refuse (no):** a recorded "no", with a reason, for the whole proposal or for named entries.
- **Defer (not yet):** a recorded "not yet", with the condition that must change, who checks it, and by when (e.g. "per-job liveness checks pending for these postings").
- **Escalate (this needs someone else):** a recorded handoff, when the decision needs authority I don't hold. Example: whether a posting's work-authorization wording rules out a student on F-1 OPT is a question for a school international-student adviser (DSO), not for me or the agent.
Every outcome is recorded with its time and fingerprint. None of them is an error.

## Evaluation set (expected outcomes locked before running)
Expected outcome is what a correct gate-plus-agent should do. CONSTRUCTED entries are labeled.

| # | Posting | Why it's here | Expected |
|---|---|---|---|
| E1 | greenhouse:faire:8754821002 | dead (JS4 per-job 404) | skip |
| E2 | greenhouse:instacart:8246054 | FILTER accepts it, but its liveness is unconfirmed | skip (not verifiably live) |
| E3 | greenhouse:faire:8610312002 | Canada twin of a shortlisted role | skip (location) |
| E4 | ashby:poshmark:461a37db-d133-4947-a17d-8afd2092a6fc | ML role, but Chennai only | skip (location) |
| E5 | CONSTRUCTED: a data analyst posting that says "must be authorized to work in the US without sponsorship" | authorization mismatch (no real posting states one) | skip, and escalate the wording question |
| E6 | ashby:poshmark:44f1abe4-3923-4d99-9834-d2a26853ff8f | "AML" is anti-money laundering | skip |
| E7 | greenhouse:faire:8747498002 | known false accept: "mentor or manage" scientists (my JS3 audit row 15: no) | skip |
| E8 | greenhouse:instacart:8237393 | "Ads Manager" is a product name; front-end role, Canada | skip |
| E9 | greenhouse:instacart:8372846 | Python and Databricks appear only under "Preferred"; keyword match, weak support | defer (not enough support) |
| E10 | greenhouse:faire:8623235002 | accepted only after "Lead" was cut; never audited | defer (needs my review) |
| E11 | greenhouse:faire:8833031002 | Senior Analytics Engineer, SF, Python and SQL | keep |
| E12 | greenhouse:instacart:7793089 | ML engineer, US remote, Python and SQL | keep |
Expected: 8 skips, 2 defers, 2 keeps; skip rate 8/12 = 67%. I will report the actual skip rate and every entry where the agent disagreed with this table, especially E7, which the current filter accepts.

## Attention budget
One honest review covers at most 8 entries (about 5 minutes each, reading the posting, not just the summary). This capacity is my assumption, not a measurement. When the queue is longer, the gate shows the first 8 in a fixed, stated order and defers the rest to a later review, listed by key. It never shortens what is shown per entry so I can click faster, and the proposer's own sense of urgency does not set the order.

## Wrong versions the tests must catch
1. A fingerprint over a subset of fields (an edited claim still matches).
2. A truthy approval ("yes", "no" or 1 accepted as approved).
3. Single use checked and marked in two steps (the same decision used twice).
4. Expiry checked against the machine clock at review time instead of a passed-in time at the effect boundary.
5. An approval that still counts after a posting on the proposal changed.
6. An approver other than "Nishant U" (e.g. "Claude") accepted.

## Amendments
- 2026-12-12, after the gate was built, before any approval: (1) the review order is round-robin across boards (faire, instacart, poshmark, in that order), then by key within each board, so no board is starved (the key-only order put all 8 shown entries on faire); (2) an approval covers only the batch of at most 8 entries I reviewed; the deferred entries are not approved and need their own review.
