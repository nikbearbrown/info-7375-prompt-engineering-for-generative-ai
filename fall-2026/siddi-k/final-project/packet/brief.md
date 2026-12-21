# brief

*Index page compiled by Claude on 2026-12-20 from the records it links. Every judgment it points to is Siddi's and is
quoted or linked, not restated. Each local link names the text its target must contain; `python -m js5 links` opens
every target and checks.*

**The need, in Siddi's words** ([DECISIONS.md D1](../DECISIONS.md "expects: which system to build, and why")):
"For my final project, I want to build upon the job-search agent I developed throughout JS1–JS5. ... I became more
interested in how an agent makes decisions, handles uncertainty, and earns human trust."

The system watches three public job boards for a fictional job-seeker, Jordan Lee
([persona](../data/persona_resume.json "expects: Jordan Lee")), and puts a short list in front of one person, Siddi, who
approves, refuses, defers, escalates or revokes it with a signature from Siddi's own key. It never applies, emails,
messages or logs in.

**Who owns it.** Siddi, for the final project ([DECISIONS.md D25](../DECISIONS.md "expects: ## D25 · 2026-12-20, 08:10 ET"), §2, pasted, verbatim):

> I remain the owner and final decision-maker for this system. I am responsible for defining Jordan's requirements, reviewing proposals, approving or refusing releases and deciding which risks are acceptable. I retain exclusive control of my private signing key.

The approval is a signature only Siddi can make ([D4](../DECISIONS.md "expects: ### D4 · Approval check")). JS5's
wording stays as it was in [REGISTER.md §2](../inherited/REGISTER.md "expects: ## 2. Owners").

**Who is affected.** Siddi ([DECISIONS.md D25](../DECISIONS.md "expects: ## D25 · 2026-12-20, 08:10 ET"), §4, verbatim):

> Jordan remains a fictional persona. The system uses public job postings and synthetic evaluation data. I acknowledge that public postings may contain information about recruiters or other individuals, and that posting information is sent to Anthropic for evaluation.
>
> I remain responsible for protecting personal information, reviewing incorrect classifications and providing a way to report and correct inaccurate results.

JS5's wording: [REGISTER.md §4](../inherited/REGISTER.md "expects: ## 4. People"); the data sent to Anthropic:
[REGISTER.md §1, correction 1](../inherited/REGISTER.md "expects: I will include Anthropic as an external data recipient").

**How someone affected can contest a result.** Siddi ([DECISIONS.md D29](../DECISIONS.md "expects: ## D29 · 2026-12-20, 19:34 ET"), verbatim):

> Anyone affected by an inaccurate result can report it directly to me using the posting ID and supporting evidence. I'll review the original evidence, investigate the discrepancy, and correct the result through a fresh supervised evaluation while preserving the original record for accountability.

**What success looks like.** Siddi, D7: "This time, I want to measure how well the agent identifies suitable
opportunities and how often it incorrectly rejects them"
([D7](../DECISIONS.md "expects: how often it incorrectly rejects them")). What was measured, and what the sample can
and cannot show: [evidence.md](evidence.md "expects: # evidence") and [eval/README.md](../eval/README.md "expects: Evaluation sets").

**What it is not for.** Siddi ([DECISIONS.md D25](../DECISIONS.md "expects: ## D25 · 2026-12-20, 08:10 ET"), §3, verbatim):

> I confirm the original restrictions from JS5. The agent must never submit applications, contact recruiters, access unauthorized websites or personal credentials, modify historical evidence, expand its own permissions or bypass my approval.
>
> It must also never reuse an approval for a different proposal or release a posting whose current content cannot be verified against what I approved.

Also D5 ([D5](../DECISIONS.md "expects: ### D5 · Permissions")) and JS5's
[REGISTER.md §3](../inherited/REGISTER.md "expects: ## 3. Never").

**What would make it inappropriate.** Siddi, 2026-12-20 07:23 ET ([DECISIONS.md D24](../DECISIONS.md "expects: ## D24 · 2026-12-20, 07:23 ET"), item 1, pasted, verbatim):

> I would consider this system inappropriate if it started submitting applications, contacting recruiters, accessing private information or making final career decisions without my approval.
> I also wouldn't use it to determine someone's employability, visa eligibility or qualifications. My evaluation showed that suitable opportunities can be overlooked and irrelevant postings can pass both judges. I would only use it as a supervised job-search assistant.

**When a posting is deferred.** Siddi's final deferral policy ([DECISIONS.md D25](../DECISIONS.md "expects: ## D25 · 2026-12-20, 08:10 ET"), §5, verbatim):

> I want a posting deferred whenever its liveness is unknown, the two judges disagree or the available evidence is insufficient.
>
> A deferred posting should be reconsidered during a fresh run when meaningful new evidence becomes available. I want to see the original reason for deferral, what changed and the updated verdicts before making a decision.
>
> A new timestamp alone doesn't qualify as new evidence. Missing historical information should be identified as unavailable. Postings deferred solely because the review budget was exhausted can return during the next run.
>
> If uncertainty remains, the posting stays deferred. If it is confirmed gone, it is refused. If it becomes eligible for the shortlist, it requires fresh approval.

Siddi clarified four points of it in D26 ([DECISIONS.md D26](../DECISIONS.md "expects: ## D26 · 2026-12-20, 08:52 ET")): a missing title or location is deferred, not refused; unknown
liveness with both judges rejecting is refused; work-authorization or legal wording is escalated; missing history
reads "not recorded". How the gate applies each:
[gates.md](gates.md "expects: Deferral in the code, against Siddi's D25 §5 and D26").

Next: [data-boundary.md](data-boundary.md "expects: # data-boundary").
