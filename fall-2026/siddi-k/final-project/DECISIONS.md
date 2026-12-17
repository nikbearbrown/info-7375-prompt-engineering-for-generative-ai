# Siddi's decisions: Final Project

Each decision below is Siddi's, saved word for word with the time it reached
Claude (system clock, US Eastern). Claude adds only the provenance line in
italics under each one.

## D1 · 2026-12-17, 18:27 ET · which system to build, and why

*Provenance: pasted by Siddi at 18:27:32 ET, answering Claude's question "Which
agentic system will you build for the final, and why? If it's different from
your October pitch, what changed?" It arrived as pasted text, not typed. Asked
where it came from, Siddi typed at 18:32:59 ET: "D1 was initally made my chatgpt
for an understanding however I typed it on my own".*

> For my final project, I want to build upon the job-search agent I developed throughout JS1–JS5. My original October pitch, Sponsor Triage, focused on helping F-1 students identify relevant job opportunities based on sponsorship history, posting availability, and OPT timelines.
>
> However, as I progressed through the course, I became more interested in how an agent makes decisions, handles uncertainty, and earns human trust. I also realized that adding more features would have limited value if I couldn't verify the reliability of the decisions the agent was already making.
>
> For the final project, I want to address the limitations I identified in JS5, particularly the inability to reconsider deferred postings, weaknesses in approval verification, and the lack of positive evaluation cases. I also want to strengthen the permission policies and independently verify the agent's decisions through controlled failures.
>
> I chose to continue with this project because I can demonstrate measurable improvement from my previous work, explain the decisions I made throughout its development, and build something relevant to my own job-search experience while maintaining human supervision and privacy.

## D2–D6 · 2026-12-17, 18:32 ET · the contract

*Provenance: pasted by Siddi at 18:32:59 ET, answering Claude's numbered
questions 2–6 (committing, deferred postings, approval check, permissions,
premortem). It arrived as pasted text; whether an assistant helped draft it:
not yet stated. D6 is the premortem. It was written before any final-project
code changed: the only code in this folder is the unchanged JS5 baseline.*

### D2 · Committing

> Yes, you can commit locally at each meaningful step. I want a clear history showing that the contracts and tests came before implementation. Don't push anything without my approval.

### D3 · Deferred postings

> I want deferred postings to be reconsidered in a fresh run when new evidence becomes available. I want to see why they were deferred, what changed, and the updated verdicts and liveness status. If the uncertainty remains, keep them deferred. Any reconsidered posting needs fresh approval.

### D4 · Approval check

> I want to use a digital signature with a passphrase-protected private key that only I control. My approval should be tied to the exact proposal, run ID, decision, and timestamp. Any changes or expiration should invalidate it.

### D5 · Permissions

> I'm comfortable keeping the existing three approved job-board hosts. I want the agent to recheck deferred postings but prevent it from accessing unauthorized websites, personal files, credentials, or modifying historical evidence. It should never submit applications or contact anyone. Any unauthorized action should be blocked and logged.

### D6 · Premortem

> I predict the agent might incorrectly reuse an old approval when a deferred posting becomes live again with changed requirements. I would catch this by independently comparing the current fingerprint, run ID, and evidence against the original approval. I want to deliberately test this scenario and make sure the agent requires fresh approval before release.
