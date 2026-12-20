# Final Project — Plan

Date: December 16, 2026
Author: Swathi Baba Eswarappa

## 1. The agent loop

Observe: Read the employer name and job posting title
from the input.

Retrieve: Search the frozen DOL slim dataset for candidate
employers and historical filings.

Decide: Assess employer identity and occupational relevance.
Produce a structured classification of match, no match or
ambiguous, with supporting evidence where applicable.

Check: Independently verify cited evidence against the
source dataset.

Record: Save the checked pre-gate classification and
supporting evidence before any human intervention.

Gate: Place uncertain employer identities or occupational
matches in a persistent human-review queue and continue
processing the remaining employers. Review the queue
separately after the evaluation run.

Stop: End processing when all employers are processed,
the budget is exhausted, the owner pauses the run or
an unrecoverable validation failure occurs.

Pending human-review items do not stop the automated
evaluation of the remaining employers.

## 2. Claude's responsibility

Claude receives the employer name, posting title and
necessary candidate filing evidence from the approved
keep-list columns.

For each candidate entity, Claude receives filing counts
by status and at most 30 of its newest Certified filings.
At most 10 candidate entities are sent per employer.

The retrieval and truncation rules must be deterministic.
If these limits prevent confident resolution, the system
returns ambiguous instead of guessing. Absence of relevant
evidence in a truncated sample alone does not establish
a no-match classification.

Claude returns a structured classification, reasoning and
supporting case numbers.

Python independently verifies the cited cases, filing
status, employer attribution and evidence consistency.

The independent checker must not import matcher code.
It must detect whether a filing has been attributed to
more than one employer. For seeded cases, filings must
only be linked to their expected entities.

I plan to reuse the claude -p approach from JS1, subject
to confirming it works in the final project environment.

Replay mode will use saved responses and synthetic
fixtures without requiring an API key. Replay results
will be distinguished from actual model-run results.

## 3. Budget and stop conditions

Maximum employers per evaluation run: 40.
Maximum tool calls per employer: 10.
Maximum tool calls per run: 400.
Maximum model calls per employer: 2.
Maximum model calls per run: 80.
Maximum active runtime per run: 30 minutes.

There is one initial model call and at most one retry
if the response is invalid JSON or fails schema validation.

The runtime budget includes active processing and model
execution but excludes human waiting time.

The system persists its state when paused and resumes
only through an explicit owner action. Resuming does
not reset the accumulated budget.

All limits are enforced in code rather than relying
on the model to decide when it is finished.

## 4. Refusal and human-review paths

The system refuses to produce or release an unsupported
positive result when:

- Required dataset hashes do not match.
- A cited case does not exist in the dataset.
- Filing evidence is incorrectly attributed.
- A non-Certified filing is used as positive evidence.
- The independent consistency check fails.
- The model response remains invalid after the retry.
- The execution budget is exceeded.
- An action violates the permission policy.

Uncertain employer identity or occupational relevance
results in an ambiguous classification and an item in
the human-review queue rather than a forced match.

The human gate supports APPROVE, REFUSE and DEFER.
Each decision is bound to the exact proposal reviewed
using its SHA-256 fingerprint.

Every gate decision, including refusal and deferral,
must produce a persistent receipt.

Approval does not authorize job applications or establish
current visa eligibility or sponsorship availability.

## 5. Evidence at each step

Observe: Input identifier, employer name, posting title
and input dataset identity.

Retrieve: Search terms, candidate entities, retrieved case
numbers, truncation information and tool-call counts.

Decide: Model response, structured classification,
reasoning, retry count and execution mode.

Check: Independent verification results and any detected
errors or conflicts.

Record: Immutable pre-gate classification and supporting
evidence.

Gate: Proposal fingerprint, reviewer decision, timestamp,
reason and persistent receipt.

Stop: Final run status, budget consumption, processed
employer count, outstanding reviews and stop reason.

Fixture, replay, actual model and human-review evidence
will be distinguished in the final evaluation.

## 6. Data and fresh-clone execution

The real development and held-out evaluations search
the same full frozen DOL slim dataset.

The searchable filing corpus will not be restricted using
reference labels or manually selected positive examples.

The repository will contain synthetic fixtures and a
replay mode for a reproducible fresh-clone demonstration.

Real evaluation requires obtaining the original four DOL
source files and building the slim dataset using
build_slim.py.

After the held-out run is finalized, I will preserve the
retrieved keep-list filing evidence for independent
offline verification, subject to documented data
permissions.

Before committing retrieved rows, I will screen them
for person-like employer names and apply the exclusion
requirements in DATA-BOUNDARY.md Section 7.

These retrieved rows will not be presented as an
independent reproduction of the full retrieval process.

DATA-BOUNDARY.md and README.md will document the distinction
between synthetic demonstration and real evaluation.

## 7. Evaluation sequence

1. Complete and commit the pre-build plan, action-surface
   map, gate contract and gate test cases.

2. Implement the agent in an isolated development workspace.

3. Run development evaluation using only the 20 development
   inputs and their corresponding reference labels.

4. Tune using development results only.

5. Freeze the implementation, configuration and scoring
   rules before accessing held-out results.

6. Execute one designated held-out evaluation on the 40
   held-out inputs. Preserve the original results.

7. Score P1, P2 and P3 using the system's pre-gate
   classifications according to the original predictions.
   Human decisions must not change the scored predictions.

8. Review the persistent human-review queue separately.
   Report the number referred, approved, refused, deferred
   and still pending.

9. Execute the five deliberate failure cases separately
   from the reference evaluation.

10. Trigger the predicted controlled failure, demonstrate
    independent detection and document reviewed recovery.

11. Complete the audit, evidence, limitations and final
    sign-off without changing frozen reference labels or
    improving scores through held-out tuning.

## 8. Build decisions (December 17, 2026)

1. One tool call means one retrieval query against the
   slim DOL dataset. Model calls are counted separately.

2. Python will generate a maximum of five search terms
   using the employer name and normalized variants.
   Searches will include both employer names and DBA names.

3. Only filings with the exact status Certified will
   count as positive evidence. All other statuses will
   still be included in the filing counts.

4. Ambiguous classifications and failed independent
   checks will enter the human review queue. P3 will
   count ambiguous classifications, not all referrals.

5. If an independent check fails, the classification
   will be scored as ambiguous. The original model
   classification and failure reason will be preserved.
   A failed check cannot be overridden by approval.

6. checks.py will read the source dataset independently
   without importing retrieve.py, model.py or loop.py.

7. Duplicate case numbers attributed to different employers
   will be checked during processing and again at the end
   of the run. Late conflicts will be recorded separately
   and affected results blocked from release. Previously
   sealed records will not be modified.

8. I will use a PAUSE file inside the run directory
   to pause processing between employers. Resuming will
   preserve the existing state and budget counters.

9. Live execution requires my explicit --live flag and
   matching approved pre-flight version and settings.
   The data-access boundary must also be verified before
   using real evaluation data.

10. Dataset and split hashes will be stored in
    config/manifest.json. Reference labels will not
    be included.

11. Run outputs and evaluation results will stay under
    ~/INFO7375/data/final-project/, outside the repository.
    Reference labels will remain separately in my notes folder.

12. PLAN.md section 6 governs fresh-clone execution.
    Synthetic fixtures and replay will be used, and
    DATA-BOUNDARY.md will be updated accordingly.

13. The five deliberate failure cases are defined in
    evaluation/SELECTION-RULE.md section 5.

14. I will reuse the JS4 NetworkGuard pattern without
    copying the entire JS4 run.py. Its provenance
    will be documented.

15. Real model responses may be committed for replay
    only after screening for personal information and
    evaluation data leakage. They will be identified
    as actual model responses with their date.

### Implementation and testing

I will commit all milestone-1 tests before implementing
the policy, state, retrieval, independent checker,
replay model and loop. The first milestone will use
only synthetic fixtures and offline replay.

The existing 19 gate tests must remain unchanged.
Real runs will accept only receipts with decision_source
"human". Test receipts cannot authorize real-run actions.
A new test will verify that a "test" receipt is rejected
in a real run.

## 9. Test-planning clarifications (December 17, 2026)

1. P3 will count the model's original ambiguous
   classifications. Referrals caused by failed checks
   will be reported separately.

2. If the model response is still invalid after one retry,
   the pre-gate classification will be ambiguous, with
   the reason invalid_model_response, and it will enter
   the review queue.

3. Candidates will be ranked by exact normalized-name
   match first, then total filing count in descending
   order, then employer name alphabetically. Only the
   first 10 will be retained.

4. Occupational relevance is assessed by the model.
   I will test the occupation mismatch using a replay
   fixture and document the independent checker's
   limitation in the Gap Account.

5. Automated gate tests will use test receipts only.
   Human receipt acceptance will be demonstrated
   through my real-clock review.

6. The independent checker will verify that cited filings
   belong to retrieved candidate entities and are not
   attributed to multiple employers. It cannot always
   establish the correct legal entity independently.
   I will document this limitation in the Gap Account.

7. If a no-match classification is based on truncated
   candidate evidence, the independent check will fail,
   the result will become ambiguous and it will enter
   the review queue. A test will verify this behavior.

## 10. Scoring rules (December 17, 2026)

These rules will be frozen before the held-out run.

1. P1 (correct): I will count a classification as correct
   when the pre-gate result matches my reference label,
   including ambiguous matching ambiguous.

2. P2 (incorrect match): I will count a match under P2
   when a cited filing belongs to a different legal entity
   from my labelled legal_entity. Case and punctuation
   differences will be ignored.

   If my legal_entity is "none found", a match will count
   under P2. If it is "Unresolved", I will report it as
   a match on an ambiguous label, not as P2.

3. Occupation error: I will report this separately when
   the pre-gate result is match, the cited entity matches
   my labelled legal_entity, and my label is no match.
   This is an indicator of occupation mismatch, not
   independent proof of its cause.

4. P3 (ambiguity): I will count only the model's original
   ambiguous answers. Failed checks and invalid-response
   referrals will be reported separately.

5. Label files: I will keep separate dev and held-out
   label files without changing the original frozen labels.
   Dev scoring will only read dev labels. The scorer
   will use company, posting_title, label and legal_entity.

6. Full comparison: I will report a 3x3 table comparing
   pre-gate classifications with my reference labels,
   including the total number of employers evaluated.
   This makes all classification disagreements visible.

## 11. Scoring clarifications (December 17, 2026)

1. I will identify the entity of each cited filing using
   its EMPLOYER_NAME from the dataset.

2. If any cited filing belongs to a different legal entity,
   I will count it under P2 once per employer.

3. For P1, a match is correct only when my reference label
   is match and all cited filings belong to my labelled
   legal_entity. For no match and ambiguous, the
   classifications must agree with my reference label.

4. If legal_entity is Unresolved but the label is not
   ambiguous, the scorer will refuse it as a data error.

5. The scorer will refuse a label file unless its
   company and posting_title pairs exactly match the
   inputs in the run.
