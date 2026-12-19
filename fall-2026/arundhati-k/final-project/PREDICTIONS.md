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
Actual output and evidence path: 
Difference from prediction: 
Prediction held: 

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
