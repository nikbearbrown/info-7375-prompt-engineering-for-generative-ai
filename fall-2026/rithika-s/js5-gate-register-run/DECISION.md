# DECISION.md: decision and transfer reflection

Drafted with Claude (claude.ai, 2026-12-13) from the records cited below; the decision is mine.

## Decision: NARROW

For my own search, I would keep this agent as a **skip machine with a human gate**, and not as something
that tells me where to apply.

**Keep (the record supports it):**
- The filter plus pre-screen skips what I should not spend time on: 153 of 160 postings on the Dec 6 board
  (C1), and every evaluation posting (C2), with the reasons recorded per posting.
- The gate will not let a changed proposal ride on an old yes: a one-posting edit made the approval stop
  counting in both the gate (failed [2, 7]) and the standard-library verifier (predicate 2 FAIL) (C7, C8).
- Escalation works as a stop: all 7 kept postings on the real board went to a person, because relocation is
  the candidate's decision (REGISTER.md section 4).

**Drop or do not rely on, until fixed:**
- "This job is live": there is no live check; G1 is snapshot membership (O1 removed; AUDIT.md finding 5).
- "This proposal is the one the agent produced": the gate trusts the proposal file (AUDIT.md finding 1).
- "Sponsorship is available": G4 can only refuse on explicit "unable to sponsor" wording; silence is a flag,
  not a yes (`sponsorship_unstated`).
- The evaluation as proof of judgment: its expected outcomes are rule outputs, so 0 disagreements shows
  consistency, not that the gate agrees with a person (AUDIT.md finding 3).

**Why not ship:** on the real boards (Scale AI Dec 6, OpenAI Dec 8) the agent found 0 Boston or remote role
postings (C11), so it never produced one approvable posting for this persona. Every "it works" record for an
approval is SIMULATED. **Why not stop:** the skip and the stop are real, tested and cheap.

## Transfer

**One task I will hand to an agent more readily after this work:** recounting and cross-checking. Counting
postings, diffing two days, checking that a number in a summary matches the run record, and opening every
link in a packet. These are mechanical, the check can be written before the work, and a script fails loudly
(`tools/check_claims.py`, `tools/check_links.py`).

**One task I will keep practicing myself:** reading a posting for fit and deciding what a check really
proves. The fit labels changed when I checked the resume's dates (two "unsure" became "not fit"), and the
reviewer found three problems I did not predict, all in what my documents claimed rather than in the code.
Deciding which check is independent, and whether a record supports a sentence, stays with me.
