# SOURCES — Job-Search Agent 4 (nishant-u)

## Sources used
- My JS3 (branch nishant-u-js3, 9174c11), which contains JS1–JS2 and the saved 2026-11-10 board responses.
- Course chapters 10–12 and the JS4 brief in this repository.
- Greenhouse Job Board API docs (per-job endpoint) and Ashby public posting API docs, read 2026-11-29.
- Live public board responses fetched 2026-11-29 (R1, R6), saved verbatim under runs/.
- The fictional persona Priya Nair (data/resume.example.json), from the Reallocation Engine.

## What I did
- Approved PLAN.md v1, its v2 after review, and both dated amendments.
- Checked each of the 23 review criticisms against PLAN v1 and decided accept/reject.
- Adopted the premortem predictions before the run; authorized the live runs R1 and R6.
- Decided the post-run amendment (re-check unconfirmed, deferred checks, round-robin, constructed flag).
- Reviewed the reports and signed the sign-off.

## What Claude contributed
- Claude (claude.ai): drafted PLAN.md v1, the evidence matrix and premortem outlines, suggested verdicts on the 23 review criticisms, the amendment decisions, the prompts I gave Claude Code, and the sign-off draft; I checked and approved them.
- A fresh Claude session (claude -p, no tools, session 1b08dea5…): the first review of PLAN v1 (review/).
- Claude Code: wrote agent4/ and all JS4 tests; ran R0–R6 and the checks; drafted PLAN v2, EVIDENCE-MATRIX.md, PREMORTEM.md (predictions and results), MEMORY-VERSIONS.md, README.md and FRICTIONAL.md; found that my #21 wording would re-create counterexample #1, that the "new" check wasn't independent, the gaps after the runs, and the replay-path bug in the fresh-clone check.
