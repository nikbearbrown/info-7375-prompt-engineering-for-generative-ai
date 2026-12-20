# 01 · Brief

**What the agent does.** Once per run it fetches four public job boards, compares them with its versioned memory, scores every posting with a rule-based filter (no LLM), and proposes at most 10 postings for a fictional job-seeker, Mira, a Master's student on an F-1 visa who needs sponsorship. A person approves or refuses the proposal. The agent never applies.

**For whom.** Mira is fictional; the person accountable is me.

Links (each one is a claim; `python -m agent.linkcheck` opens the target and confirms the quoted text is there):
- [Mira, the persona](../persona/resume.json) — "FICTIONAL PERSONA"
- [Mira's work authorisation](../persona/resume.json) — "needs_sponsorship": true
- [The four boards](../config/workers.json) — "palantir"
- [What JS3 built: the filter](../JS3-README.md) — "A versioned filter, audited by hand"
- [What JS4 built: plan, evidence, memory](../PLAN.md) — "One search run compares the saved memory with today's job boards"
- [What JS5 adds: the gate](../APPROVAL.md) — "Approving it means one thing only"
