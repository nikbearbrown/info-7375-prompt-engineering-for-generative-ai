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

**Who owns it.** Siddi: "I am the project owner, and I decide what the agent is allowed to do. I am the only person
authorized to approve a shortlist" ([REGISTER.md §2, JS5](../inherited/REGISTER.md "expects: ## 2. Owners")). For the
final project the approval is a signature only Siddi can make
([D4](../DECISIONS.md "expects: ### D4 · Approval check")).

**Who is affected.** Jordan is fictional; recruiters or hiring managers named in public postings are not contacted, and
anyone included incorrectly can ask Siddi for a correction
([REGISTER.md §4](../inherited/REGISTER.md "expects: ## 4. People")). Posting text and the synthetic persona go to
Anthropic with every Claude judgment
([REGISTER.md §1, correction 1](../inherited/REGISTER.md "expects: I will include Anthropic as an external data recipient")).

**What success looks like.** Siddi, D7: "This time, I want to measure how well the agent identifies suitable
opportunities and how often it incorrectly rejects them"
([D7](../DECISIONS.md "expects: how often it incorrectly rejects them")). What was measured, and what the sample can
and cannot show: [evidence.md](evidence.md "expects: # evidence") and [eval/README.md](../eval/README.md "expects: Evaluation sets").

**What it is not for.** Siddi, D5: "It should never submit applications or contact anyone"
([D5](../DECISIONS.md "expects: ### D5 · Permissions")); and
[REGISTER.md §3](../inherited/REGISTER.md "expects: ## 3. Never").

**What would make it inappropriate.** Siddi, 2026-12-20 07:23 ET ([DECISIONS.md D24](../DECISIONS.md "expects: ## D24 · 2026-12-20, 07:23 ET"), item 1, pasted, verbatim):

> I would consider this system inappropriate if it started submitting applications, contacting recruiters, accessing private information or making final career decisions without my approval.
> I also wouldn't use it to determine someone's employability, visa eligibility or qualifications. My evaluation showed that suitable opportunities can be overlooked and irrelevant postings can pass both judges. I would only use it as a supervised job-search assistant.

*Open for Siddi:* REGISTER.md is JS5's (2026-12-13). Siddi, D24 item 2: "I want to retain the original principles
regarding ownership, prohibited actions, affected people and human accountability. However, the deferral policy
should reflect the new reconsideration mechanism." Siddi asked to see §2–§5 beside the current policies before
recording a final confirmation, so it is not confirmed yet.

Next: [data-boundary.md](data-boundary.md "expects: # data-boundary").
