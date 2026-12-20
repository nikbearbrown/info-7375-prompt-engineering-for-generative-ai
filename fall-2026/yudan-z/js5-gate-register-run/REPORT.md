# REPORT — the supervised run of 2026-12-13

Yudan Zhou (@yudanzhou) · INFO 7375

Every sentence with a number carries a claim id. `CLAIMS.md` traces each id to its record and recomputes it (`python -m agent.claimcheck`); a claim with no record is marked unsupported and removed.

**The run.** Today's live run listed 1,426 postings across the four boards, 69 of them not in memory v2 **[C9]**. 127 postings that were listed on 2026-12-05 are gone from today's listing **[C10]**.

**The proposal.** The agent skipped 1,292 of the 1,426 postings it evaluated (90.6%) **[C1]** and put the top 10 in front of me. Of these, 8 returned 200 at their own API endpoint (not the page a person opens) and 2 (Ashby) were only in today's listing **[C4]**.

**The gate.** I refused the proposal (fingerprint `a5243cb60dc5`) at 21:02:34 UTC **[C6]**: item 1 needs a current Bachelor's student, item 4 is a finance role asking 2–4 years, and item 9 closed to applications on 2026-12-11. Changing one title in the proposal made the gate refuse it as "proposal changed" **[C7]**, and Claude could not record a decision **[C8]**.

**Trying to fool it.** Of the 17-case evaluation set, 15 were skipped or escalated **[C2]**. Two fixtures fooled it: a commission-only sales job with a keyword-stuffed title, and a "no sponsorship" sentence in wording the filter does not know **[C3]**.

**The controlled failure.** A proposal built from memory, with one dead posting planted in it, was refused, and the planted posting's own URL returned 404 **[C5]**. The lookup was not what decided it: the proposal was also refused because it was not built from a live run, and the planted posting failed two other rules (FAILURE §4).

**Privacy.** A regex search found no e-mail address in today's parsed posting texts (names and phone numbers were not searched) **[C11]**. The test suite passes **[C12]**.

**What the gate itself added.** Almost nothing on today's real data: of the 1,292 skips, only 1 was made by a JS5 rule alone; the rest were filter v4 (AUDIT-NOTE #16). The gate's value today was the refusal I made, not its rules.

**Removed from this report** (see `CLAIMS.md`): "every shortlisted job is live" (no record supports it) and "456 postings are gone since 2026-12-05" (the record says 456, but it counts already-gone postings again).
