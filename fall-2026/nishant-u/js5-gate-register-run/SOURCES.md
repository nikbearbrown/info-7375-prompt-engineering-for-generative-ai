# SOURCES — Job-Search Agent 5 (nishant-u)

## Sources used
- My JS4 (branch nishant-u-js4, be526d4), which contains JS1–JS3, copied unchanged.
- Course chapters 13–15 and the JS5 brief in this repository.
- Live public board responses fetched 2026-12-12 (run r7), saved verbatim under runs/.
- Priya Nair's synthetic profile (Reallocation Engine, search/examples/priya-nair, commit d08afdd).

## What I did
- Wrote and approved APPROVAL.md and REGISTER.md before the gate code, the evaluation set's expected outcomes, and the controlled-failure prediction before the trigger.
- Refused E10 from the first batch; approved d-01; ran the live trigger and apply myself; revoked d-01; read cf124dba's full description, approved d-02 and applied it; deferred the 14 unreviewed entries.
- Wrote my audit predictions before the review, judged all 41 findings, and wrote the Gap Account, the NARROW decision and the transfer reflection.
- My reviews relied partly on Claude's summaries (audit A1).

## What Claude contributed
- Claude (claude.ai): drafted APPROVAL.md, REGISTER.md, the controlled-failure prediction, the evaluation set, my audit predictions, suggested verdicts on the 41 findings, the Gap Account, decision and reflection drafts, and summaries of the review batches; I checked and approved them.
- A fresh Claude session (claude -p, no tools, session a55650ad…): the audit review (packet/review/).
- Claude Code: wrote agent5/, the link checker and all JS5 tests (tests first); ran propose, evaluate, the offline checks, the D4 sandbox demo and the mutant report; drafted FINAL-REPORT.md, CLAIMS.md, the packet documents, the audit-note sections marked as Claude's, README.md and FRICTIONAL.md; found the E1 attribution issue, the apply-uses-old-hashes gap, the unlogged refusal and its own first-draft mistakes.
