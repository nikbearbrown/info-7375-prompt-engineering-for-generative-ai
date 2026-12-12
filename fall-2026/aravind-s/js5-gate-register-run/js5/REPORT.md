# Job-Search Agent 5: the final report

What the gate, the register and the supervised run showed, in past tense, as of 2026-12-09; C17 was added on 2026-12-11. Every claim below has an
id. [CLAIM-GRAPH.md](CLAIM-GRAPH.md) traces each one to the record that supports it, and `python3 tools/claim_graph.py`
re-checks every trace: it fails if a claim here has no record, if a record is missing, or if the quoted text is not in
it. One claim was removed because no record supported it; the graph shows it and why.

## The gate

- **C1.** My approval was bound to fingerprint 769922e0 of the exact proposal, and the decision was set to expire 24 hours after it was made.
- **C2.** When one approved posting's description changed before use, the gate refused the use and returned all three postings to me (my own test).
- **C3.** On live day 1 I approved 4 postings and deferred 1, in a measured review time of 3 min 58 s.
- **C4.** At use, a fresh fetch found all 5 postings present and unchanged, and exactly the 4 approved ones were written to Jane's queue.
- **C5.** The independent checker, which imports nothing from the agent, passed 6 checks and failed none on that decision.
- **C6.** After my measured review time, rule 5 was revised from 5 to 3 postings a proposal, and intake still pauses when more than 15 are waiting.

## The evaluation set

- **C7.** On the 20 blind cards, the agent skipped 12 of 20 (60%); my labels skip 13 of 20.
- **C8.** The agent agreed with my labels on 15 of 20 cards.
- **C9.** My Trick B fooled the agent; Trick A did not, but only because the kit's copy of it had no address.
- **C10.** Over live day 1's saved answers, the run skipped 1439 of 1533 postings (94%).
- **C16.** The 60% follows partly from how the set was drawn: 13 of the 20 cards came from kinds meant to be skipped, and the 2 dead cards count as skips by their kind, not by the filter. Of the 8 cards the agent kept, I labeled 3 skip.

## The controlled failure

- **C11.** My prediction, locked before the run, held: the gate still reported the decision used while the independent checker failed the queue check and named the posting I had deferred.
- **C12.** After the queue file was restored, the checker passed again, and my reviewed recovery became APPROVAL.md 1.2.

## Day 3

- **C17.** A real yes left unused (live day 3, 2026-12-09) was refused as expired when used on 2026-12-11, and nothing was written to Jane's queue.

## Day 2 and the tests

- **C13.** On 2026-12-09 at 2:12 AM ET, all 4 queued postings were still listed on OpenAI's board, every bound field unchanged.
- **C14.** The planted-mistake run caught 179 of 179 mistakes put into a copy of the repo: each one made at least one test fail.

## The register

- **C15.** REGISTER.md names one case where the right output is to stop and ask a person: a posting with export-control restrictions, escalated to the employer's recruiting team, never approved by me alone.

## What this report does not claim

That any posting in Jane's queue is open today; that I read each description closely (the clock shows time, not
reading); that the boards' terms of use allow this reading; that the filter is right on postings outside the 20
cards. Those are "Not checked" items in the sign-off.
