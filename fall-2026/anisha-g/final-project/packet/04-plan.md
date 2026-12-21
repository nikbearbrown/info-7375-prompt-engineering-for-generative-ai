# 04 · Plan
*Written by Anisha.* Steps, what each depends on, the evidence on each edge, and the stop and refusal paths.
I wrote this plan on December 21, 2026, after completing the runs, reviewing the audit findings and verifying the fixes, so it is a retrospective plan rather than one written before execution.


## Steps and dependencies

| Step | Action | Depends on | Expected output |
|---|---|---|---|
| 1 | Define the fictional persona, target roles, location and experience requirements. | Human-defined requirements and data boundaries. | Persona and filtering rules. |
| 2 | Collect job postings from the five approved public job boards using GET requests. | Approved sources and permission policy. | Raw API responses and collection logs. |
| 3 | Parse and normalize the collected postings. | Successful collection and valid API responses. | Structured posting records with IDs, titles, locations and descriptions. |
| 4 | Compare current postings with previous memory. | Valid parsed records and previous memory version. | New, existing, changed and disappeared postings. |
| 5 | Update memory and investigate disappeared postings. | Completed comparison and available status evidence. | Updated memory version and recorded posting statuses. |
| 6 | Filter and organize postings according to the fictional persona's requirements. | Parsed postings and filtering rules. | Candidate shortlist for further review. |
| 7 | Evaluate the filter using development and held-out labels. | Frozen evaluation labels and recorded agent decisions. | Agreement, skip rates, keep precision and classification errors. |
| 8 | Build a proposal containing no more than five postings and perform direct liveness checks. | Candidate records, human review and available posting URLs. | Proposal, fingerprint and timestamped HTTP status records. |
| 9 | Display the exact proposal and request human confirmation. | Complete proposal and fresh liveness evidence. | Human confirmation bound to the displayed fingerprint. |
| 10 | Run the approval gate. | Human confirmation, matching fingerprint, valid approval and liveness evidence. | APPROVE, REFUSE, DEFER or ESCALATE decision with reasons. |
| 11 | Produce an evidence-backed report and check its claims. | Recorded proposal, gate decision and supporting evidence. | Report and claim-check results. |
| 12 | Trigger a controlled failure and investigate the result. | Approved proposal, constructed failure and saved evidence. | Detected contradiction, gate refusal and approval revocation. |
| 13 | Recover by removing the closed posting and correcting the report. | Recorded failure, revoked approval and supporting evidence. | Corrected report and recovery check. |
| 14 | Request fresh human approval after recovery. | Corrected proposal, fresh liveness check and human confirmation. | New approval and gate decision. |
| 15 | Review the evidence and make the final project decision. | Evaluation results, failure evidence, independent audit and known limitations. | Human decision to SHIP, NARROW, DEFER or STOP. |

## Evidence on each edge

| Dependency | Evidence required before continuing |
|---|---|
| Step 1 → Step 2 | Defined persona, approved board list and documented data boundaries. |
| Step 2 → Step 3 | Saved API responses, HTTP status records and collection logs. |
| Step 3 → Step 4 | Valid parsed records, posting IDs and collection summary. |
| Step 4 → Step 5 | Comparison results, previous memory version and evidence of posting status changes. |
| Step 5 → Step 6 | Updated memory and available posting records. |
| Step 6 → Step 7 | Recorded filter decisions and independently prepared evaluation labels. |
| Step 6 → Step 8 | Candidate posting records and documented selection criteria. |
| Step 7 → Step 8 | Evaluation errors and limitations available for human review. |
| Step 8 → Step 9 | Exact proposal, fingerprint and direct liveness checks no older than two hours. |
| Step 9 → Step 10 | Explicit human confirmation of the displayed fingerprint and approval timestamp. |
| Step 10 → Step 11 | Recorded gate decision and reasons. Only approved proposals may be presented as approved. |
| Step 11 → Step 12 | Approved shortlist, report claims and saved supporting evidence. |
| Step 12 → Step 13 | Detected contradiction, gate refusal and approval revocation record. |
| Step 13 → Step 14 | Corrected report, zero contradictions in the tested recovery and removal of the closed posting. |
| Step 14 → Step 15 | Fresh approval record, new live check, gate decision and independent audit findings. |

## Stop paths

- Stop if the agent attempts to access a source outside the five approved public job boards.
- Stop if the requested action involves applying for jobs, contacting recruiters, logging into private accounts or collecting unnecessary personal information.
- Stop if API responses cannot be parsed reliably or required evidence is missing. Do not treat a failed collection as an empty job board.
- Stop if memory records are missing or inconsistent. Investigate before updating memory.
- Stop if a report contains an unsupported or contradicted claim. Investigate and correct the claim before relying on the report.
- Stop the approval process if the human does not provide explicit confirmation of the displayed proposal.
- Stop and leave the posting pending when work authorization or eligibility is uncertain. I will make the decision after reviewing the relevant information.
- Stop after a detected failure, revoke the affected approval and require fresh human approval before accepting the recovered proposal.
- I retain the authority to stop the agent at any time.

## Refusal paths

The gate should return REFUSE when:

- A shortlisted posting is confirmed closed, including an HTTP 404 result.
- The proposal contains a posting on the existing must-skip list.
- The approval fingerprint does not match the current proposal.
- The approval has expired after 24 hours.
- The approval has been revoked following a failure.
- The approval does not meet the required approver checks.
- The human explicitly refuses the displayed proposal.

The gate should return DEFER when:

- A network error prevents a reliable liveness check.
- The available liveness evidence is older than two hours.
- The required evidence is incomplete.
- Additional postings exceed the five-posting review budget and must remain pending.

Uncertain work authorization cases should be escalated for my review and remain pending. The current implementation still contains an escalation destination that does not fully match this written decision.

## Known differences between the plan and implementation

This plan describes the intended supervised workflow. The independent audit identified several differences between the intended workflow and the current implementation.

- The collection loop filters newly discovered postings, while the approval process builds its proposal from all listed postings.
- The must-skip rule only covers previously labelled postings and does not independently identify every unsuitable new posting.
- The controlled failure uses a constructed report rather than testing the actual production report writer.
- Identity verification and permission enforcement remain incomplete.
- Some stop paths and privacy restrictions are written rules rather than fully enforced technical controls.

The December 21 recovery run demonstrated that interactive fingerprint confirmation and approval revocation work in the tested sequence. The gate refused the revoked approval even when the recovered fingerprint matched, and it accepted a fresh approval at 06:44:47 IST.

These results support my decision to NARROW the agent's responsibilities. I will delegate collection, filtering and organization, but retain human control over final decisions and approvals.


---
## Evidence links
*Added by Claude Code (facts only; my words above are unchanged). Each link names a phrase its target must contain; `python3 tools/check_links.py` confirms it.*
- The loop as built, with its exits: [../js4/run.py](../js4/run.py), which says: "no board ok: STOP, memory not written"
- The gate as built: [../js5/gate.py](../js5/gate.py), which says: "decide() returns APPROVE / REFUSE / DEFER / ESCALATE"
- The approval after seeing the proposal: [../js5/approve.py](../js5/approve.py), which says: "first 8 characters of the shown fingerprint"
- What actually ran, step by step: [07-evidence.md](07-evidence.md), which says: "exact commands and observed results"
