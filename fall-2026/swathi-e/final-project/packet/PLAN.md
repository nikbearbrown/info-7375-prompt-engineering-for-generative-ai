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
