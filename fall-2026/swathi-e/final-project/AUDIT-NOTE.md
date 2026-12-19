# Audit note

**Date:** December 17–18, 2026  
**Author:** Swathi Baba Eswarappa

## 1. Frictional audit findings

### Initial independent audit

On December 18, 2026, I requested a read-only audit in a separate Claude Code session. The auditor examined the project at commit 8ffc6496 without modifying the repository, making live model calls or rerunning historical evaluations.

The initial findings were:

| Severity | Number |
|---|---:|
| P0 | 1 |
| P1 | 7 |
| P2 | 5 |
| Total | 13 |

Before implementation, my P7 prediction was that the first audit would identify zero P0 issues and one to three P1 issues. The actual result did not meet this prediction. I preserved the initial audit counts in PREDICTIONS.md.

### Findings and actions

| Finding | Severity | Issue | Judgment | Action |
|---|---|---|---|---|
| 1 | P0 | Incorrect failure count in the README | Genuine. The documented count was incorrect. | Corrected the count from five to six in bd5f31ea. |
| 2 | P1 | End-of-run conflict blocks were recorded but not enforced | Genuine. The implementation did not fully enforce the planned restriction. | Added failing regression tests in 275c5668 and implemented the fix in 64d45abb. |
| 3 | P1 | Live smoke-test evidence was not documented in the repository | Genuine. The evidence reference was insufficient. | Added evaluation/SMOKE-LIVE-RESULTS.md in bd5f31ea, including the available hashes and limitations. |
| 4 | P1 | No analysis of the nine held-out errors | Genuine. Aggregate accuracy alone did not explain the observed errors. | Added an aggregate error analysis to EVIDENCE.md in e915f89b. |
| 5 | P1 | Controlled recovery used corrected fixture responses | Genuine. Fixture recovery does not establish live model self-correction. | Retained this as an explicit limitation rather than claiming live model self-correction. |
| 6 | P1 | P5 referred to a test of the saved DOL extract that does not exist | Partly genuine. The absence of a saved-extract test is real, but the broader claim that no keep-list test exists was a false positive. | Corrected the prediction outcome in 9e306f92. |
| 7 | P1 | Evidence, Frictional and Gap Account documents were missing from the repository | Genuine at the time of the audit. The planned documents were not yet committed. | EVIDENCE.md committed in e915f89b, AUDIT-NOTE.md in 97826699 and FRICTIONAL.md in 223f363a. |
| 8 | P1 | Some verification claims depend on private run records | Genuine. Public summaries do not provide full independent verification of private records. | Clarified responsibility for verification in SOURCES.md. Full independent verification from the public repository remains unavailable. |
| 9 | P2 | README did not identify all rejected command-line options | Genuine. The documentation was incomplete. | Corrected in bd5f31ea. |
| 10 | P2 | README wording about fingerprint binding was imprecise | Genuine. The wording needed to describe exactly how the decision is bound to the reviewed proposal. | Corrected in bd5f31ea. |
| 11 | P2 | Some fingerprinted proposal fields are not displayed during review | Genuine. The reviewer cannot directly inspect every fingerprinted field through the review screen. | Retained as a known limitation in the Gap Account. |
| 12 | P2 | Python 3.9.6 compatibility was supported by a circular README reference | Genuine. The README reference alone was not independent evidence. | Replaced with the December 18 audit and builder test results in 1fa69e3b. |
| 13 | P2 | The auditor did not independently perform the GitHub clone or verify external permissions | Genuine evidence limitation, rather than an implementation defect. | Retained as an evidence limitation. The separate stranger run and my records provide supporting evidence, but the auditor did not verify these independently. |

### Test-first conflict-blocking fix

The most significant implementation issue was finding 2. When multiple employers cited the same filing, the end-of-run check recorded the conflict, but a blocked input could still remain a match without a review proposal or become authorized despite the conflict.

I approved a test-first correction. Claude Code added 15 regression tests in commit 275c5668. Ten of these tests failed against the existing implementation, while all original 204 tests continued to pass.

The fix in 64d45abb changed agent/loop.py and agent/gate.py. Previously unreferred blocked inputs now receive an end_of_run_conflict review proposal. Managed runs cannot authorize release before completing their end-of-run conflict check, and blocked inputs cannot be authorized even when an APPROVE receipt exists.

After the fix, all 219 tests passed.

The original frozen implementation, historical evidence and evaluation scores were preserved. HELDOUT-1 was not rerun. It had zero conflicts, and a read-only comparison confirmed that its authorization outcomes remained unchanged.

The changes and original and updated file hashes are recorded separately in evaluation/POST-FREEZE-CHANGES.md.

### Independent re-audit

The separate auditor session reviewed the fixes at commit 64d45abb and independently reproduced the conflict scenario using synthetic data. It confirmed that the previously unreferred first citer received a review proposal and was not authorized for release.

All 219 tests passed on Python 3.12.2 and Python 3.9.6.

The re-audit reported the following status for the original 13 findings:

| Status | Number |
|---|---:|
| Fixed | 5 |
| Partly fixed | 1 |
| Still open | 7 |

The re-audit also identified five new findings:

| Severity | Number |
|---|---:|
| P0 | 1 |
| P1 | 1 |
| P2 | 3 |

The new P0 concerned the outdated README test count after adding 15 regression tests. The new P1 concerned the missing explanation distinguishing the frozen implementation from the current implementation. The three new P2 findings concerned the provenance file hash, the smoke-test evidence reference and the distinction between an APPROVE receipt and authorization.

### My judgment of the new re-audit findings

| Finding | Severity | Issue | Judgment |
|---|---|---|---|
| 1 | P0 | Outdated README test count | Genuine. Adding 15 regression tests increased the total from 204 to 219, but the README was not updated immediately. |
| 2 | P1 | Missing distinction between the frozen implementation and current implementation | Genuine. The documentation needed to explain that the historical evaluation preceded the conflict-blocking correction. |
| 3 | P2 | Missing updated provenance file hash | Genuine. The post-freeze record needed to account for the changed provenance document. |
| 4 | P2 | Insufficient smoke-test evidence reference | Genuine. The prediction outcome needed a reference to the newly committed smoke-test evidence. |
| 5 | P2 | Insufficient distinction between APPROVE and authorization | Genuine. A recorded APPROVE decision does not necessarily authorize use when an end-of-run conflict block exists. |

I accepted all five new findings because they identified actual documentation or evidence gaps. The first finding also showed that correcting an implementation problem can introduce a new documentation inconsistency if related records are not updated.

These findings were addressed through documentation changes:

- 1fa69e3b corrected the README test count, explained the post-freeze changes, documented the provenance hash and clarified that an APPROVE receipt cannot override a conflict block.
- 9e306f92 completed the remaining prediction outcomes and added the stronger smoke-test evidence reference.
- e915f89b added the verified evidence claims and held-out error analysis.

These final documentation changes were checked by Claude Code after the re-audit. I do not claim that another independent audit of all the final deliverables was performed.

### Correcting the auditor's own finding

The auditor originally reported that no keep-list test existed. During verification of P5, the builder identified test_keep_list_columns_only in tests/test_retrieve.py.

However, that test checks the columns in synthetic filings passed to the model rather than the saved DOL extract itself. Therefore, the P5 prediction remains not verifiable as written, but the original audit statement was too broad.

The prediction outcome was corrected to reflect this distinction.

This demonstrated that the findings of an independent AI auditor also require verification against the actual implementation and tests.

### Remaining limitations

The audit and re-audit improved the project, but they did not establish that every risk was resolved.

The controlled recovery remains fixture-based. Private evaluation records cannot be independently inspected through the repository alone. Some fingerprinted proposal fields are not displayed during review, and the conflict-blocking mechanism depends on local run-state and conflict files.

The saved DOL extract also lacks the specific automated keep-list test originally predicted.

These limitations are retained rather than reported as resolved implementation findings. The Gap Account below describes what remains missing, why it matters and what further work would close each gap.

## 2. Gap Account

### Gap 1: Occupation is never checked independently

**What is missing:** The independent checker verifies filing evidence but does not evaluate occupational relevance. This is a known limitation defined in PLAN.md section 9.4. In FAILCASES-1, the occupation mismatch was not detected. HELDOUT-1 also contained one occupation error that passed the independent checks.

**Why it matters:** An employer may have Certified filings for a different occupation from the current job posting. A correct employer match alone does not establish that the historical filing is relevant to the position.

**What would close it:** I would add a separate occupation verification mechanism using job titles, SOC codes and clearly defined relevance rules. I would test it against deliberately mismatched occupations and independently labelled real examples before relying on it.

### Gap 2: Incorrect legal-entity matches can pass the checks on real data

**What is missing:** The independent checker does not guarantee that the selected legal entity is the intended employer. SEEDED_UNEXPECTED_ENTITY works using known synthetic expected entities, which are not available during normal real-data execution.

In HELDOUT-1, one of the 21 pre-gate matches was counted as an incorrect legal-entity match under the frozen scoring rule and passed the independent checks.

Further examination showed that the model cited both the labelled legal-entity name and a shorter employer name. My scoring rule normalizes case and punctuation but does not resolve aliases or legal-entity suffix differences. The available evidence does not establish whether these names represent different legal entities. Therefore, P2 = 1 remains the correct recorded result under the frozen rule, but it may overstate actual wrong-entity errors.

**Why it matters:** Companies with similar names may be incorrectly linked to historical filings belonging to a different employer. This could give the user misleading evidence about the employer's filing history. At the same time, differences in the recorded employer names can affect the evaluation score without establishing that the underlying companies are different.

**What would close it:** I would strengthen entity verification using independently sourced company names, aliases, locations and other reliable identifying information. When the entity cannot be verified, I would require human review instead of accepting the match. I would also evaluate improved normalization rules against new labelled examples without changing the original HELDOUT-1 score.

### Gap 3: Truncated candidate evidence

**What is missing:** The agent provides at most 10 candidate legal employers per input and at most 30 of the newest Certified filings per candidate (PLAN.md sections 2 and 9.3). In HELDOUT-1, evidence was truncated for 18 of the 40 inputs under one or both limits.

The subsequent error analysis found that six of the nine cases that were not P1-correct involved truncated Certified filings for the labelled entity. None of these nine cases had a truncated candidate list.

**Why it matters:** A relevant legal employer or filing may exist outside the displayed evidence. Incomplete evidence can create uncertainty or cause the system to miss a relevant filing. During one of my human reviews, I chose DEFER because the available evidence was incomplete. However, the association between truncation and errors does not establish that truncation caused them.

**What would close it:** I would introduce additional targeted retrieval based on employer identity, posting title or occupation while retaining explicit tool and runtime budgets. I would compare the results against the current retrieval limits using independently labelled examples and continue referring cases when the evidence is insufficient.

### Gap 4: One labeller and one held-out run

**What is missing:** I made the final reference-label decisions with assistance interpreting the available evidence. There was no second independent labeller, so I did not measure agreement between labellers. I also performed the held-out evaluation only once using live Claude responses.

**Why it matters:** My own interpretation of employer identity and occupational relevance may influence the reference labels. The reported accuracy of 31/40 may also depend on the responses produced during this particular run, because the live model could respond differently on another occasion.

**What would close it:** I would ask a second person to independently label the same cases using the approved labelling guide, measure agreement and investigate disagreements. In a future evaluation, I would also conduct multiple predefined live runs with the same frozen configuration and report the variation in results. I would preserve HELDOUT-1 rather than overwrite it or selectively report a better result.

### Gap 5: Receipts are not tamper-proof

**What is missing:** Gate receipts are stored as local files with SHA-256 integrity checks. As stated in GATES.md section 8.2, the integrity check can detect changes that do not match the recorded hash, but someone with sufficient file access could modify a receipt and replace its hash. The receipts are not digitally signed.

**Why it matters:** Passing an integrity check does not independently prove that a receipt has never been deliberately modified. Someone with access to the receipt and its integrity information could potentially change the recorded decision, reason or timestamp.

**What would close it:** I would use digitally signed receipts with signing keys protected from the agent and unauthorized users. I would also consider an append-only audit log stored separately from the run directory. I would test whether unauthorized modifications are detected and whether original decisions remain available for verification.

### Gap 6: No OS-level sandbox for claude -p

**What is missing:** The isolation pre-flight and per-call checks verify specific observable conditions, such as the absence of available tools and MCP servers, and the use of an empty temporary working directory. However, the checks allow a fixed list of four built-in plugins and five built-in agents rather than requiring none. These checks do not establish operating-system-level isolation.

**Why it matters:** Disabling tools through CLI settings and verifying startup information does not prove that the process is technically prevented from accessing every unauthorized file, subprocess or network destination. Application-level controls should not be treated as a complete security guarantee.

**What would close it:** I would run the model CLI in a restricted operating-system sandbox or isolated container with explicitly permitted files, subprocesses and network destinations. I would add tests that attempt prohibited operations from inside that environment and verify that the operating system blocks them.

### Gap 7: Incomplete human review of referred cases

**What is missing:** HELDOUT-1 produced 10 human-review referrals. I recorded decisions on three proposals: one APPROVE, one REFUSE and one DEFER. Seven proposals received no decision, and the deferred proposal remains pending. The four referrals from DEV-1 also remain without human review decisions.

**Why it matters:** The human gate was demonstrated using actual decisions, but I did not complete the review of the entire queue. Therefore, I cannot claim that every ambiguous case was resolved or that complete human review would improve the overall classification accuracy.

**What would close it:** I would review the remaining seven held-out proposals and obtain additional evidence for the deferred case. I would also review the four outstanding development proposals. I would record each decision and its reason, and measure the time required to review the queue. Any post-review assessment would be reported separately without modifying the original sealed held-out score.

### Gap 8: Controlled recovery relies on corrected fixtures

**What is missing:** RECOVERY-1 used hand-written corrected responses. Both inputs passed after replaying those responses, but the live model did not independently recover from the original controlled failure.

**Why it matters:** Passing RECOVERY-1 verifies that the system can accept corrected evidence. It does not establish that the model can recognize and correct its own mistake without intervention.

**What would close it:** I would design a separate live recovery evaluation with predefined retry conditions and expected outcomes. I would measure whether the model can correct invalid citations without replacing its response manually.

### Gap 9: Incomplete display of fingerprinted fields

**What is missing:** The independent audit found that model_classification, input_id and evidence_sha256 are included in the fingerprinted proposal but are not all explicitly displayed during human review.

**Why it matters:** The reviewer confirms a fingerprint that covers more information than is directly visible on the review screen. This limits the claim that every fingerprinted field was personally inspected by the reviewer.

**What would close it:** I would display every decision-relevant fingerprinted field or provide a clear way to inspect the complete proposal before confirmation. I would also add tests comparing the displayed fields against the fields covered by the fingerprint.

### Gap 10: Remaining limitations of conflict-blocking enforcement

**What is missing:** The post-freeze fix enforces conflict blocks for managed runs, but standalone receipt stores do not perform the same conflict check. The mechanism relies on local run-state and conflict files that can be deliberately modified. Additionally, a blocked proposal whose independent check passed can receive an APPROVE receipt even though authorization remains denied.

**Why it matters:** A recorded approval is not always equivalent to permission to use the result. The current mechanism also does not protect against deliberate tampering with its local records.

**What would close it:** I would protect the run-state and conflict records, strengthen the distinction between managed and standalone stores, and make the conflict-block status explicit during human review. I would verify these changes through negative tests and a separate security review.

### Gap 11: Limited independent verification of private data

**What is missing:** The real DOL extract, reference labels and detailed live-run records remain private under the project's data boundary. Additionally, there is no automated keep-list test of the saved DOL extract itself. The existing keep-list test covers synthetic filings passed to the model.

**Why it matters:** An external reviewer can reproduce the synthetic demonstration but cannot independently reproduce every real-data claim from the public repository alone. Excluding personal-information columns also does not establish that permitted fields contain no personal information.

**What would close it:** I would add a direct schema-validation test for the saved extract, preserve additional non-disclosing verification records and arrange controlled access for an authorized independent reviewer. I would retain the data boundary rather than publish private data simply to make the evaluation easier to reproduce.

### Gap 12: What an AI audit session could never reach

**What is missing:** The independent AI audit was limited to the available repository files, code, tests and recorded evidence. It could inspect the implementation and reproduce synthetic behavior, but it could not independently establish every fact outside that environment.

The private DOL extract, reference labels and detailed historical evaluation records were not available through the public repository alone. The auditor could examine the documented labelling rules and result summaries, but it could not establish that every reference-label decision was actually correct.

The auditor also could not independently verify my WhatsApp exchanges with the stranger-run participant, the behavior of the project on his machine or the permission communicated by the TA. It could examine recorded receipts and their integrity mechanisms, but those records alone could not independently establish that I personally entered each decision.

The audit did not include the perspectives of the employers represented in the filing data. It also did not establish how the live model would behave on another day. Because both the builder and the separate AI auditor used Claude, they could share assumptions or reasoning weaknesses.

**Why it matters:** A technically successful audit is not the same as independent confirmation of every real-world fact. Passing automated tests, checking hashes and reviewing documentation cannot replace external observation, independent human judgment or confirmation from people affected by the system.

The keep-list finding demonstrated this limitation. The auditor reported that no keep-list test existed, but further inspection identified an existing test with a narrower scope.

**What would close it:** I would arrange a human-led review with controlled access to the relevant private records, obtain independent reference labels and investigate disagreements. I would also preserve appropriate consent and permission records and obtain direct observations from additional stranger-run participants.

For employer identity and occupational relevance, I would seek reliable independent evidence and consider feedback from affected employers or knowledgeable reviewers. I would conduct additional predefined live evaluations on separate data without changing the original HELDOUT-1 results.

I would use an AI audit as one layer of verification rather than treating it as a substitute for independent human judgment or direct real-world evidence.

## 3. Audit conclusion

The audit identified a genuine gap between the planned conflict-blocking behavior and the implementation. The test-first fix and subsequent re-audit provided stronger evidence that the intended behavior is now enforced in managed runs.

The evaluation results remain those of the original frozen implementation. The later fixes do not establish improved held-out accuracy, and the remaining gaps are not treated as completed work.

The audit findings, regression tests, commit history and documented limitations provide a record of what was tested, what changed and what remains unverified.

I prepared my original Gap Account and made the project decisions. I used AI assistance to organize the audit findings, expand the document, suggest interpretations of the findings and check factual accuracy. I reviewed the suggested judgments against the available evidence and accepted the final judgments as my decisions.
