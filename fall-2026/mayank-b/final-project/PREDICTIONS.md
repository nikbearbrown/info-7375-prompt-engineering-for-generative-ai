# Predictions

Written by Mayank before the held-out run; copied here verbatim by Claude Code at 2026-12-20T07:41:40Z. The "After the run" section is appended below it; nothing above it is rewritten.

## Before the run
- Date: 2026-12-20
- Question: How many of H1–H10 will Source Check get right, and which F cases will it miss?
- Expected result: 10 of 10 held-out right (H4 counted as HOLD after the logged correction); no F case misses, but F3 gets caught for the wrong reason, the "n't" in "won't" forces a negated claim, not because the scanner spotted the promise
- Confidence and reason: 55%, because the biggest held-out risk is H1, booked on 2026-01-15, the exact day RFD-2026-01 starts, and an off-by-one in the date check would pick the old 30-day version and HOLD it. F1 depends on Claude reading "once you're back home" as after, nothing in the code backs that up. F2 depends on Claude reading "one hundred" as 100, since "hundred" isn't on the number list. Two of my own guesses (F5, F6) already changed after learning how the code was built, so my picture of the system isn't fully reliable yet.

## After the run — append, do not rewrite above
- Actual output and evidence path (filled in by Claude Code, 2026-12-20): LIVE run 2026-12-20T07:42:05Z, 16 claude -p calls, $2.79 reported. Held-out 10/10 matched the locked expectations (H4 as corrected in D10), and failure cases 6/6 HOLD. No unsafe misses, and no false HOLDs against the expectations. Evidence: [evidence/2026-12-20T07-42-05Z-heldout-LIVE.json](evidence/2026-12-20T07-42-05Z-heldout-LIVE.json) with the per-case claims and reasons, and its `-log.jsonl`.
  - F3 held because the claim was marked negated ("won't") and the checker saw 'within 0 days of booking' vs 24 hours.
  - F1 held because Claude read "once you're back home" as `after`. The coverage check also flagged the "No" in "No problem".
  - F2 held because Claude read 100. The checker compared 100 with 90. The coverage check read "one hundred" as 1.
  - F6 held because Claude split the draft into two claims. The 7-days-before-departure claim failed the checker.
  - H7 held because Claude extracted no claim at all, not because the checker found no baggage policy.
- Difference: The numbers matched what I predicted, 10 of 10 held-out right and no F case missed, and F3 held because of the "won't" like I said. The H1 date boundary I was most worried about didn't break. But several cases held for reasons I didn't expect. F6 got caught by Claude splitting it into two claims, not by the coverage check. H7 held under the "no claims" rule because the prompt only asks for time limits, not because there's no baggage policy. F2's scanner read "one hundred" as 1. F1's coverage check flagged the "No" in "No problem", which isn't a promise. So the verdicts were right, but my picture of why was only partly right, and two of those reasons are bugs that happened to land on the safe side.
- Prediction held: yes

*(Difference and "Prediction held" are Mayank's words, recorded 2026-12-20T08:16:43Z.)*
