# Review table

One row per comment in `audit/reviewer-raw.txt` (Claude reviewer, 2026-12-13).
I accepted all eight verdicts Codex suggested.

| ID | File | Comment (short) | Predicted? | Real issue / False positive | Why |
|---|---|---|---|---|---|
| R1 | gate/decide.py | An approval time in the future never expires | No | Real issue | The gate accepts a future approval today. It still expires 72 hours after the recorded time. |
| R2 | gate/decide.py | Only the approved fingerprint is lower-cased before comparing | No | False positive | The current code already generates lowercase fingerprints. |
| R3 | gate/decide.py | A run with no boards passes the Scope check | Partly (prediction 3) | Real issue | If I approve boards A and B, the gate still accepts A alone or no boards at all. |
| R4 | EVAL_REPORT.md | Eight hand-written postings; skip rate does not show generalisation | Yes (prediction 1) | Real issue | These eight examples only show how the rules work on cases we wrote. The report already says so. |
| R5 | docs/02-data-boundary.md | No code stops a real résumé being committed | Yes (prediction 2) | Real issue | I have to check for my résumé myself. Nothing in the repo blocks the commit. |
| R6 | README.md, SOURCES.md | Drafting agent named as Codex may be inaccurate | Partly (likely-missed note) | Real issue | The F5 logs show Claude drafted the documents. Giving Codex all the credit is inaccurate. |
| R7 | verify.py | Exit 2 while fields are pending may read as failure | No | False positive | The README explains that exit code 2 means the checks passed and my sign-off is still pending. |
| R8 | docs/04-plan.md, docs/08-artifact.md | Sentences restate rule documents instead of evidence | Yes (prediction 4) | False positive | Both files link to evidence, and the reviewer didn’t point to a specific repeated sentence. |
