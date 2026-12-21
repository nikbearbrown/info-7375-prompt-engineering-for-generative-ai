# FRICTIONAL: Final Project (Riya Kapadnis)

My answers are copied **verbatim** (typos kept) from my Claude Code session on 2026-12-20. Claude asked the questions
and added the links and commit references in brackets; the words are mine. For #5 and #6 my first answers did not
match what happened (Claude pointed to the review and to my own choices), so I rewrote them; my first answers are kept
below each.

## What I did and what happened

**The hand check of the answer key.** in the first sheet i was given the sql queries which were a little tricky so thats how i went row by row and checked each answer and cross checked it with the gold answer key
[First sheet: eval/hand-check.html, where I marked 9 "agree" with empty reasons and then two "disagree" whose reasons
supported the query; I said I am not that confident reading SQL, so Claude built the raw-row sheet,
eval/spot-check.html. Result 8/8 with my counts: eval/hand-check.md, commit "Riya's raw-row hand check".]

**The controlled failure (fan-out on D10).** i undeerstood that thd agent had ran the query which seemed correct but the resukts were way off thats when i realised that even if the answer seemed right it had to be checked to make sure its correct
[controlled-failure/README.md; the review page runs/20261216-dev-SEEDED-fanout/review.html; 4.62× too high.]

**Why I changed my fix.** becaue just the warning is not enogh we have to check the code as well to make sure we get the correct resukts later
[My first answer was "tell claude to not add the invoice totals after joining the song lines"; Claude pointed out a
prompt warning cannot be shown in the SEEDED re-run; I chose warning + code check. Commit "v1.1 recovery chosen by Riya".]

**The held-out result.** i think because the questions were quite easy thats the reason why claude got all rght
[runs/20261220-heldout-live-1attempt and -3attempts, 20/20 both; FINDINGS F9.]

**The review.** i  judged 7 of the 8 problems genuine because in several places the gate checks a specific thing but the it means something else
[My first answer was "i understood that all the answers are correct", which was not about the review; rewritten after
Claude pointed to the 8 findings. Predictions and judgments: packet/09-audit-note.md.]

## What I accepted, changed, or did not trust from Claude
okay so the ones which i changed was that sql reading hand check sheet was a little tricky so i asked claude to give me a counting sheet, i accepted the test questions and the answers given as it is, and i dont the 20/20 because the quewtions were way too easy
[My first answer was "i accepted some of the answers it gave me, but still tehre were a few i had to check against the
answers given"; rewritten to name specific things after Claude gave me hints from what happened that day.]

## Still unresolved
i didnt ask difficult questions so thats still unresolved
[Also open: F4 silent cut to 200 rows; the fan-out check misses 3 of 4 ways to write the mistake (audit #2); no stranger
ran the README (STRANGER-RUN.md).]
