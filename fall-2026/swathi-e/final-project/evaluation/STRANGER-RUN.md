# Stranger Run

**Author:** Swathi Baba Eswarappa
**Dates:** December 17–18, 2026
**Participant:** Sachin Baraddi Dae

Repository version of my private stranger-run notes. All results, receipt
details and commit references are unchanged. The private WhatsApp exchanges and
Sachin's written feedback are summarized here (sections 5 and 11), not quoted in
full.

## 1. Environment

- Device: Participant's own MacBook Air
- Operating system: macOS
- Python version: 3.14.6
- Git version: 2.54.0
- AI assistance: None reported by the participant.
- Observation method: The participant ran the project on his own
  Mac and shared his observations and Terminal output through
  WhatsApp.
- All observation times are in EST unless otherwise specified.
- README version used: commit e1f54967.

## 2. Section 3: Fresh clone

Sachin successfully cloned the repository and navigated to the
final-project directory.

- Result: Passed
- Errors reported: None
- Assistance required: None
- Confusion reported: None

## 3. Section 4: Automated tests

Sachin ran the automated tests using the README instructions.

- Tests executed: 204
- Tests passed: 204
- Execution time: 0.494 seconds
- Final output: OK

The argument-rejection messages displayed during the tests were
expected test behavior. The test suite completed successfully.

In his final feedback, Sachin noted that these messages could
initially make a new user think that something went wrong.

## 4. Section 5: Synthetic replay demonstration

At 10:58 PM on December 17, Sachin asked for the Section 5
instructions. He subsequently completed the synthetic
demonstration successfully.

He confirmed that he did not use AI assistance during the run.

The results were:

| Measure | Result |
|---|---|
| Run ID | DEMO-1 |
| Execution mode | Replay |
| Stop reason | all_processed |
| Inputs processed | 12 |
| Referrals | 8 |
| Blocked inputs | 002 and 003 |
| Conflicting case number | SYN-NSG-0001 |
| Conflicting input IDs | 002 and 003 |

The output matched the expected synthetic demonstration results.

Sachin also confirmed that the following run directories were
created:

- evidence
- logs
- receipts
- review
- state

The demonstration used synthetic data and FIXTURE responses,
not real DOL data or live model calls.

## 5. Section 6: Human gate

### December 17, 2026

At 11:25 PM, Sachin successfully opened proposal DEMO-1-002
using the review CLI.

The proposal displayed:

- Employer: Northstar Analytics Inc.
- Posting title: Data Analyst
- Proposed classification: ambiguous
- Independent validation: FAILED
- Error code: SEEDED_UNEXPECTED_ENTITY
- Incorrect cited case: SYN-NSG-0001
- Full SHA-256 proposal fingerprint

After reaching the decision prompt, Sachin asked me (by WhatsApp)
to tell him which decision to make.

At 11:27 PM, I replied that he should read the evidence shown in
the Terminal and the decision instructions in Section 6 of the
README, choose whichever decision he thought was appropriate and
write his own reason, without trying to give the answer he thought
I expected.

He then asked whether he could finish the next day, and whether he
was supposed to run every proposal.

I redirected him to the README without choosing a decision
for him or providing a reason on his behalf.

The participant successfully reached the human gate but requested
clarification about the decision and the number of proposals that
needed to be reviewed.

The review was paused overnight at the participant's request.

### December 18, 2026

Sachin resumed the review and selected REFUSE for proposal
DEMO-1-002.

His recorded reason was:

"REFUSE – The cited evidence does not match the proposed legal employer. The case SYN-NSG-0001 belongs to NORTHSTAR ANALYTICS GROUP LLC, while the proposal identifies NORTHSTAR ANALYTICS INC. Independent validation failed, so the employer match is not supported by the evidence."

He entered the full proposal fingerprint successfully.

The decision was recorded at 12:12:51 PM EST.

| Receipt field | Recorded value |
|---|---|
| Run ID | DEMO-1 |
| Proposal ID | DEMO-1-002 |
| Decision | REFUSE |
| Decision source | human |
| Approver role | owner |
| Previous status | pending |
| Resulting status | refused |
| Timestamp (UTC) | 2026-12-18T17:12:51.271641+00:00 |
| Receipt ID | bf815d5f29ba4628a8c6736be5192e41 |
| Proposal fingerprint | d1d50d72757b76c05b8231d94255901f4a9861029054fcaf7442289d9fc01768 |
| Receipt integrity SHA-256 | 46bc35a8ad59cf54c8c644ff2208890e533d53c9ddd7b4079799ff962c40d1e1 |

The owner role applies to Sachin's local synthetic demonstration,
not my original real-data evaluation runs.

Sachin listed the receipts directory and displayed the saved
JSON receipt.

Receipt filename:

bf815d5f29ba4628a8c6736be5192e41.json

Receipt file size: 780 bytes.

I reviewed the reported receipt contents and confirmed that the
decision, proposal ID, fingerprint and timestamp matched his
earlier Terminal output.

The receipt contains an integrity hash, but I did not independently
recalculate it.

Section 6 was completed successfully.

## 6. Observations related to predictions

### P6: Fresh-clone reproducibility

The participant successfully cloned the project, passed all
204 automated tests, reproduced the expected synthetic
demonstration results and completed the human-review decision.

The project ran successfully without a reported technical failure
or rerun. However, the participant requested clarification during
the demonstration and human-review process.

The technical reproducibility prediction was met, with the
clarification requests documented separately.

### P8: Human-gate clarification

The participant asked which decision to select and whether every
proposal needed to be reviewed.

His final feedback also identified uncertainty about the Reason
field and the purpose of entering the full fingerprint.

These observations support my original P8 prediction.

## 7. Participant permission

Sachin Baraddi Dae confirmed on December 17, 2026, that he is
comfortable with his name being included in my final project
write-up as the stranger-run participant.

## 8. Evidence retained

- WhatsApp messages and screenshots.
- Participant's reported environment and Section 3 observations.
- Terminal output showing 204 tests passed.
- Complete synthetic demonstration output.
- Run-directory listing.
- Human-review proposal output.
- Participant's clarification requests and my response.
- Terminal output showing the recorded REFUSE decision.
- Saved receipt directory listing and JSON contents.
- Participant's final feedback.

The original WhatsApp conversations and screenshots will remain
private unless appropriate permission is obtained for sharing them.

## 9. Remaining tasks

- Update EVIDENCE.md with the completed stranger-run results.
- Add the stranger-run observations to my FRICTIONAL notes.
- Include the reproducibility findings in the independent audit review.

## 10. Current status

Sections 3, 4 and 5 completed successfully on December 17, 2026.

Section 6 started on December 17 and was completed on
December 18, 2026.

The participant successfully completed the fresh clone,
automated tests, synthetic replay and human-gate review.

The stranger run is complete.

## 11. Participant feedback — December 18, 2026

Summary of Sachin's written answers after completing the stranger run.

### 1. Were there any instructions in the README that you found confusing or difficult to follow?

Most instructions were straightforward: the Git commands in Section 3 were easy
to follow and running the tests in Section 4 was simple. The error messages
shown during the tests could initially make someone think something went wrong;
he suggested saying clearly that these errors are expected.

### 2. What was unclear when you reached the human-review decision?

The review itself was understandable, because the system clearly showed that the
cited filing belonged to a different legal employer. He was not sure what kind
of explanation to give in the Reason field and suggested a short example of a
good reason. The fingerprint confirmation step was unusual at first; a brief
explanation of why the full fingerprint must be copied and entered would make
it clearer.

### 3. What would you suggest I improve to make the project easier for someone running it for the first time?

Add a few expected-output examples throughout the README, especially for the
test results and the human-review process; include a sample reason for REFUSE
or DEFER; explain what happens after the fingerprint is confirmed; and tell
users not to put quotation marks around their reason, because his reason was
saved with quotation marks.

Overall, he found the project well organized: he cloned the repository, ran all
204 tests successfully, executed the demo and completed the human-review
decision. He felt a few additional explanations and examples would make the
experience smoother for first-time users, and closed with positive remarks on
the project.

## 12. What I changed after the run

Sachin used the README version committed in e1f54967. After reviewing
his feedback, I approved six documentation improvements:

1. Made the note about expected error messages during automated
   tests more visible. README e1f54967 already contained this note,
   in the paragraph after the test command, but Sachin missed it.
   The note now appears above the command and is highlighted.
2. Clarified that reviewing only one proposal is enough for the
   demonstration.
3. Explained what APPROVE, REFUSE and DEFER mean.
4. Added example reasons for REFUSE and DEFER and instructed users
   not to put quotation marks around their reasons.
5. Explained why users must enter the full proposal fingerprint
   to confirm a decision.
6. Explained what happens after confirmation, including where the
   receipt is saved and how the proposal status changes.

Claude Code made these documentation changes, which I reviewed
and approved in commit 0447435a on December 18, 2026.

Claude Code also verified the updated instructions locally using
a new temporary demo directory. All 204 tests passed, the
synthetic replay produced the expected results, and the review
CLI displayed the proposal successfully. No human decision or
receipt was created during this verification.

No implementation code, tests, fixtures or original evaluation
results were changed.

These improvements were made after the stranger run. Therefore,
Sachin's results apply to README version e1f54967, not the
updated version. The revised README has been verified locally,
but it has not been tested independently by another participant.
