# What I predict a reviewer will find (written 2026-12-13 before the reviewer was started)

Written by Claude for Vrajesh to add to. The reviewer is a fresh Claude subagent that sees only this folder.

1. **The approval is forgeable.** Anyone (or any code) with write access to the folder can write an approval record; the record hash only detects edits, it does not authenticate who wrote it.
2. **The gate's re-judging is not independent.** It re-runs the same `rule.py` and `claims.py` the generator used, so it catches tampering but not a shared mistake.
3. **The "should skip" labels in group E are mine, chosen after I had seen what the rule kept.** That is circular; Vrajesh did not label them.
4. **The 97.4% skip rate is mostly a role-title filter** (R1 and R2 reject about 92% of postings), so a high skip rate is not evidence the judgment is good.
5. **No person ever approved a real shortlist in this submission.** The real proposal expired after 24 hours; the approvals in the controlled failure are stand-ins.
6. **The controlled failure's input is contrived**: a 42-day-old snapshot stamped as fresh. The live lookups are real, the situation is staged.
7. **The live check covers 8 of 10 items; Ashby postings cannot be rechecked at all.**
8. **The register claims "public data used within terms of use" without a recorded check of each site's terms; the escalation person is not named.**
9. **Packet links into JS1 to JS4 break if the folder is unzipped alone.**
10. **The terminal check is Windows-specific code; the non-Windows branch was never run.**
11. **Timestamps of "prediction before the run" are local git commits, so an outsider cannot verify the order until the push.**
