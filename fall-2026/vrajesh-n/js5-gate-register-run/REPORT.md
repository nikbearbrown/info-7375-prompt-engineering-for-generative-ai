# JS5 final report (2026-12-13)

Every numbered claim `[Cn]` below is traced to a record in `claim-graph.md`, and `python scripts/claim_graph.py` recomputes it from the saved files.
Seeded and stand-in items are labeled. Claude drafted this report; Vrajesh has not yet rewritten it. Where it says "I", that is Claude: the predictions and labels were written by Claude for Vrajesh to review, not by Vrajesh. It was revised after the independent review (`audit/reviewer-findings.md`).

**The shortlist and the skip rate.**
- On the saved 2026-12-05 listings the rule evaluated 2,936 postings and skipped 2,860, a skip rate of 97.4%. [C1]
- 76 postings were kept. One review covers 10 (a declared limit, not a measured one: the "about 2 minutes an item" in APPROVAL.md is an assumption), so the proposal has 10 items and 66 are listed "not reviewed, not approved". [C2]

**The evaluation set that tried to embarrass the agent.**
- On 44 postings built to be skipped (traps A to F), the rule alone skipped 34, 77.3%. This is not the real skip rate; the set was built to be skipped. [C3]
- That number overstates how hard the set was. In the saved results every group C item (8 of 8) was skipped for a senior or manager title (R2), not by the sponsorship rule (R4); five of the 8 group B items were skipped on R2, not on location (R3); and all 7 group A dead postings were skipped as irrelevant titles (R1 or R2), so the gate's live check never had to catch a dead one in this set. The only real R4 probes were the three fictional phrasings in group F, and the rule missed all three.
- The rule kept all 6 controls that should be kept, so "skip everything" would not score well. [C4]
- The rule was fooled on all 6 postings Claude labeled "should skip" after reading the kept list (a high-school internship, three PhD-only roles, a Grande Ecole internship labeled France): it kept every one. That is true by construction, because the postings were picked knowing the rule had kept them. [C5]
- Across all of A to F the rule kept 10 postings that should have been skipped: those 6, the 3 fictional sponsorship phrasings, and B-06 (Databricks Software Engineering Intern 2027). B-06's label "location outside the US" is questionable, because its listed locations include US cities and Vancouver; it is counted, with that doubt. [C14]

**The controlled failure.**
- Claude predicted (for Vrajesh to review) that a stale shortlist would contain 2 to 4 dead postings. It contained 1 (HTTP 404 from the board's own endpoint). The prediction was wrong on the count. [C11]
- The gate answered REFUSED because of that posting. The old approval did not cover the recovery proposal (fingerprint mismatch); a new approval and a fresh live recheck gave APPROVED. The approvals in this experiment are stand-ins written by a script, so this shows the plumbing works, not that a person reviewed the recovery; the recovery was proposed by Claude and Vrajesh has not yet reviewed it. [C6]
- The first build of the gate did not notice that the shortlist came from a 42-day-old snapshot stamped with a fresh date; only the live check caught it. After the review the gate also refuses listings older than 14 days (a declared limit), a `scope.day` that does not match the source files, and an expiry further out than 24 hours. The recorded controlled failure was not re-run with these checks. [C13]

**What is live right now.**
- Of the 10 items on the real shortlist, 8 answered live on 2026-12-13; the 2 Ashby postings have no lookup endpoint and could not be rechecked. [C7]

**The code and its tests.**
- The gate has 49 tests, all passing. [C8]
- 24 deliberate breakages of the gate code were each caught by at least one test. Claude chose the breakages, so this measures the tests against Claude's own list. [C9]
- The gate's re-read of each posting uses the same rule and claim-labeling code that built the proposal. It catches tampering and a changed file, not a bug in the rules. Only the live lookup uses a different source of truth.
- "Only a person can approve" is a convention enforced by a terminal check and a name list, not by a signature: anyone who can write files here can write an approval record.
- Changing one posting changes the fingerprint, and an approval then no longer counts. [C12]
