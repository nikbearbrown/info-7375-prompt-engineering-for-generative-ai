# JS5 final report (2026-12-13)

Every numbered claim `[Cn]` below is traced to a record in `claim-graph.md`, and `python scripts/claim_graph.py` recomputes it from the saved files.
Seeded and stand-in items are labeled. Claude drafted this report; Vrajesh has not yet rewritten it.

**The shortlist and the skip rate.**
- On the saved 2026-12-05 listings the rule evaluated 2,936 postings and skipped 2,860, a skip rate of 97.4%. [C1]
- 76 postings were kept. One review covers 10, so the proposal has 10 items and 66 are listed "not reviewed, not approved". [C2]

**The evaluation set that tried to embarrass the agent.**
- On 44 postings built to be skipped (traps A to F), the rule alone skipped 34, 77.3%. This is not the real skip rate; the set was built to be skipped. [C3]
- The rule kept all 6 controls that should be kept, so "skip everything" would not score well. [C4]
- The rule was fooled on all 6 postings I labeled "should skip" after reading the kept list (a high-school internship, three PhD-only roles, a Grande Ecole internship labeled France): it kept every one. [C5]

**The controlled failure.**
- I predicted that a stale shortlist would contain 2 to 4 dead postings. It contained 1 (HTTP 404 from the board's own endpoint). The prediction was wrong on the count. [C11]
- The gate answered REFUSED because of that posting. The old approval did not cover the recovery proposal (fingerprint mismatch); a new approval and a fresh live recheck gave APPROVED. The approvals in this experiment are stand-ins written by a script. [C6]

**What is live right now.**
- Of the 10 items on the real shortlist, 8 answered live on 2026-12-13; the 2 Ashby postings have no lookup endpoint and could not be rechecked. [C7]

**The code and its tests.**
- The gate has 40 tests, all passing. [C8]
- 16 deliberate breakages of the gate code were each caught by at least one test. [C9]
- Changing one posting changes the fingerprint, and an approval then no longer counts. [C12]
