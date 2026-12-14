# Final report — the supervised run, 2026-12-10

Ethan Gomes · INFO 7375 · 2026-12-12

On 2026-12-10 the agent asked 10 configured boards and 7 answered with postings, 2,480 in all; Spotify's answered with an empty list, and Kraken's board and the deliberate test board answered 404. [C1]
Of the 121 postings with a data-related title, it skipped 93%, every one of them by the filter carried over from JS3 and JS4; the gate itself skipped none. [C2]
An approval of the final proposal (FILTER v1.5) was recorded in my name, from an interactive terminal; the record cannot prove who typed it. [C4]
That approval came 89 seconds after the proposal was built, for 8 postings. [C16]
My four approvals came about 6 minutes, 86 seconds, 88 seconds and 89 seconds after their proposals were built (v1.0, the SEEDED recovery, v1.1 and v1.5); the records show how long I took, not how carefully I read. [C18]
The gate released 8 postings, each of which answered 200 to a lookup at release time. [C3]
Sponsorship never blocked a posting: the 2 Samsara postings, whose sponsorship is unclear, were released with that status shown. [C5]
Under the first rules, those 2 Samsara postings had been held back and 6 postings released; I changed the rules to match my own. [C14]
Each time I changed the rules or the filter, my earlier approval was refused on the new proposal. [C15]

The evaluation set's 17 should-skip postings were all skipped, 8 of them for the reason they were chosen to test. [C6]
Of 6 postings my rules say should be skipped, written to fool the agent, 2 reached the shortlist. [C7]
Two of those 6 were written in the same change as the rule that catches them, so they test that rule less than an outside attempt would. [C17]
A shortlist changed by one point was refused on the old approval. [C8]
In a SEEDED test, the release-time lookup for one shortlisted posting was sent to the URL of a posting that has really closed; it got a real 404, and the gate refused and released nothing. [C9]
The recovery proposal was released only after I approved it, with 5 postings. [C10]
Spotify's board answered with an empty list, and two of its earlier postings answered 404. [C11]
On 2026-12-12, in a second SEEDED test, one posting's release-time lookup was given a 0.001 s timeout; after 3 attempts the gate answered defer and released nothing, although the other 7 postings answered 200. [C19]
About 9 minutes later I re-ran the gate myself without the SEEDED option, and it released all 8 on the same proposal and my one approval. [C20]
Those 3 attempts were recorded as "connection", not "timeout"; after a test-first fix, the same trigger recorded all 3 as "timeout". [C21]

The full test suite passes. [C12]
