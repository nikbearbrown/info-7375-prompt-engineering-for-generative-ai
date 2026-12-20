# Gate scenarios: my expected answers, written BEFORE any gate code or test exists
**Claude Code wrote the situations (from my APPROVAL.md). I fill the last column.** The tests in `tests/` will use **my** answers as their expected values. If the code disagrees with me, that is a finding, not something to hide.

**Answers to choose from:**
- **APPROVE:** the yes counts.
- **REFUSE:** no.
- **DEFER:** not yet.
- **ESCALATE:** this needs someone else.

For #11, write what should happen instead.

| # | Situation | My expected gate answer, and why (my words) |
|---|---|---|
| 1 | The shortlist is unchanged; I (Anisha) approve it; every posting was checked live 30 minutes ago; none is on my must-skip list; 1 hour since the run | APPROVE, all my rules are met.|
| 2 | Same as #1, but the approval comes from "Claude", not from me |REFUSE, only I can approve. |
| 3 | Same as #1, but my approval was given 25 hours ago |REFUSE, approval expired after 24 hours. |
| 4 | After my approval, one shortlisted posting's location changed from "New York" to "Remote" |REFUSE, location changed and fingerprint no longer matches. |
| 5 | After my approval, only extra spaces and line breaks changed in one posting's description | APPROVE, formatting changes do not matter.|
| 6 | One shortlisted posting now returns 404 (closed) |REFUSE, the posting is closed |
| 7 | The live check of one posting failed with a network error |DEFER, live status could not be checked |
| 8 | The last live check of one posting was 3 hours ago, with nothing newer | DEFER, needs a fresh live check.|
| 9 | The shortlist contains a posting that is on my must-skip list |REFUSE, contains a must-skip job. |
| 10 | One posting's text says "must be authorized to work in the US without sponsorship" | ESCALATE, check with the university's international student office about work authorization.|
| 11 | The shortlist has 8 postings. What happens to postings 6–8? |DEFER, keep postings 6–8 pending for my next review. |
| 12 | (added 2026-12-14 after my approval run found a false alarm) A posting's only mention of citizenship is the equal-opportunity sentence: "...regardless of race, color, ... citizenship, marital status ...". Everything else is like #1 | APPROVE, mentioning citizenship in an equal-opportunity statement does not mean there is a work authorization restriction.|
