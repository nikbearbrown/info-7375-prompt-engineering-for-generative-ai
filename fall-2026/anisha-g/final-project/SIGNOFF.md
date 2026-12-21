# Sign-off and driver's seat
*Written and reviewed by Anisha
## Sign-off

### Checked:

- The held-out evaluation results, including agreement, skip rates and keep precision.
- The refusal of the original four-job shortlist because three postings were on the must-skip list.
- The narrowed approval of the Stripe Data Analyst Intern position.
- Interactive confirmation of the displayed proposal using its fingerprint.
- Detection of the incorrect claim in the constructed failure.
- Removal of the closed posting and correction of the report.
- Refusal of the revoked approval even when the recovered fingerprint matched.
- Successful fresh approval after another direct liveness check.
- The independent review findings and the remaining limitations.
- Reproducibility of four README offline commands from a clean GitHub clone at approximately 07:03 IST.

### How:

On December 21, 2026, at approximately 06:26 IST, I checked the held-out evaluation by comparing the agent's decisions against my 12 frozen labels.

The agent agreed with 10 of the 12 labels. Both the agent and I marked 11 postings as must-skip, but the agent's only keep was a posting I had marked as must-skip.

I checked that the held-out keep precision was 0% and that the combined development and held-out keep precision was 25%. This showed me that agreement and skip rates alone were not sufficient measures of recommendation quality.

At 06:26:48 IST, I checked the gate's refusal of the original four-job shortlist. The gate identified three postings on my must-skip list. I accepted the refusal rather than attempting to override it.

I narrowed my approval to the Stripe Data Analyst Intern position, and the gate returned APPROVE at 06:27:34 IST.

After Claude Code implemented the priority fixes, I personally ran the four approval, failure and recovery commands in Terminal.

I reviewed the displayed proposal and entered APPROVE 669ce43c.

The initial approval returned APPROVE at 06:43:08 IST. The constructed failure produced one contradiction, and the gate refused the changed shortlist. My approval was revoked at 06:43:17 IST.

After recovery, the checker returned one supported claim, zero contradictions and zero unsupported claims.

Although the recovered fingerprint matched the original fingerprint, the gate refused the revoked approval at 06:43:59 IST.

I then reviewed the proposal again, confirmed its fingerprint and provided fresh approval. The gate returned APPROVE at 06:44:47 IST.

I compared these observed results with the expected recovery behavior before accepting the outcome.

At approximately 07:03 IST, I cloned the project from GitHub into a new directory under /tmp and ran four offline commands from the README. I did not modify the cloned project during this verification.

This checked reproducibility for those four offline commands, not the entire live workflow.

### Not checked:

- An independent stranger run was not performed because no stranger was available. I personally ran four offline README commands from a clean GitHub clone at approximately 07:03 IST, but the complete live workflow was not re-run from that clone.
- Every possible job posting, filtering error or failure scenario.
- Strong authentication of the person providing approval.
- Complete enforcement of all file-write permissions and privacy restrictions.
- Reliable detection of every work authorization requirement.
- Whether the actual production report writer catches the same failure demonstrated by the constructed report.
- Every technical claim made by the independent reviewer.
- Complete deletion of information from Git history, backups or external copies.

### Not claiming:

I am not claiming that the agent is fully autonomous, production-ready or completely secure.

I am not claiming that the evaluation proves reliable overall accuracy. The held-out sample contained only 12 postings, and the agent's only held-out keep was marked as must-skip.

I am not claiming that all ten audit findings were resolved. The two priority findings concerning approval confirmation and approval revocation were addressed in the demonstrated recovery sequence. Other limitations remain.

I am not claiming that I personally wrote all the code, tests or documentation without AI assistance.

I am not claiming that an independent stranger reproduced the project or that the entire live workflow was verified from a clean clone.

I am also not claiming that a successful controlled recovery guarantees that every future failure will be detected.

### Signed or withheld:

SIGNED — LIMITED NARROW APPROVAL

I approve the agent only for collecting, filtering and organizing public job postings from the five approved job boards.

I withhold approval for autonomous job applications, recruiter communication, private account access, work authorization decisions and independent approval of recommendations.

The agent must remain under human supervision, and uncertain or unsupported decisions must remain pending.

Name: Anisha Gaikar
Date: December 21, 2026
Final decision: NARROW

## The driver's seat: what Claude did, what I did, and why that part stays mine

### What Claude did

Claude Code assisted with implementing the agent, adapting the previous JS5 work, creating tests, preparing evaluation files, generating reports, identifying technical weaknesses and implementing the priority fixes.

Claude Code performed the live job collection from the five approved public job boards and generated the associated collection evidence.

Claude Code created the held-out selection script that selected postings for evaluation. The selection script was separate from my responsibility for assigning the evaluation labels.

Claude Code conducted the independent review run and recorded the review prompt and findings.

Claude Code prepared factual project documentation, organized the technical evidence, and assisted with writing the README and SOURCES documentation.

Claude Code also created the regression tests, ran technical checks, implemented the interactive approval and revocation fixes, and recorded changes in Git.

I reviewed and accepted the content that represented my decisions.

### What I did

I wrote and finalized the 12 held-out evaluation labels xbefore the agent's decisions were revealed. I assigned 11 must-skip labels and one keep label based on the fictional persona's requirements.

I prepared the project brief, premortem and failure cases . I took responsibility for reviewing the predictions, defining the intended scope and deciding the safety boundaries.

I checked the held-out evaluation results at approximately 06:26 IST and examined why the agent's recommendation quality was weaker than its agreement rate suggested.

I checked the original four-job refusal at 06:26:48 IST. I accepted the gate's refusal and narrowed my approval to the Stripe Data Analyst Intern position.

I reviewed the independent audit findings, recorded my judgment of all ten findings and chose to prioritize the two issues affecting human approval and failure recovery.

I requested a test-first approach for the priority fixes rather than accepting changes without evidence.

I personally ran the four final approval and recovery commands in Terminal. I reviewed the displayed proposal, entered the fingerprint confirmation and examined the gate decisions.

I accepted the recovery only after observing that the revoked approval was refused and that a fresh approval was required.

I personally performed the clean-clone verification at approximately 07:03 IST by cloning the project into /tmp and running four offline README commands. I made no changes during that verification.

I chose NARROW as my final decision based on the demonstrated results and unresolved limitations.

### Why that part stays mine

Claude can implement rules, generate tests and identify technical problems, but it cannot decide which risks I am willing to accept or take responsibility for my decisions.

Writing the evaluation labels, defining the failure predictions and setting the project boundaries require judgment. AI can assist with drafting, but I must understand and accept the decisions before using them.

My responsibility is to understand the evidence, question the results, decide whether the agent's behavior is acceptable and stop the workflow when the evidence is insufficient.

The original four-job proposal was refused because three postings violated the existing must-skip rule. My approval did not give the agent permission to ignore that rule.

The recovered proposal was refused because the original approval had been revoked. Even though the fingerprint matched and the approval had not expired, it was no longer valid.

Allowing the revoked approval to be reused would bypass the requirement for fresh human review after a failure. That is why I had to review the recovered proposal and provide fresh approval.

I must also distinguish between what I personally observed and what an AI tool reported.

The most important lesson from this project is that human oversight requires active judgment, not automatic agreement with an agent. I remain responsible for defining the boundaries, reviewing the evidence and deciding whether the agent should continue.

My signature applies only to the limited NARROW scope described above. It does not certify that every technical or safety limitation has been resolved.