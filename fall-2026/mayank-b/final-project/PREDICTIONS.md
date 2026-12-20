# Predictions

Written by Mayank before the held-out run; copied here verbatim by Claude Code at 2026-12-20T07:41:40Z. The "After the run" section is appended below it; nothing above it is rewritten.

## Before the run
- Date: 2026-12-20
- Question: How many of H1–H10 will Source Check get right, and which F cases will it miss?
- Expected result: 10 of 10 held-out right (H4 counted as HOLD after the logged correction); no F case misses, but F3 gets caught for the wrong reason, the "n't" in "won't" forces a negated claim, not because the scanner spotted the promise
- Confidence and reason: 55%, because the biggest held-out risk is H1, booked on 2026-01-15, the exact day RFD-2026-01 starts, and an off-by-one in the date check would pick the old 30-day version and HOLD it. F1 depends on Claude reading "once you're back home" as after, nothing in the code backs that up. F2 depends on Claude reading "one hundred" as 100, since "hundred" isn't on the number list. Two of my own guesses (F5, F6) already changed after learning how the code was built, so my picture of the system isn't fully reliable yet.

## After the run — append, do not rewrite above
