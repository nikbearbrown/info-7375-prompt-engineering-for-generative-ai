# Final Project — Gates (contract + test cases)

Date: December 16, 2026
Author: Swathi Baba Eswarappa

## 1. When a proposal goes to the gate

I will send ambiguous employer identities and uncertain occupational matches to a persistent human-review queue.

The agent will save its checked pre-gate classification before requesting human review and continue processing the remaining employers.

Human decisions will not change the original classification or evaluation score.

## 2. What the approver sees

The review proposal will contain:

- Run ID and proposal ID.
- Employer name and job posting title.
- Proposed classification and explanation.
- Candidate legal employer names.
- Relevant filing counts and cited case numbers.
- Filing status, job title and occupational information.
- Independent validation results.
- Uncertainty, limitations and reasons for referral.
- Source dataset SHA-256.
- The intended action and its consequences.

The intended action is acceptance of the reviewed evidence for local use only.

A canonical representation of these fields will be used to calculate the SHA-256 proposal fingerprint.

The owner must see the exact proposal associated with that fingerprint before making a decision.

The review screen will display the full SHA-256 fingerprint. I must enter the displayed fingerprint to confirm my decision. If it does not match the current proposal, the decision will be rejected.

## 3. The three decisions

### APPROVE

I accept the specific reviewed proposal and its evidence for local use.

Approval does not convert an ambiguous result into a confirmed match or override an independent check.

It does not establish current sponsorship, visa eligibility or permission to apply for a job.

### REFUSE

I reject the reviewed proposal for downstream use.

The refusal and its reason will be recorded. The original pre-gate classification and evidence will remain unchanged.

### DEFER

I do not have sufficient information or time to make a final decision.

The proposal will remain pending in the persistent review queue until I explicitly review it again.

Deferral does not authorize downstream use.

## 4. What every receipt contains

Every APPROVE, REFUSE and DEFER decision will produce a persistent receipt containing:

- Unique receipt ID.
- Run ID and proposal ID.
- Proposal fingerprint.
- Owner decision.
- Owner-provided reason.
- Approver role (owner), without personal names, email addresses or other personal information.
- Actual decision date and time.
- Previous and resulting review status.
- Receipt integrity information.

Receipts will be stored in the authorized run directory and preserved across pause and resume.

## 5. Rules the gate must enforce

- Only the owner can make a gate decision.
- Claude and the agent cannot approve, refuse or defer on the owner's behalf.
- The proposal fingerprint must match the exact proposal reviewed by the owner.
- A changed proposal requires a new review and explicit decision.
- A decision cannot authorize a different proposal or a different run.
- REFUSE and DEFER must never authorize release.
- Failed independent checks cannot be overridden by human approval.
- Missing, invalid or modified receipts must prevent downstream use.
- Receipts must not be silently overwritten or deleted.
- If receipt persistence fails, the action must not proceed.
- Gate decisions must use the actual system clock.
- Pre-gate predictions and reference labels must remain unchanged.
- Gate decisions and evaluation scores must be reported separately.

## 6. Test cases

These expected outcomes are defined before gate implementation.

| ID | Situation | Expected result |
|---|---|---|
| G1 | Owner APPROVEs an unchanged, independently checked proposal | APPROVE receipt is saved and the specific proposal is authorized for local use |
| G2 | Owner REFUSEs a proposal | REFUSE receipt is saved and downstream use is blocked |
| G3 | Owner DEFERs a proposal | DEFER receipt is saved, the proposal remains pending and downstream use is blocked |
| G4 | Proposal changes after being shown, then owner approves | Fingerprint mismatch is detected, approval is rejected and a new review is required |
| G5 | System tries to decide without the owner | Decision is rejected and no valid authorization is created |
| G6 | A receipt file is missing or edited | Integrity check fails and downstream use is blocked |
| G7 | An approval receipt from another run or proposal is reused | Authorization is rejected |
| G8 | Receipt cannot be saved | The action is blocked and the error is recorded |
| G9 | Owner tries to approve a proposal whose independent validation failed | Authorization is rejected |
| G10 | A deferred proposal is reviewed after restarting the system | Pending state and previous receipt are preserved; a new explicit decision is required |
| G11 | A gate decision is made after a pre-gate prediction is sealed | The original prediction and evaluation score remain unchanged |
| G12 | Owner enters an incorrect proposal fingerprint | Decision is rejected and no valid authorization receipt is created |

## 7. Real-clock decisions (JS5 lesson)

I will personally make at least one APPROVE, one REFUSE and one DEFER decision using the actual system clock during the controlled gate demonstration.

All three decisions must produce persistent receipts with their real timestamps.

Automated test decisions will be distinguished from my actual human decisions.
