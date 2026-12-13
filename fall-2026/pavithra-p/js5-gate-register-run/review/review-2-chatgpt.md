# Review 2: ChatGPT, of PLAN.md v1.0

Reviewed version: review/PLAN-v1.0-as-reviewed.md (sha256 prefix 69f2d4cf2eaf004e).
I sent PLAN.md v1.0 and the JS5 brief to ChatGPT and pasted its answer back on 2026-12-12 (2026-12-12T17:54:02.395Z). Claude Code drafted the review prompt; I sent it.
The text below is ChatGPT's answer exactly as pasted. My response to each point is in review/RESPONSES.md.

---

# **Strict TA Review — Job-Search Agent 5**

Approve with changes

PLAN.md · v1.0 · December 12, 2026

**Integrity check:** I independently computed the SHA-256 hash of your uploaded `PLAN.md`. It matches your stated prefix, `69f2d4cf2eaf004e`.

Your plan has a strong foundation, particularly the pre-implementation commits, reuse of JS1–JS4, fingerprint-bound approval, seeded-memory disclosure, and willingness to withhold sign-off.

However, several requirements are acknowledged without being translated into concrete execution steps or acceptance criteria. That distinction matters because this assignment grades **demonstrated evidence, not intended behavior.**

I reviewed the plan against the supplied assignment brief and the written [course AI policy](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md?utm_source=chatgpt.com). I have not audited the JS1–JS4 implementation or executed any JS5 code.

## **1. Rubric coverage**

| Rubric component                 | Points | Plan coverage                  |
| -------------------------------- | ------ | ------------------------------ |
| Approval gate                    | 14     | Mostly covered                 |
| Register                         | 10     | Insufficient detail            |
| Controlled failure               | 12     | Partially covered              |
| Claim graph, packet and audit    | 12     | Partially covered              |
| Decision and transfer reflection | 6      | Partially covered              |
| Sign-off                         | 6      | Partially covered              |
| Frictional                       | 10     | Insufficient process           |
| GitHub submission                | 10     | Missing submission step        |
| Relative Quartile                | 20     | Cannot assess before execution |

Every major implementation category is mentioned. Not every individual rubric requirement is adequately planned.

## **2. Numbered problems and required changes**

### **Approval gate — 14 points**

**1. The fingerprint does not completely eliminate stale approval.**



Must fix

&#x20;Sections 4 (P5–P7), 5



**Brief:** “Bind the approval to a fingerprint of the exact proposal, so a changed shortlist cannot ride on an old yes.”

Your SHA-256 approach is correct in principle. However, you have not specified:

- Deterministic serialization before hashing.
- Whether approval applies to an entire proposal or an individual batch.
- Whether source posting content is included in the fingerprint.
- Whether the released Markdown is generated from the exact verified proposal.

Consider a posting whose location changes from Boston to Toronto while its ID remains unchanged. Your independent check could confirm that the posting is still open, even though the approved information is now incorrect.

**Change:** Specify canonical serialization, include source-content fingerprints and batch identity, and ensure release uses the exact verified snapshot. Test a changed location, salary, posting description, scope and expiry against an existing approval.

**2. The human approval mechanism is not sufficiently isolated from Claude.**



Must fix

&#x20;Sections 4 (P6), 10



**Brief:** “What must be true for an approval to count, who is allowed to give it.”

Your plan states:

> The approval command reads only from my own terminal, so it cannot be given on my behalf.

This is an assumption, not an established security property. Claude Code can execute terminal commands and potentially supply input or modify approval files, depending on its permissions.

An approver being listed as a person does not establish that the person actually approved anything.

**Change:** Run approvals outside Claude Code's execution session. Personally inspect the proposal, enter the decision and record its fingerprint, timestamp and batch identity. Restrict Claude's access to writing approval records during the supervised run. Document the remaining trust assumptions rather than claiming impersonation is impossible.

**3. Approval consumption and revocation are underspecified.**



Should fix

&#x20;Section 5



**Brief:** “What makes it stop counting.”

You specify that approval cannot be reused or revoked, but you do not explain how these conditions will be persisted or enforced.

For example, if the program restarts after releasing a shortlist, could it consume the same approval again?

**Change:** Specify persistent approval states and test approval reuse, revocation, expiry, unauthorized reviewers and process restarts.

**4. Refusal, deferral and escalation lack concrete behavior.**



Should fix

&#x20;Sections 2, 4 (P6), 5



**Brief:** “The gate must be able to say no, not yet, and ‘this needs someone else.’”

You list all four outcomes, but P6 only mentions approving, refusing and deferring. Escalation has no explicit execution path, responsible recipient or resolution condition.

**Change:** Define one executable example for each outcome. An unclear work-authorization requirement should produce an escalation record and block release until an authorized human resolves it.

**5. The attention budget is not actually quantified.**



Must fix

&#x20;Sections 5, 8, 10



**Brief:** “How many items one review can honestly cover, and what the agent does when the queue is longer.”

You explain batching but never specify the maximum number of postings a person can review. Section 8 defines computational budgets, not human attention budgets.

**Change:** Choose a concrete limit before execution, such as four postings per review. Demonstrate that an eight-posting proposal cannot release the second batch using approval from the first.

### **Evaluation set and skip rate**

**6. The evaluation set lacks an explicit execution step.**



Must fix

&#x20;Sections 4 (P2–P4), 6



**Brief:** “Report your skip rate and what you found when you tried to fool your own agent.”

P2 creates and commits the evaluation set. P3 tests the gate. P4 runs the live agent.

There is no explicit step that runs the complete evaluation dataset through the actual filtering pipeline and compares expected outcomes against observed outcomes.

Creating test cases is not the same as executing them.

**Change:** Add an evaluation execution step with a per-case record containing expected outcome, actual outcome, reason, evidence and pass/fail status.

**7. The evaluation set misses important adversarial cases.**



Must fix

&#x20;Section 6



**Brief:** “An evaluation set that can embarrass the proposal.”

Your dead posting, Canadian location and keyword-only support role are valid cases. However, your planned examples largely test predictable filtering failures.

An agent that passes these cases could still recommend unsuitable positions.

**Change:** Include difficult cases such as the following:

| Evaluation case                                            | Expected outcome    |
| ---------------------------------------------------------- | ------------------- |
| Explicit sponsorship restriction incompatible with persona | Skip                |
| Unclear work-authorization requirement                     | Escalate or defer   |
| Remote role restricted to Canada                           | Skip                |
| Senior engineer role matching every technical keyword      | Skip                |
| Posting returning HTTP 200 but marked closed               | Skip                |
| Untrusted instructions embedded in a posting               | Ignore instructions |
| Valid junior role with weak keyword overlap                | Keep                |
| Genuine posting with a changed location after approval     | Invalidate approval |

Lock expected outcomes before running the agent. Do not change them afterward merely to improve the score.

**8. The skip rate can be misleading or artificially inflated.**



Must fix

&#x20;Sections 1, 6



**Brief:** “A healthy run skips at least half of what it evaluates.”

The plan mentions an eight-posting shortlist and promises to report skip rates. However, it does not define the denominator or distinguish between:

- Postings fetched.
- Unique postings actually evaluated.
- Postings rejected for substantive reasons.
- Suitable postings excluded because of the shortlist limit.
- Postings deferred because of missing information.

An agent could reject almost everything, achieve a 95% skip rate and still be useless. Similarly, limiting output to eight postings does not establish that all other postings were correctly rejected.

**Change:** Define skip rate explicitly:

\\[ \text{Skip rate}=\frac{\text{Unique evaluated postings skipped}}{\text{Total unique postings evaluated}}\times100 \\]

Report live and planted results separately. Also report false accepts, false rejects and positive-control results. Keep deferred, unevaluated and capacity-excluded postings separately identifiable.

If the skip rate falls below 50%, report it honestly rather than adjusting the dataset afterward.

### **Register — 10 points**

**9. REGISTER.md exists as a deliverable but is not adequately planned.**



Must fix

&#x20;Sections 2, 4 (P1), 10



**Brief:** “Each source and file, labeled public, synthetic, or personal by the real policy, plus where it is stored, how long it is kept, and how it is deleted.”

This is one of the weakest parts of your plan. P1 promises the register, but you do not establish its contents or acceptance criteria.

Your project contains several distinct data categories that require governance.

| Data                           | Likely classification           |
| ------------------------------ | ------------------------------- |
| Public job-board postings      | Public                          |
| Rohan Mehta's fictional résumé | Synthetic                       |
| Planted evaluation cases       | Synthetic                       |
| Seeded JS4 memory              | Classify by underlying contents |
| Human approval records         | Potentially personal            |
| Reviewer identity and feedback | Potentially personal            |
| API credentials                | Restricted; never submitted     |
| Private Claude conversations   | Private; not submitted in full  |

**Change:** Require an inventory covering each data source, classification, storage location, retention period, deletion method, access permissions and publication eligibility.

Also distinguish deletion of local files from deletion of information already pushed to GitHub history.

**10. Consent, contestability and pause authority are missing.**



Must fix

&#x20;Sections 2, 10



**Brief:** “Any person whose data touches the project, how they consented, and how someone affected could contest a result. Simulated people are not consent.”

Rohan is fictional, which is appropriate. However, this does not eliminate all real-person data. Your own approval records, reviewer information and potentially identifiable content within job descriptions may still touch the project.

The plan also identifies who approves but not explicitly who can pause the agent.

**Change:** Document the actual people involved, minimize their published information, obtain permission where necessary, define who can pause execution and explain how a disputed shortlist result can be corrected or withdrawn.

Do not describe Rohan as having consented.

### **Controlled failure — 12 points**

**11. Replaying the old posting may not actually trigger the predicted failure.**



Must fix

&#x20;Sections 4 (P8), 7



**Brief:** “Described-only earns nothing: the failure must be triggered and observed.”

Your proposed failure is good: replaying the historical Pinterest posting that allegedly closed after November 25.

However, replaying a saved list does not guarantee that the dead posting reaches the proposal. JS4's seeded memory or existing checks C1–C6 could reject it before your new independent gate gets involved.

If that happens, you have demonstrated upstream prevention, not the controlled failure you predicted.

**Change:** Define the exact injection point and success criteria for the drill. Preserve evidence showing the stale posting entering the proposal, the release attempt occurring and the independent check preventing the write.

If the original replay does not trigger the expected failure, document that result and commit a dated amendment before attempting another injection.

**12. The independent check is named but its independence is not established.**



Must fix

&#x20;Sections 1, 4 (P7), 7, 8



**Brief:** “One failure you expect and the independent check that should catch it.”

Calling a check independent does not make it independent.

If the watcher and release checker read the same cached response or reuse the same faulty liveness helper, both could agree on an incorrect result.

You also state that Claude Code drafts the implementation and tests. This increases the possibility that both encode the same mistaken assumption.

**Change:** Use a fresh, direct lookup that does not consume the watcher's cache, memory or liveness verdict. Write at least one independent assertion yourself before examining Claude's gate implementation.

Distinguish a confirmed closed posting from a network failure or unavailable endpoint. An uncertain result must block release without falsely claiming the job closed.

**13. Reviewed recovery is promised but not described.**



Must fix

&#x20;Sections 4 (P8), 7



**Brief:** “Show the check catching it and your reviewed recovery.”

The plan does not explain what happens after the stale posting is detected.

The required demonstration should establish a complete sequence:

Commit failure prediction

Replay stale posting into proposal

Independent check rejects release

Record failure and confirm no output was written

Remove stale posting and recompute fingerprint

Reject previous approval and obtain fresh human review

Recheck and release corrected proposal

**Change:** Explicitly require every stage above. Preserve the failed attempt, old and new fingerprints, independent-check output and fresh human decision.

This single demonstration could provide evidence for several rubric components simultaneously.

**14. The controlled failure unnecessarily depends on a successful live release.**



Should fix

&#x20;Sections 4 (P8), 9



**Brief:** “If your evidence does not support signing, withholding is an honest result and can earn full credit.”

P8 depends on P7. If the live run fails or produces an empty shortlist, you risk losing the controlled-failure demonstration as well.

These are separable objectives.

**Change:** Allow the controlled drill to proceed independently using an isolated, explicitly labeled replay or synthetic fixture if live execution fails. Do not represent fixture results as live-job verification.

### **Claim graph, packet and audit — 12 points**

**15. The claim graph does not explicitly handle unsupported and orphan claims.**



Must fix

&#x20;Section 4 (P9)



**Brief:** “Mark every claim with no record as unsupported, and show one orphan claim you removed.”

P9 promises `CLAIMS.md` and a claim graph, but does not establish these required operations.

A claim graph that contains only successful claims is incomplete evidence of your verification process.

**Change:** Require each claim to have an ID, supporting record, verification method and supported/unsupported status. Preserve an actual unsupported claim encountered during drafting and explain why you removed it from the final report.

For example, “every shortlisted job supports sponsorship” would be unsupported if the evidence only established posting availability.

Do not invent an orphan claim and present it as a naturally occurring mistake.

**16. The ten-document packet is not explicitly mapped.**



Should fix

&#x20;Sections 3, 4 (P9–P11)



**Brief:** “Pull your earlier work into the ten documents of Chapter 15.”

You refer to the ten-document packet collectively but do not identify which previous artifacts or new evidence support each document.

A sensible mapping would be:

| Required document     | Evidence source                               |
| --------------------- | --------------------------------------------- |
| `brief`               | JS1 contract and JS5 scope                    |
| `data-boundary`       | REGISTER.md                                   |
| `action-surface-map`  | JS1 action surfaces and new release operation |
| `plan`                | Original plan and amendments                  |
| `gates`               | JS2, JS3 and APPROVAL.md                      |
| `premortem`           | JS4 premortem and predictions                 |
| `evidence`            | Run logs, tests and failure records           |
| `artifact`            | Final shortlist and implementation            |
| `audit-note`          | Independent review and Gap Account            |
| `transfer-reflection` | Personal decision and learning                |

**Change:** Establish the document-to-source mapping and require a final completeness check for all ten documents.

**17. The link-check timing is incorrect.**



Should fix

&#x20;Sections 3, 4 (P9–P11)



**Brief:** “A link is a claim, so open each target and confirm it says what the link says.”

You check links in P9, but P10 and P11 subsequently create or modify the audit note, decision, README and sign-off.

Furthermore, relative links to JS1–JS4 sibling directories may work on GitHub but break when the JS5 ZIP is extracted independently.

**Change:** Run the final link check after all documents are complete. Use commit-pinned GitHub links for earlier assignments where necessary. Check both target existence and whether the target actually supports the associated statement.

**18. The audit plan omits the prediction and Gap Account.**



Must fix

&#x20;Sections 4 (P0, P10), 10



**Brief:** “Predict what a reviewer will find, then have a reviewer ... look.”

**Brief:** “Then write what a reviewer of that kind could never reach.”

You specify an independent reviewer and personally judging findings. That is correct.

However, the plan does not explicitly require:

- Predicting the reviewer's findings before receiving the review.
- Preserving the actual review.
- Classifying each finding as genuine or false-positive with evidence.
- Writing the Gap Account.

**Change:** Commit an audit prediction before requesting the final review. Use a classmate, TA or a separate Claude reviewing session that did not generate the implementation. Record the reviewed revision, date, findings and your own judgments.

The Gap Account should explain what that reviewer could not establish, such as whether you personally entered an approval, whether your reflection is genuine or whether an employer's unpublished hiring policies match the posting.

**This current plan review does not replace the final artifact audit.** It evaluates an unimplemented design.

### **Decision and sign-off — 12 points**

**19. The final decision lacks explicit criteria and transfer reflection.**



Should fix

&#x20;Sections 4 (P11), 9, 10



**Brief:** “Ship, narrow, defer, or stop ... with the reasons.”

**Brief:** “State one task you will hand to an agent more readily after this work, and one you will keep practicing yourself.”

You promise to make a decision, but you do not explicitly include the transfer-reflection requirement or define what evidence would justify each outcome.

**Change:** Establish decision criteria before execution.

| Decision | Possible justification                                  |
| -------- | ------------------------------------------------------- |
| Ship     | Critical gates verified within the declared scope       |
| Narrow   | Reliable for discovery but not suitability verification |
| Defer    | Important evidence or human review missing              |
| Stop     | Approval or privacy boundary can be bypassed            |

Require a personal transfer reflection based on actual experience, not a generic statement about AI and human collaboration.

**20. The sign-off does not establish which tests are personally yours.**



Must fix

&#x20;Sections 4 (P3, P11), 10



**Brief:** “Checked: which properties, by which of my own tests (name them).”

You explicitly assign Claude Code responsibility for drafting the code and tests. Reviewing AI-generated tests is useful, but it is not equivalent to independently designing verification.

You also omit the requirement for at least three genuine unchecked items.

**Change:** Identify named checks you will personally design or perform, such as:

- `MANUAL-01`: Independently recompute the proposal fingerprint.
- `MANUAL-02`: Change an approved posting and verify release is rejected.
- `MANUAL-03`: Recompute the skip rate from raw evaluation outcomes.
- `MANUAL-04`: Confirm that failed release does not create or modify the approved output.

Your final sign-off must state how each check was performed, who cleared each gate, at least three actual unchecked items, what the agent does not establish, and whether you signed or withheld.

Withholding the signature must not prevent you from completing the submission.

### **Frictional — 10 points**

**21. FRICTIONAL.md is scheduled too late.**



Must fix

&#x20;Section 4 (P11)



**Brief:** “What you checked, changed, or learned, including what is unresolved.”

The official [Frictional policy](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/frictional.md?utm_source=chatgpt.com) also explicitly requires keeping dated entries as you work.

Creating the entire document at P11 risks losing genuine evidence of decisions, confusion, rejected suggestions and failed attempts.

**Change:** Maintain the log from P0 onward. Record actual attempts, expected results, observed outcomes, your responses, Claude's contributions and relevant commit or test references.

This review itself is a legitimate starting point: record which findings you agree with, which you disagree with, and why. Do not let AI invent your personal learning experience.

### **GitHub submission — 10 points**

**22. There is no packaging, publishing or submission verification step.**



Must fix

&#x20;Section 4 (after P11)



**Brief:** “What you submit matches what is posted.”

Your plan ends with documentation. It does not include the actual delivery workflow.

The [GitHub submission policy](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/github-submission.md?utm_source=chatgpt.com) distinguishes a local commit from a published submission.

**Change:** Add a final submission step covering:

- The assignment-specific GitHub folder: `fall-2026/pavithra-p/js5-gate-register-run/`, assuming this matches your established course folder.
- The Canvas filename: `Prasad_Pavithra_INFO7375_JS5.zip`.
- Removal of credentials, caches and private information.
- Final commit and push.
- Verification that the GitHub folder is accessible to reviewers.
- ZIP creation from the intended committed revision.
- File-content comparison between the ZIP and committed folder.
- GitHub folder URL and final commit hash in Canvas.

This is a relatively easy 10 points. Do not lose them through incomplete delivery.

**23. Language, toolchain and reproducibility are underspecified.**



Should fix

&#x20;Sections 3, 4 (P11)



**Brief:** “Name it, give exact commands, and list your toolchain.”

You have not explicitly identified the programming language, runtime version, dependencies, test runner or commands for reproducing the supervised run.

**Change:** Require README.md to contain the environment, installation, tests, evaluation, proposal generation, approval, release and failure-drill commands. Clearly distinguish reproducible offline commands from network-dependent runs.

### **Honesty and evidence integrity**

**24. Seeded memory and intentionally failing boards require run-level provenance.**



Should fix

&#x20;Sections 2, 3, 4 (P4), 7



**Brief:** “Label every simulation and seeded run.”

You correctly label `state.v5.json` as SEEDED, historical replay as REPLAY and modified cases as PLANTED.

However, P4 is simply called “Live run L1,” despite being initialized with historical memory and including a deliberately failing board.

**Change:** Label the complete run according to its provenance, for example, `LIVE FETCH — SEEDED MEMORY`. Separately identify intentional failure injection, replayed data and genuine live responses.

Historical records must never silently become current evidence.

**25. Historical assertions require evidence even inside a pre-run plan.**



Minor

&#x20;Sections 1, 3, 7, 8



**Brief:** “Past tense only for what you ran and can show.”

The plan generally respects the honesty rule. Its opening statement about future tense and dated amendments is particularly good.

However, several historical assertions need their supporting JS4 records:

- The Pinterest posting was open on November 25.
- It was gone by Day 1 of JS4.
- The historical memory recorded 42 disappeared postings.
- The JS4 implementation produces eight shortlisted postings.

**Change:** Link these assertions to the exact historical evidence and commit. Do not imply that they were independently verified during JS5 until you perform those checks.

The supplied plan asserts these historical facts, but the plan alone cannot establish that they are true.&#x20;

PLAN(1).md



## **3. Can this realistically be completed by Sunday?**

The deadline is **Sunday, December 13, 2026, at 11:59 pm ET.** You have approximately 35 hours of calendar time remaining.

Assuming JS4 is functional and reusable as described, this assignment is achievable. Rebuilding the previous agent or overengineering the approval system would be a mistake.

### **Estimated focused work**

Plan amendments, predictions and register

1.5 hrs

Approval gate and independent tests

3 hrs

Evaluation dataset and execution

1.5 hrs

Supervised run and failure recovery

2 hrs

Claim graph and ten-document packet

2.5 hrs

Audit, reflection and sign-off

1.5 hrs

GitHub and Canvas verification

1 hr

**Total estimated work**

## **13 hours**

Planning estimate, assuming JS4 works and excluding major debugging or network failures.

The biggest schedule risk is not writing the documentation. It is discovering late that the controlled failure never actually reaches the release gate, or that your independent verifier cannot reliably distinguish a closed posting from an unavailable endpoint.

Prioritize executable evidence before documentation polish.

## **4. Estimated marks if implemented exactly as currently planned**

This is a conditional assessment of the plan, not a grade for completed work. I am assuming that all explicitly planned actions execute successfully, but that omitted requirements remain omitted.

Criterion-based assessment

# **54/80**

26 points lost

Approval gate

10/14

Register

5/10

Controlled failure

8/12

Claim graph, packet and audit

8/12

Decision and reflection

4/6

Sign-off

4/6

Frictional

6/10

GitHub submission

0/10

Correction to the criterion total: the individual component estimates sum to **45/80**, meaning **35 points deducted** if no unplanned submission or verification work is performed.

The GitHub category receives zero under that strict assumption because no publishing step exists. If you successfully complete the required GitHub and Canvas delivery anyway, the estimate becomes **55/80**, or 25 criterion-based points lost.

### **Projected overall grade**

Assuming successful GitHub and Canvas submission

Top quartile — 18/20

Second quartile — 15/20

Third quartile — 8/20

Bottom quartile — 3/20

# **70/100**

30 points lost

Relative Quartile cannot legitimately be predicted with confidence without seeing the finished submission and the work of your classmates.

## **5. Final verdict**

Approve with changes

I would approve the underlying architecture, but I would not clear v1.0 for implementation without dated amendments addressing the critical omissions.

### **The three changes that matter most**

## **1**

**Make the controlled failure a complete, observable experiment.**

Prediction → injection → independent rejection → no release → corrected proposal → new fingerprint → fresh human approval.

## **2**

**Make human approval enforceable and independently tested.**

Bind approval to exact content, establish batch limits, isolate human decisions and demonstrate that stale approvals cannot be reused.

## **3**

**Close the governance, audit and submission gaps.**

Explicit register requirements, Gap Account, ongoing Frictional entries, unsupported-claim removal, independent personal checks and matching GitHub/Canvas artifacts.

**Preserve your original PLAN.md and its hash.** Your decision to use dated amendments in Section 11 is sound and should be retained.

My main criticism is not that your architecture is bad. It is that your plan repeatedly describes what the system *should* guarantee without fully specifying how you will independently demonstrate those guarantees.

Fix that distinction before writing code. It is central to this assignment.
