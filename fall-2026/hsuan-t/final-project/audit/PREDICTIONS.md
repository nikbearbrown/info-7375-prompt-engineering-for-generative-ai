# Audit predictions (written before the reviewer ran)

Committed before `audit/reviewer-raw.txt` exists, so `git log -- audit/` shows the predictions came
first (brief: "predictions before critique").

**Who wrote these:** Claude, the builder, on 2026-12-20. They are Claude's guesses, not Isaac's.
Isaac's own predictions go in the section at the end; he writes them before he opens
`audit/reviewer-raw.txt` or `docs/09-audit-note.md`.

## The reviewer

A fresh `claude -p` session (tools off, no memory of this build) gets only the brief's
requirement list and the contents of this folder's code, GATE.md and EVAL_REPORT.md, and is asked
to find defects. The exact command and prompt are in `audit/run_reviewer.sh`.

## What Claude predicts the reviewer will find

| # | Prediction | Why Claude expects it |
|---|---|---|
| P1 | Precision 0.50 is under the 0.70 line, so the evaluation does not support "ship" | EVAL_REPORT §1 says so plainly |
| P2 | The agent cannot judge depth of experience (tools match, level does not) | EVAL_REPORT §5 depth case was FOOLED |
| P3 | Years under "You might thrive" are ignored, which lets too-senior jobs through | EVAL_REPORT §6, ISSUES 3.1 |
| P4 | The quote check proves a quote exists, not that it belongs to that field or that the number next to it is right | PREMORTEM "What this does not show" |
| P5 | `claude -p` connects outside the code's host allow-list, so the network policy does not cover the model line | GATE §7 says it in words |
| P6 | One labeller, 60 postings, one day: the sample is small and the baseline gap (one posting) is noise | EVAL_REPORT §7 |
| P7 | The gate stores `cleared_by` as a typed name, so anyone at the terminal can type "Isaac" | gate.py trusts the terminal; no login |

## What Claude predicts the reviewer will miss (Gap Account draft)

- Whether Isaac's labels are right: the reviewer sees the labels, not his reasons for each one.
- Whether the board responses matched the live sites on 2026-12-19: it cannot fetch them.
- Whether the human gate is used as designed day to day: it reads code, not behaviour over time.

## Isaac's predictions (written by Isaac, before reading the findings)

**Not done before the review.** Isaac did not write his own predictions before he saw the
findings: Claude summarised F1, F2, F4 and F8 to him in chat before this section was filled. So
the only predictions made before the critique are Claude's, above. Writing Isaac's now would
pretend they came first. (Recorded by Claude on 2026-12-20, stating a fact, not an opinion of
Isaac's.)
