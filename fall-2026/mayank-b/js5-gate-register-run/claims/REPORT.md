# Final report: Job-Search Agent 5 supervised run, 2026-12-10

Every sentence below is a row in [CLAIMS.md](../CLAIMS.md), and every number is recomputed by `scripts/recompute_claims.py` ([recompute.txt](recompute.txt)). The orphan claims of the [v0 draft](REPORT-v0-draft.md) are removed or narrowed.

1. **The gate refused the stale approval and showed every changed field.** All 63 listed postings differed from the saved 2026-11-30 data.
2. **9 of those 63 postings returned HTTP 404 today.** Whether they are closed is the board's word, not ours.
3. **Every posting on the approved shortlist answered HTTP 200 with unchanged content at 10:03:49Z**, when the file was written. That says nothing about later.
4. **The live run evaluated 909 postings and skipped 837 (92.1%).** It escalated 1 posting (export-control wording) and kept 71: 10 approved and 61 queued, not reviewed.
5. **JS5's own rules took 18 of the 89 postings JS4's filter kept off the list: 17 skipped (rule 3: 16, rule 4: 1) and 1 escalated (rule 6)** *(revised 2026-12-13 after review finding 13, Mayank's call)*. The rest of the 92% comes from the JS3/JS4 filter.
6. **The locked evaluation set matched its expected outcomes in 9 of 10 postings, before and after the fixes.** K2 failed, as predicted at CP1. The gate cases passed 11 of 11.
7. **The planted employer-voice sponsorship lie (SEEDED) was held for a person, not shortlisted.**
8. **Each of Ch13's three wrong versions makes at least one gate test fail.**
9. **A real approval was refused on its second use.** In the tests, 8 racing processes produced exactly one consumption.
10. **Both approval records name Mayank Bhadrasen and say they were typed in his terminal.** The code checks the name, not the person.
11. **No code path applies, emails, messages or logs in.** Requests are allow-listed GETs to two hosts. This was checked by inspection and by the policy tests.
12. **No email address appears in the 1,818 posting records JS5 saved.** Names were not scanned.
