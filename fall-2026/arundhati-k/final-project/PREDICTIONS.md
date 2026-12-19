# Predictions

Arundhati K · INFO 7375 · Final Project. Format: the course Frictional tool's template. Written before the run; the
"After the run" part is appended later, never rewriting the part above it.

> The `Question:` lines of Predictions 2 and 3 were drafted by Claude Code on 2026-12-13 as placeholders. I replace or reword each one
> before I answer it (JS4 lost points when Claude wrote the premortem questions).

## Prediction 1 — before the holdout run
*My text, pasted verbatim by Claude Code; sent 2026-12-19 14:35 EST. The holdout was frozen at commit f7e979c2; nothing had been run on it. My message was headed "Prediction 1 — Example"; this is my real prediction.*

Date: 2026-12-19 14:45
Question: How will the current November sponsor matcher perform on my five frozen holdout companies without any code changes?
Expected result: H1 Apple — sent to a person because the name may match multiple entities. H2 Apple Hospitality — right automatically if the exact company name is recognized. H3 Facebook — unknown because the matcher may not recognize the former name Meta Platforms. H4 Microsoft — right automatically because it is an exact, well-established company name. H5 Akamai — sent to a person because of potential ambiguity between the two EDGAR records. Overall: 2 right automatically, 2 sent to a person, 1 unknown, and 0 wrong automatic matches.
Confidence and reason: 60%. The November AND CO and brand-name fixes improved ambiguity handling, so I expect the matcher to avoid incorrect automatic matches. However, I'm less confident about former names and companies with multiple legal records.
## After the run — append, do not rewrite above
*My text, pasted verbatim by Claude Code; sent 2026-12-19 16:27 EST, after the holdout runs. Claude Code gave a format
sample for an invented library-renewal agent and a list of facts from the committed evaluation files.*

Date: 2026-12-19
Run: `evidence/eval/sponsor-eval-2026-12-19-scored.md` (commit `31db7cab`)
Recovery run: commit `99085d7d`
Predicted: 2 right automatically, 2 sent to a person, 1 unknown, and 0 wrong automatic matches.
Observed: 1 right automatically, 1 sent to a person, 3 unknown, and 0 wrong automatic matches.
Rows that matched my prediction: H1, H3 and H4 (3 out of 5).
Rows that surprised me:

* H2 Apple Hospitality: I expected a correct automatic match, but the result was `unknown` because the employer wasn't present in the 80 Days dataset.
* H5 Akamai: I expected human review, but the result was `unknown` because there was no Akamai record in the dataset.
* H1 Apple: It went to human review as I expected, but the candidate records were unrelated smaller companies rather than Apple Inc.

Why I was wrong: I assumed that the employers I selected would have matching records in the sponsorship dataset. I also expected the Apple name to lead to the actual Apple Inc. record, but the available candidates did not support that assumption.
What I learned: A company being well known does not mean it will appear in the dataset. An `unknown` result means the dataset does not provide a match; it does not mean the company does not sponsor international students.
What I will check next time: Before making predictions, I will check whether the employer actually appears in the dataset and verify the legal entity and its supporting record. I will also keep `unknown`, `needs a person`, and `record found` separate instead of assuming a missing record will produce an ambiguous match.
Confidence: My original confidence was 60%. Three of the five predictions matched the observed outcomes, so the results were consistent with that estimate.

## Prediction 2 — the controlled failure (before triggering it)
Date: 
Question: What failure do I expect, which independent check will catch it, and what will the gate do?
Expected result: 
Confidence and reason: 
## After the run — append, do not rewrite above
Actual output and evidence path: 
Difference from prediction: 
Prediction held: 

## Prediction 3 — before the reviewer's critique (audit note)
Date: 
Question: What will a reviewer find, and what will they miss?
Expected result: 
Confidence and reason: 
## After the run — append, do not rewrite above
Actual output and evidence path: 
Difference from prediction: 
Prediction held: 
