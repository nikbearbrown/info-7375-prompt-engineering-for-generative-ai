# Evidence

**Date:** December 17–18, 2026  
**Author:** Swathi Baba Eswarappa

Exact commands and observed results, separated into code inspection, fixture output, model output and human observation, are documented in [evaluation/COMMANDS.md](evaluation/COMMANDS.md).

## 1. Claims and their evidence

### Claim 1: End-to-end execution on real data

**Claim:** My agent successfully processed all 20 development employers and all 40 held-out employers using real DOL extract data and live Claude responses. Both runs stopped automatically with the reason all_processed.

**Evidence:** evaluation/DEV-1-RESULTS.md (94845592) and evaluation/HELDOUT-1-RESULTS.md (34682bfb).

**Checked by:** Claude Code verified the run records, stop reasons and evidence files. I reviewed the reported results.

**Denominator:** 20/20 development inputs and 40/40 held-out inputs.

### Claim 2: Held-out classification accuracy

**Claim:** My agent correctly classified 31 of the 40 held-out cases (77.5%) under the frozen scoring rules. This was below my original prediction of at least 36 correct classifications. I recorded the actual result without tuning the implementation or repeating the held-out run.

**Evidence:** evaluation/HELDOUT-1-RESULTS.md (34682bfb) and PREDICTIONS.md (6ddcebb0).

**Checked by:** evaluation/score.py compared the pre-gate classifications and cited entities against my reference labels. Claude Code verified the results, and I reviewed the recorded outcome.

**Denominator:** 31/40 correct classifications.

### Claim 3: Incorrect legal-entity matches

**Claim:** The frozen scoring rule identified one incorrect legal-entity match in HELDOUT-1. This was within my predicted range of one to three incorrect matches. The case passed the independent checks.

Further examination showed that the model cited filings under two employer names, one of which was a shorter version of the labelled legal-entity name. My scoring rule normalizes case and punctuation but does not resolve employer aliases or legal-entity suffix differences. The available evidence does not establish whether these names represent genuinely different legal entities. Therefore, P2 = 1 is correct under the frozen scoring rule, but it may overstate the number of actual wrong-entity matches.

**Evidence:** evaluation/HELDOUT-1-RESULTS.md (34682bfb), PREDICTIONS.md (6ddcebb0) and the private HELDOUT-1 score and sealed evidence.

**Checked by:** evaluation/score.py calculated the P2 result using my reference labels. Claude Code subsequently examined the citations and reported the naming discrepancy.

**Denominator:** 1/40 held-out inputs (2.5%), or 1/21 pre-gate matches (4.76%), under the frozen rule.

### Claim 4: Tool permissions are enforced in code

**Claim:** My agent uses programmatic permission checks rather than relying only on prompt instructions. Symbolic-link regression tests exposed a weakness that could allow writes outside the permitted run directory. The failing tests were preserved before the weakness was fixed.

**Evidence:** agent/policy.py, the policy and symbolic-link regression tests, and commits 320cb417 and 2d6b9f38.

**Checked by:** Automated regression tests implemented and run by Claude Code. I reviewed the results and approved the fix.

**Denominator:** All 16 policy tests passed. Four of the five symbolic-link regression tests failed before the fix, while one already passed. All five passed after the fix. The original project verification passed 204/204 tests. The latest verification, including the post-freeze conflict-blocking regression tests, passed 219/219 tests.

### Claim 5: Stops are enforced independently of the model

**Claim:** My agent uses predefined stop conditions and budget limits rather than relying on the model to decide when it is finished. Both real-data evaluation runs stopped with all_processed and remained within their configured budgets. The live smoke test stopped with budget_exhausted when it reached the configured limit of five employers.

**Evidence:** evaluation/DEV-1-RESULTS.md (94845592), evaluation/HELDOUT-1-RESULTS.md (34682bfb) and evaluation/SMOKE-LIVE-RESULTS.md (bd5f31ea). The original smoke-test run records remain outside the repository.

**Checked by:** Claude Code verified the stop records and budget usage. I reviewed the reported results.

**Denominator:** 2/2 real-data evaluation runs completed within budget. The live smoke test stopped at its configured limit of 5/5 employers. HELDOUT-1 used 40/400 retrieval calls, 40/80 model calls and 303.4/1,800 seconds.

### Claim 6: The human gate is bound to the reviewed proposal

**Claim:** The human gate connects each decision to a specific proposal fingerprint. I personally recorded APPROVE, DEFER and REFUSE during HELDOUT-1. All three receipts passed integrity verification, and the original held-out score remained unchanged.

**Evidence:** evaluation/GATE-DECISIONS.md (6d9cc6f2).

**Checked by:** I reviewed the proposals and entered the decisions in the Terminal. Claude Code verified the receipt integrity, fingerprints and unchanged score hash.

**Denominator:** 3/3 recorded HELDOUT-1 decision receipts passed integrity verification.

### Claim 7: Predicted, triggered, caught and recovered controlled failure

**Claim:** I predicted that similar employer names could lead to an incorrect legal-entity match. FAILCASES-1 triggered this failure using a hand-written SEEDED fixture. The independent check caught it, and I recorded a REFUSE decision. Both Northstar inputs subsequently passed in RECOVERY-1 using corrected fixture responses without modifying the frozen implementation.

**Evidence:** evaluation/FAILURE-CASES.md (426eec77), recovery test b21efbb2, corrected fixture 57a7db30 and evaluation/SMOKE-LIVE-RESULTS.md (bd5f31ea).

**Checked by:** Claude Code verified the run records and receipt integrity. I personally refused the failed proposal and reviewed both recovery evidence files.

**Denominator:** 4/5 deliberate failure cases were caught. Both recovery inputs passed (2/2), with no conflicts or referrals.

### Claim 8: Stranger reproducibility

**Claim:** Sachin completed the stranger run on December 17–18, 2026, using his own MacBook Air. He successfully cloned the repository, ran all 204 tests, reproduced the synthetic demonstration and recorded a REFUSE decision through the human gate.

He requested clarification during the demonstration and human review. Therefore, the run demonstrated technical reproducibility but was not completely unassisted.

His feedback resulted in README improvements addressing expected test errors, the decision options, reason examples, fingerprint confirmation and the number of proposals that needed to be reviewed.

**Evidence:** STRANGER-RUN.md (e926add7, moved to the project root in 8ffc6496) and the README improvements in 0447435a.

**Checked by:** Sachin performed the run and shared his Terminal output and feedback. I recorded his clarification requests and reviewed the reported results. Claude Code subsequently tested the updated README instructions. Sachin did not independently rerun the updated README.

**Denominator:** 204/204 automated tests passed during the stranger run; 12/12 synthetic inputs processed; 8 referrals, 2 blocked inputs and 1 human REFUSE decision recorded.

### Claim 9: End-of-run conflict blocks are enforced

**Claim:** The independent audit exposed a gap in which an input involved in a duplicate conflict could remain unreferred or be authorized despite being blocked. The post-freeze fix adds review proposals for previously unreferred blocked inputs and prevents authorization of blocked inputs in managed runs, even when an APPROVE receipt exists.

**Evidence:** tests/test_conflict_release.py (275c5668), implementation fix 64d45abb and evaluation/POST-FREEZE-CHANGES.md.

**Checked by:** Claude Code reproduced the failure, implemented the fix and verified the results. The separate auditor session reproduced the conflict scenario again and confirmed the correction.

**Denominator:** 10 of the 15 new regression tests failed before the fix. All 15 passed afterward, and the full suite passed 219/219 tests.

HELDOUT-1 was not rerun. It had zero conflicts, and its recorded classifications, score and authorization outcomes remained unchanged.

## 2. What the evidence does NOT show

- My agent identifies historical Certified LCA filings. These filings do not prove that an employer currently offers visa sponsorship or that a particular applicant is eligible.
- The held-out accuracy of 77.5% is based on only 40 employers and does not establish the same accuracy across all employers or job postings.
- I made the final reference-label decisions with AI-assisted evidence interpretation. There was no second independent labeller, so agreement between different labellers was not measured.
- The held-out evaluation was performed only once. The live model could produce different responses in another run, so the results do not establish repeatability across multiple live runs.
- One entity-name discrepancy counted as P2 and one occupation error passed the independent checks in HELDOUT-1. The P2 result does not establish that the differently named employers were genuinely separate legal entities.
- Evidence was truncated for 18 of the 40 held-out inputs. Therefore, the model did not always receive every relevant candidate filing.
- The independent checker does not check occupational relevance by design (PLAN.md section 9.4). Failure case 4 demonstrated this limitation.
- The SEEDED_UNEXPECTED_ENTITY check relies on synthetic expected-entity information, which is not available for ordinary real-data inputs.
- The controlled-failure recovery used corrected fixture responses. It does not demonstrate that the live model corrected its own mistake.
- The Claude isolation checks do not establish complete operating-system-level isolation.
- Excluding prohibited personal-information columns does not guarantee that permitted fields, such as employer names, contain no personal information. No automated test directly verifies the saved DOL extract's keep-list columns.
- Only 3 of the 10 HELDOUT-1 referrals received human review decisions, including one DEFER. I did not complete a human review of all referred cases.
- The stranger run demonstrated synthetic replay reproducibility, not reproducibility of the private live-data evaluation.
- The post-freeze conflict-blocking fix was verified using synthetic regression tests. It was not evaluated through another held-out live run.
- Standalone receipt stores do not enforce the end-of-run conflict check. The managed-run protection relies on local state and conflict files that are not protected against deliberate modification.
- Private run records cannot be independently inspected using only the public repository.

## 3. Real vs SEEDED vs FIXTURE

I distinguish between results obtained using real data, results obtained using synthetic data, and responses prepared for deterministic replay.

| Run | Input data | Response source |
|---|---|---|
| Live smoke test | Synthetic | Actual Claude responses |
| DEV-1 | Real | Actual Claude responses |
| HELDOUT-1 | Real | Actual Claude responses |
| FAILCASES-1 | SEEDED synthetic | Hand-written FIXTURE responses |
| RECOVERY-1 | SEEDED synthetic | Corrected FIXTURE responses |
| Stranger demonstration | Synthetic | FIXTURE responses |
| Automated replay tests | Synthetic | FIXTURE responses |

Only HELDOUT-1 was used to evaluate predictions P1, P2 and P3. The development run was separate from the held-out evaluation.

The deliberately incorrect Northstar match was produced by a prepared fixture, not by the live Claude model. In the live smoke test, the model selected the correct Northstar entity.

I used the synthetic failure and recovery runs to demonstrate the behavior of the independent checks and human gate, rather than to claim improved real-data accuracy.

The historical evaluation runs used the frozen implementation at 0ff90d73. The subsequent conflict-blocking fix is documented separately in evaluation/POST-FREEZE-CHANGES.md.

## 4. What I checked myself

- I selected the 16 approved source columns for the DOL extract.
- I reviewed the development and held-out employer selection and made the final reference-label decisions.
- I personally opened two job posting links to confirm that the entries referred to companies rather than individuals.
- I compared the label-split hashes against the output from my Terminal.
- I approved the committed evaluation rules and decided not to tune the implementation after reviewing the development results.
- I questioned why the development summary reported zero matches on ambiguous labels while the comparison table showed one, and reviewed the explanation.
- I reviewed the held-out results and recorded whether my original predictions were met.
- I personally reviewed proposals and entered APPROVE, DEFER and REFUSE decisions during HELDOUT-1.
- I personally recorded the REFUSE decision for the incorrect Northstar proposal in FAILCASES-1.
- I opened both RECOVERY-1 evidence files in the Terminal and reviewed whether the cited filings belonged to the correct legal entities.
- I compared the SPLIT-FREEZE.md commit time with the TA's confirmation message.
- I reviewed the reported test results and staged changes before approving commits.
- I reviewed Sachin's stranger-run output and feedback and recorded the clarification he requested.
- I reviewed the initial audit and re-audit findings and approved the documented corrections.

The implementation, automated tests, hash checks, receipt integrity checks and preparation of factual run records were performed by Claude Code. My review of those reported results is not the same as independently performing every automated verification.


## 5. Held-out error analysis (9 of 40)

The original held-out evaluation produced 31 correct classifications and nine cases that were not P1-correct. Claude Code extracted the nine cases from the existing score and sealed evidence without modifying or repeating the evaluation. The detailed case-level report remains private because it contains employer names, posting titles and reference-label values.

| Pre-gate result compared with reference label | Cases | Labelled entity's filings truncated |
|---|---:|---:|
| Ambiguous instead of match | 4 | 3 |
| Ambiguous instead of no match | 1 | 1 |
| Match instead of ambiguous | 2 | 1 |
| Match instead of no match (occupation error) | 1 | 0 |
| Match with an incorrect or additional cited entity under the scoring rule | 1 | 1 |
| Total | 9 | 6 |

### Cautious errors: ambiguous classifications (5)

Five of the nine errors occurred because the agent returned ambiguous when the reference label was match or no match. The model's recorded explanations included uncertainty about which legal employer corresponded to a posting and uncertainty about occupational relevance.

Four of these five cases had truncated filings for the labelled entity. Incomplete evidence may have contributed to the model's uncertainty, but the existing records do not prove that truncation caused these errors.

These cases also demonstrate the distinction between classification accuracy and cautious behavior: referring an uncertain case can be appropriate even when it disagrees with the reference label.

### Matches on ambiguous reference labels (2)

Two cases were classified as match even though their reference labels were ambiguous. The cited entities in both cases corresponded to the labelled legal entities.

The disagreements appear to involve occupational relevance or the degree of certainty needed to establish a match. One of the two cases involved truncated filings. The reasons for the reference-label decisions cannot be established from the run records alone.

### Occupation error (1)

One case was classified as match when the reference label was no match. The model considered an existing filing occupationally relevant even though it did not meet the reference-label criteria.

This case did not involve truncation. It demonstrates a limitation beyond retrieval volume: the independent checker validates filing evidence but does not independently determine occupational relevance.

### Entity-name discrepancy under P2 (1)

One case was classified as match, but the model cited filings under both the labelled legal-entity name and a shorter employer name.

The frozen scoring rule treats these names as different because it normalizes only case and punctuation. Whether the shorter name represents a genuinely different legal entity is not established by the available data.

The P2 count remains one under the original rule. This case shows that entity-name normalization can affect the measured error count. The case also involved truncated filings for the labelled entity.

### Overall pattern

All nine cases passed the independent checks, and six involved truncated Certified filings for the labelled entity. None of the nine had a truncated candidate list.

These results suggest that employer identity resolution, occupational relevance and incomplete filing evidence are important areas for further investigation. Passing the independent checks does not establish that the resulting classification is correct.

The observed association with truncation does not establish causation. A controlled comparison on new evaluation data would be needed to determine whether different retrieval limits improve accuracy.

The original HELDOUT-1 result remains 31/40 (77.5%). No reference labels, scoring rules or historical run records were changed during this analysis.
