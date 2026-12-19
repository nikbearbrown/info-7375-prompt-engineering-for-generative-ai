# Frictional

**Author:** Swathi Baba Eswarappa  
**Dates:** December 10–18, 2026

## December 10 — Checking the actual DOL data

Initially, I thought the Q4 DOL file contained data for the entire fiscal year because the page and record layout mentioned October 2025 to September 2026. The actual date check showed that the Q4 file contained only decisions from July 1 to September 30, 2026.

I downloaded the remaining three quarterly files and checked all four for date coverage, column consistency and duplicate case numbers. Together, they contained 553,859 records with no duplicate case numbers.

I learned that I should verify the actual contents of a dataset rather than rely only on its documentation. Otherwise, I could have missed earlier filings and incorrectly classified employers.

## December 15 — Clarifying authorship before committing

I rejected Claude Code's suggested Co-Authored-By line for the SELECTION-RULE.md commit (80dea30f), because I had written the selection rule myself.

Next time, I would clarify authorship and commit-message requirements before committing, while still documenting actual AI contributions in SOURCES.md.

## December 15 — Manually checking the sample

Before freezing the development and held-out split, I checked that the four selection groups (24, 18, 13 and 5) added up to 60. I also opened two posting links myself to confirm that they referred to companies, not people, before freezing the split (55099062).

Next time, I would include these manual checks in my selection checklist from the beginning.

## December 15 — Missing keep-list decision

I chose the 16 columns on December 10 but never wrote them into DATA-BOUNDARY.md. When Claude Code started preparing the extraction tool on December 15, it noticed they were missing and refused to choose them for me.

I added my list in commit 05121df7.

Next time, I would write each decision into a committed document as soon as I make it.

## December 16 — Preventing evaluation-data leakage

During the disclosure check before committing the label freeze document, Claude Code identified three employer names that could reveal information about my reference labels.

I removed those details from the public document while keeping the original evidence outside the repository (8c7fa327).

Next time, I would check documents for evaluation-data leakage before preparing them for a commit.

## December 16 — Isolation pre-flight failure

The first Claude isolation pre-flight failed because the startup inventory still showed built-in plugins and agents. I kept the original failed run instead of overwriting it.

After investigating the available settings, I approved a revised check. The revised pre-flight explicitly allowed four identified built-in plugins and five identified built-in agents. All six checks passed in the second run (20261217T031005Z; script committed in 12c091d2).

However, this did not establish operating-system-level isolation.

Next time, I would investigate the CLI's built-in components before defining the checks. I would also distinguish application-level restrictions from an actual OS-level sandbox.

## December 16 — Writing gate tests before implementation

I committed the gate tests before implementing the gate (ed737834). All 19 tests initially failed because the required interface was missing.

After adapting the JS5 gate, all 19 passed without changing the tests (183485ab).

I would follow the same approach in future projects because it helps me avoid changing the expected behavior just to make the implementation pass.

## December 17 — Rejecting a test that contradicted the plan

Claude Code pointed out that a suggested test for occupation mismatch contradicted my PLAN because the independent checker was not designed to judge occupational relevance.

I accepted the correction and kept the deliberate failure to demonstrate this limitation (53609c5d).

Next time, I would check that each test follows the actual responsibilities defined in my plan.

## December 17 — Symbolic-link regression failure

A regression test for symbolic links exposed a weakness that could allow writes outside the permitted run directory. Four of the five regression tests failed before the fix, while one already passed.

I retained the failing tests and approved the correction. All five tests passed afterward (320cb417, 2d6b9f38).

Next time, I would include these security checks when designing the permission policy instead of adding them later.

## December 17 — Understanding the development metrics

While reviewing the development results, I questioned why the summary showed zero matches on ambiguous labels while the comparison table showed one.

After investigating, I understood that the summary counted only cases with an unresolved legal entity. I kept the scoring rules unchanged and clarified the reporting (94845592).

Next time, I would define the metric names more precisely before implementation.

## December 17 — Predictions that did not match the results

My held-out results did not meet two of my three initial evaluation predictions. Only 31 of 40 classifications were correct, and 10 cases were referred because of ambiguity.

The original scoring rule also identified one incorrect legal-entity match and one occupation error that passed the independent checks. I recorded the actual outcomes without tuning or repeating the run (34682bfb, 6ddcebb0).

The later error analysis identified uncertainty about whether the entity-name discrepancy represented genuinely different employers. I preserved the original score and documented this uncertainty separately.

Next time, I would consider these limitations more carefully when setting my predictions.

## December 17 — Distinguishing uncertainty from refusal

I reviewed three proposals and personally recorded APPROVE, DEFER and REFUSE. I deferred one proposal because the displayed evidence was incomplete rather than concluding that no relevant filing existed.

All three receipts passed the integrity check, and the held-out score remained unchanged (6d9cc6f2).

Next time, I would be more careful about distinguishing incomplete evidence from evidence that should be refused.

## December 17 — Checking permission and publication timestamps

While drafting SOURCES.md, Claude Code flagged that SPLIT-FREEZE.md, containing two company names, had already been committed.

When I compared the commit time with the TA's message, I found that it was committed locally about 30 minutes before receiving confirmation on December 15.

Claude Code checked the reflog and confirmed that the first recorded push from my local repository to my GitHub fork happened on December 17, after the confirmation. I documented both timestamps in SOURCES.md (c150e1d8).

Next time, I would obtain confirmation before committing any data-derived information, even locally.

## December 17 — Controlled failure and recovery

The live smoke test did not produce the incorrect Northstar match that I predicted. Instead, the deliberately incorrect match was produced using a prepared SEEDED fixture.

The independent checker detected the incorrect entity, and I personally recorded a REFUSE decision. I reviewed the two corrected recovery evidence files after RECOVERY-1 passed (426eec77).

I recorded that the recovery used corrected fixture responses rather than claiming that the live model corrected its own mistake.

Next time, I would separately evaluate live recovery so that deterministic fixture recovery and actual model recovery are not confused.

## December 17–18 — Stranger-run instructions were not fully clear

Sachin successfully cloned my project, ran all 204 tests and reproduced the synthetic demonstration. However, he needed clarification during the demo and again before recording a human-gate decision.

He asked which decision he should select and whether he needed to review every proposal. Instead of deciding for him, I directed him back to the evidence and README instructions.

He completed the review independently and recorded a REFUSE decision on December 18. His questions and feedback showed that the instructions needed clearer explanations of the expected test errors, reason field, fingerprint confirmation and number of proposals to review.

I accepted this feedback and approved the README improvements in 0447435a. I documented the original stranger run separately in STRANGER-RUN.md (e926add7, 8ffc6496).

Next time, I would test my instructions with someone unfamiliar with the project earlier in development.

## December 18 — The first audit exceeded my predicted issue counts

I expected the first Frictional audit to identify zero P0 issues and one to three P1 issues. Instead, the separate auditor session reported one P0, seven P1 and five P2 findings.

I did not change my prediction to match the result. The first audit identified issues in both the documentation and implementation, including a gap between recording a conflict block and actually enforcing it.

I accepted the genuine findings and approved the initial documentation corrections in bd5f31ea.

Next time, I would include an independent audit earlier rather than relying only on the implementation tests and my own review.

## December 18 — Expanding an incomplete proposed fix

Claude Code's initial proposed fix focused on enforcing conflict blocks for inputs that already had review proposals. The proposal explicitly identified the previously unreferred first citer as a gap but recommended leaving it outside the scope of the fix.

After reviewing the audit finding and the proposed scope, I decided to include the previously unreferred first citer and prevent premature authorization in managed runs.

I approved 15 new regression tests before implementing the correction (275c5668).

Ten of these tests failed against the original implementation, while all existing 204 tests continued to pass.

This showed that a fix could address one symptom while leaving another part of the same problem unresolved.

Next time, I would reproduce the complete failure scenario before approving an implementation change.

## December 18 — Preserving the original evaluation after an implementation fix

After the conflict-blocking correction, all 219 tests passed (64d45abb).

I did not rerun HELDOUT-1 or replace the original freeze record. Instead, I approved a separate POST-FREEZE-CHANGES.md document recording the old and new hashes.

Claude Code verified that the held-out run had zero conflicts and that its recorded authorization outcomes remained unchanged. Synthetic comparisons also verified that sealed evidence and scorer results were not changed by the new conflict-handling step.

I learned that correcting a system after evaluation does not require replacing the original evaluation evidence. The version used to produce the results should remain identifiable.

Next time, I would explicitly plan how post-evaluation changes will be documented before performing the evaluation.

## December 18 — The re-audit found new documentation problems

After the first corrections, the auditor rechecked the system in a separate session. It confirmed that the main conflict-blocking issue was fixed and that all 219 tests passed.

However, the README still told users to expect 204 tests, and it did not clearly explain the difference between the frozen evaluation version and the current implementation.

I approved the documentation corrections in 1fa69e3b without changing the historical stranger-run results or evaluation scores.

Next time, I would include documentation consistency in the completion checklist whenever a code change affects test counts, execution behavior or version references.

## December 18 — Correcting the auditor's keep-list finding

The auditor reported that no keep-list test existed, and this was initially reflected in my P5 outcome.

During verification, Claude Code found test_keep_list_columns_only in tests/test_retrieve.py. That test checks synthetic filings sent to the model, not the saved DOL extract.

I corrected the prediction outcome to distinguish the existing test from the missing test I had originally predicted. P5 remained not verifiable as written (9e306f92).

I learned that an auditor's findings should also be checked against the actual code and tests. A useful audit can still contain an imprecise statement.

Next time, I would verify the exact scope of any test before accepting a claim that the test exists or is missing.

## December 18 — Investigating the entity-name discrepancy

During the detailed held-out error analysis, the private evidence showed that the single P2 case involved citations under the labelled legal-entity name and a shorter employer name.

My frozen scoring rule treated them as different names. However, the evidence did not establish whether they represented genuinely different legal entities.

I preserved P2 = 1 and the original accuracy of 31/40. I documented the uncertainty in EVIDENCE.md and the Gap Account rather than retroactively changing the scoring rule (e915f89b, 97826699).

Next time, I would account for employer aliases and legal-name variations when designing the entity comparison rules, and evaluate those rules using new reference examples.

## December 18 — Rechecking the truncation count

Claude Code's initial summary of the nine held-out errors reported that five involved truncated filings.

A review of the detailed private report identified an additional truncated case that had been omitted from the summary. I requested a read-only recount of the sealed evidence, and Claude Code confirmed that the correct number was six out of nine.

The corrected count was included in EVIDENCE.md (e915f89b). I did not change the original score or historical run records.

Next time, I would cross-check aggregate summaries against their underlying records before including them in a final report.

## December 18 — Making verification claims more precise

While preparing AUDIT-NOTE.md, Claude Code identified two factual inaccuracies. The isolation limitation referred to one built-in plugin instead of four plugins and five agents, and the retrieval-limit citation referred to only one PLAN section.

I accepted both corrections and approved the updated document in 97826699.

Next time, I would verify references against their exact source sections and distinguish the claims I personally verified from results checked by an automated tool.

## December 18 — Checking the project against the brief

During a read-only compliance review, Claude Code identified one missing requirement and six requirements that were only partly addressed.

I reviewed the findings and completed the missing documentation, including the agentic-elements map, judgments of audit findings, the limits of the AI auditor, data-boundary corrections and the evidence-command reference (ea159e86, b6814724, a68dc60a, 4e10379e).

The subsequent review confirmed that all nine targeted compliance items were present.

Next time, I would check the assignment requirements individually throughout the project rather than waiting until the final submission stage.

## December 18 — The contest channel did not work

While preparing DATA-BOUNDARY.md, I proposed GitHub Issues as a way for affected employers or job seekers to contest an incorrect result.

Claude Code checked the repository settings and found that Issues was disabled on my fork.

I enabled Issues and updated the document with the direct link. Claude Code subsequently confirmed that the GitHub API reported has_issues as true (a68dc60a).

Next time, I would verify that a proposed contact channel works before documenting it.

## December 18 — Correcting my artifact description

While preparing ARTIFACT.md, the initial description included retrieval limits as part of the run configuration.

Claude Code identified that these limits were fixed in the implementation rather than adjustable through the run configuration.

I corrected the artifact description before committing it so that it did not imply a capability the system did not provide.

Next time, I would compare descriptions of configurable behavior directly against the implemented configuration and code.

## December 18 — Making authorship disclosures consistent

During the final documentation review, Claude Chat pointed out that the authorship statements in SOURCES.md were inconsistent with the AI assistance disclosed in AUDIT-NOTE.md. Claude Code also requested clarification about the attribution of specific contributions.

I updated SOURCES.md to distinguish my original project decisions, personal observations and final judgments from AI-assisted implementation, drafting, organization and verification (3fc7df50).

Next time, I would maintain the authorship and contribution record throughout the project rather than updating it mainly near submission.

## December 18 — Confirming submission details and preserving synthetic evidence

At 10:46 PM ET, the TA confirmed through Microsoft Teams that Brutalist was allowed, a video link was sufficient and personal or sensitive information should not be exposed.

I retained the clarification privately and approved the inclusion of screened raw synthetic evidence rather than publishing the private real-data run folders.

Claude Code screened and copied the FAILCASES-1, RECOVERY-1 and SMOKE-LIVE run folders. All 29 previously recorded SHA-256 values matched, and all 219 tests passed (0b70b07b).

I also retained the distinction between predefined fixture responses and actual Claude responses on synthetic inputs.

Next time, I would clarify recording requirements and plan the publication boundary for raw evidence earlier in the project.

## Remaining unresolved work

Although the implementation and regression tests now pass, I have not established independent occupational verification, complete legal-entity resolution, tamper-proof receipt storage or OS-level isolation.

The held-out sample was limited to 40 employers and one live run. The recovery demonstration used corrected fixture responses, and the private-data evaluation cannot be fully reproduced from the public repository.

The reference labels were decided by one person, without a second independent labeller. Seven of the ten held-out referrals have no human decision, and the proposal with a DEFER decision remains pending.

The contest process described in DATA-BOUNDARY.md section 9.4 is proposed but has not been exercised by affected employers.

I recorded these limitations rather than claiming that they were resolved by the final fixes.

This log records actual project events, corrections and decisions. I used AI assistance to organize and expand the entries from the original notes and recorded project history.
