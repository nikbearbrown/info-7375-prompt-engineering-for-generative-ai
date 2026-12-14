> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# 01 Brief

**Need.** "Tell me, every day, which **new** postings on this board are worth my time, and why." This comes from [JS1 action-surface choice](../../js1-contract-and-watch/ACTION-SURFACE.md#my-choice-the-least-autonomy-that-suffices). JS5 adds an accountable step: a shortlist is a proposal, and it becomes a file only after my exact typed yes ([APPROVAL.md, Purpose](../APPROVAL.md#purpose)).

**Owner.** Tushar Patel decides the boards, persona, output scope and when the agent may run, and is the only person who can approve the write ([REGISTER.md, Owners](../REGISTER.md#owners-and-pause-rules)).

**Persona.** Cole Palmer is fictional. Cole needs sponsorship and has 0 years of experience in the US ([JS3 FILTER.md](../../js3-filter-tool-score/FILTER.md#who-the-filter-is-for)). No real person's job search is being decided.

**Affected people.** The employers whose public postings are read, me as approver, and a later reviewer. See [REGISTER.md, People](../REGISTER.md#people-consent-and-corrections).

**Success condition (observable).** One file, `out/approved/shortlist-<proposal>-r<rev>.json`, is created once. Its bytes match the reviewed fingerprint. Every posting passed the checks in [APPROVAL.md §2](../APPROVAL.md#2-when-the-agent-can-proceed), and each posting that is silent about sponsorship carries the manual-verification label. **Unacceptable:** any write without a recorded yes, any unsafe allow, or any "current" or "live today" wording.

**Non-purpose.** The agent does not apply, email, message, log in, scrape beyond three boards, store another person's data, or publish ([REGISTER.md, Never](../REGISTER.md#what-the-agent-may-never-do)).

**Decision scope.** It is one local write for one proposal revision. It expires 30 minutes after the yes and is not reusable ([APPROVAL.md §1](../APPROVAL.md#1-what-my-approval-covers)).

**What would make it inappropriate.** Treating a dated December 4 listing as proof that a job is open today. Treating sponsorship silence as availability. Using the agent for a real person without their consent.

**Status (2026-12-09).** Live approval not completed; the gate did not accept APPROVE with a mismatched value (`f724adeb…`, the Stripe source-file hash), recorded LATER. No second attempt. No file has been written ([07 Evidence](07-evidence.md)).
