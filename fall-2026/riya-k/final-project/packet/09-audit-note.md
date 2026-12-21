# 09 · Audit note

## Predictions before the critique
Written by me before the review ran, locked in commit "Riya's 3 review predictions" ([audit/predictions.md](../audit/predictions.md)):
1. the test questions were way too easy → **matched** (review #1)
2. no stranger tested it → **not raised**
3. Claude wrote all the code → **not raised as such** (#7 touches it: the hand-check sheet's rows were chosen by Claude's SQL)

## The reviewer
A separate, **read-only** Claude session (claude-opus-5-5, tools limited to Read/Glob/Grep, no MCP, no settings),
2026-12-20, 43 turns, prompt in [audit/review-prompt.md](../audit/review-prompt.md), runner `audit/run_review.sh`.
Full verbatim output: [audit/review.md](../audit/review.md).

## Findings, my judgment, and the response
My judgment, verbatim: **"1-7 are real gaps; 8 was just unfinished work then"** (all of 1–7 genuine, 8 false positive).

| # | Finding (short) | My judgment | Response |
|---|---|---|---|
| 1 | Held-out set cannot trigger fan-out; many questions say how to compute the answer; the comparator is lenient | genuine | **acknowledged**: README limit + SIGNOFF "Not checked"; 20/20 is not presented as evidence about the fan-out |
| 2 | The fan-out check matches one textual form | genuine | **confirmed by running it**: of 4 ways to write the same fan-out, the check flags 1 (`JOIN InvoiceLine` + `SUM(Total)`) and misses `FROM InvoiceLine JOIN Invoice`, `TOTAL(...)` and a comma join. Acknowledged in README; not fixed (no tuning after the held-out run) |
| 3 | The gate checks a typed name, not a person | genuine | **claim narrowed** in 05-gates and 03-action-surface-map |
| 4 | The review page does not show everything the fingerprint covers (H17: 10 of 26 rows; log only as a hash) | genuine | **claim narrowed** in 05-gates; my gate note ("all the agents results") covered what the page showed |
| 5 | Revocation claimed but no command; single use is per run | genuine | **claim removed/narrowed** in 05-gates and 03 |
| 6 | The "same yes on another card" test used an edited copy, not saved | genuine | **copy saved** as `published/decisions/TEST-copy-with-new-id-for-wrong-card-check.json`; wording corrected in 05-gates and 07-evidence |
| 7 | The hand check was not blind and its rows were chosen by Claude's SQL | genuine | **caveats added** to eval/hand-check.md, README; FROZEN.md corrected (the hand check was on 12-20, not at the freeze) |
| 8 | CLAIMS/SIGNOFF said things were judged that were still blank | false positive (unfinished work at review time) | filled in after the review: CLAIMS judgments, this note, the signature |

## Failed cases (the whole project)
SEEDED fan-out on D10 (caught, 4.62×); F5 hidden `DROP` retried instead of refused (fixed); F7 a pre-code test
encoded the forbidden behavior; F6 my independent check's false alarm; F10 Python 3.9 crash in the clean clone;
F4 silent cut to 200 rows (open); F9 no question ever failed live. All in [FINDINGS.md](../FINDINGS.md).

## Gap Account: what a reviewer of this kind could never reach
A read-only model reading files can check that documents agree with records. It cannot reach:
- **whether I actually read** the review page or the D10 tables before deciding: the record only proves a file with my name and a matching fingerprint exists (it found the mechanism side of this, #3, but not the human side);
- **whether I understand** the loop, the policy and the gate well enough to explain them: only the demo, my own writing, and a TA's questions show that;
- **the live system's behavior beyond the saved runs**: it had no shell, ran nothing, and cannot see what Claude does on new questions;
- **a stranger's experience of the README**: whether the wording is clear to a person is not in any file (my prediction #2, which it did not raise);
- **whether the gold answers match what a business user meant**: it can compare SQL with records, not with intent;
- **things that are not in the folder**: my conversation transcripts, the demo video, and anything decided out loud.

Drafted by Claude from my judgments; the judgments and predictions are mine.

Back: [08-artifact.md](08-artifact.md) · Next: [10-transfer-reflection.md](10-transfer-reflection.md)
