# 09 Audit note and Gap Account

Drafted by Claude from `audit/predictions.md` (committed in `756163c1`, before the reviewer started), the reviewer's report (`audit/reviewer-findings.md`) and Vrajesh's judgments in that file.

## The reviewer
A fresh Claude subagent, run 2026-12-13, read-only on this folder. It was told not to read `audit/`, `SIGNOFF.md` or `FRICTIONAL.md`, not to run the mutation check and not to use the network. It ran the 40 tests that existed then (all passed) and recomputed the headline numbers (2,860 of 2,936 = 97.4%; 76 = 10 + 66; 34 of 44 = 77.3%); they all recompute. **It is the same model family that wrote the code**, so shared blind spots are possible. It returned 14 findings.

## Judgment of each finding
Vrajesh judged all 14 GENUINE and none a false positive (his reasons are in the last column of `audit/reviewer-findings.md`). "Genuine" means true of the code and documents as they stood when reviewed. Later fixes do not make them false positives.

## Gap Account

### 1. What I predicted, what the reviewer found
| # | My prediction (written first) | What the reviewer did |
|---|---|---|
| 1 | The approval is forgeable | **Hit** (finding 1) |
| 2 | The gate's re-judging is not independent | **Hit** (finding 2) |
| 3 | Group E labels are mine and circular | **Hit** (finding 5: "true by construction") |
| 4 | 97.4% is mostly a role-title filter | **Partly**: it did not say that, but found that groups B, C and A were skipped for the wrong reason (finding 4) |
| 5 | No person approved a real shortlist | **Hit** (findings 1 and 7: stand-in approvals) |
| 6 | The controlled failure's input is contrived | **Partly** (finding 8: the first build did not notice the stale snapshot) |
| 7 | Ashby cannot be rechecked | **Missed** (not raised; 8 of 10 live was accepted) |
| 8 | Terms of use and the escalation person are not recorded | **Hit** (finding 12) |
| 9 | Packet links into JS1 to JS4 break when unzipped | **Missed** |
| 10 | The terminal check is Windows-only | **Missed** (it read the code and still did not raise it) |
| 11 | Prediction-before-run order rests on local timestamps | **Missed** as a concern; it used the commit order as evidence |

### 2. What I did not predict
- **A false sentence in my own packet** (finding 3): 08-artifact said the real proposal "has expired"; it had not. The claim graph did not cover packet text. This was the clearest miss.
- **Right answer, wrong reason** (finding 4): the 77.3% trap skip rate mostly did not test the rule each group was named for, and group A never exercised the gate's live check.
- **A reporting gap** (finding 5): REPORT named 6 fooled postings; the results show 10.
- **A promised check not built** (finding 8): `scope.day`, staleness, expiry cap, record `schema` and `decision`.
- **Weak evidence** (findings 9, 10, 13, 14): mutants I picked myself, a phrase-presence link check, an assumed "2 minutes per item", a claim graph that only proves a record exists.

### 3. What was done about it
Fixed test-first: finding 8 (49 tests, 24 of 24 mutations caught, plus a path-traversal hole in my own fix that an automated security review found afterwards), finding 3, and the wording behind findings 1, 2, 4, 5, 6, 7 and 13. Not fixed: 1 (needs signing keys), 7 (no real shortlist approval has been exercised; the recovery review and browser findings are recorded in SIGNOFF.md), 10 (placeholders now filled, the weak link check remains).

### 4. What such a reviewer could never reach
A model that reads this folder and cannot act outside it cannot tell:
- **Who did what and when.** It saw commit order, not who wrote, read or agreed to anything.
- **Whether the lookups happened as logged.** It could not re-run the network.
- **Whether the rule is right.** There is no ground truth for which of the 2,936 postings Rohan should apply to; 97.4% is internal to the rule.
- **Whether a person would actually look.** The 10-item, 24-hour budget is a design; only a real review shows whether an approver skims.
- **People in the data.** Names of individuals in about 3,000 saved postings per day were never scanned, and neither consent nor site-terms permission can be read from files.
- **Other platforms and earlier work.** The Windows-only terminal check, and whether JS1 to JS4 are sound.
- **Its own blind spots**, because it is Claude reviewing Claude's code.

- [Predictions, written first](../audit/predictions.md) | expect: "What I predict a reviewer will find"
- [Reviewer findings and judgments](../audit/reviewer-findings.md) | expect: "Reviewer findings"
