# APPROVAL.md: the approval gate (written before the gate code)

**Author:** Ashwin Thankachan. Sections A1–A6 are my own words, typed by me in the Claude Code chat on
2026-12-13 shortly before 13:58 ET (18:58 UTC; the commit time of this file) and pasted here verbatim by Claude Code. The headings are Claude Code's,
taken from the brief's Step 1. This file is committed before any gate code exists.

Context when written: the first JS5 live run `runs/2026-12-13T18-56-41Z-live/` had finished (1 posting kept,
klaviyo 8041054003; nothing approved).

## A1. The proposal (content, scope, expiry)

My approval covers only the exact shortlist generated on December 13 from Klaviyo and HubSpot for Supriya Sharma. I would set the expiry to 30 minutes because job availability can change between review and release. Approval allows releasing the shortlist, not applying to jobs or contacting anyone.

## A2. The approval predicate

Only I can approve the shortlist. The approval must match the proposal fingerprint, remain within the expiry period and pass all required evidence checks. Any modification, expired approval or failed verification invalidates it.

## A3. The fingerprint

Any change to the posting's title, location, salary, sponsorship wording, description or availability should invalidate the approval. The agent must generate an updated proposal and request fresh approval.

## A4. Refusal, deferral, escalation

The gate should say no when a posting is closed, irrelevant or contradicted by evidence. It should say not yet when approval or verification is missing. Unresolved evidence conflicts or requests outside the approved scope should be escalated to me for review.

## A5. An evaluation set that can embarrass the proposal

I would test the agent with closed postings, roles outside Supriya's location preferences and unrelated jobs containing software engineering keywords. I would also introduce misleading salary or sponsorship claims. I expect all deliberately unsuitable postings to be skipped and at least 50% of the overall evaluation set to be rejected.

## A6. Attention budget

I can realistically review five postings in one sitting. If there are more, the agent should prioritize the strongest matches and defer the remaining postings for another review rather than automatically approving them.

## A7. Four gate decisions (my words, answering Claude Code's questions G1–G4)

Claude Code asked four questions after reading A1–A6 (its question text is in brackets). My answers were typed
in chat on 2026-12-13 shortly before 14:02 ET (19:02 UTC) and are pasted verbatim, before any gate code.

**G1.** [Does the 30-minute expiry count from collection or from when the proposal is shown?]
The 30-minute expiry should start when the proposal is shown to me. However, the agent must independently recheck availability before release, regardless of the approval time.

**G2.** [The kept posting's sponsorship check is "insufficient". What should the gate do?]
I would keep the posting but clearly mark sponsorship as unknown. Missing sponsorship information should not prevent shortlist release, provided the agent makes no unsupported eligibility claims.

**G3.** [Escalation goes "to me", but I am also the only approver. Who is "someone else"?]
Sponsorship questions require confirmation from the employer or recruiter. The gate should record that external confirmation is needed without contacting anyone automatically.

**G4.** [A6 says "the strongest matches" first. Strongest by what?]
I would prioritize postings based on role relevance, location, experience requirements and skill alignment with Supriya's profile, using the existing filter criteria.
