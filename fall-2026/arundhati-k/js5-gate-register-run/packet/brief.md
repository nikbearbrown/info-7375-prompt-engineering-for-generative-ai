# brief — what this agent is for, and what it may not do

> Packet document 1/10. Index and summary drafted by Claude 2026-12-11; every rule it summarises is linked to the file
> where I wrote it. Links carry the phrase they rely on; `python3 -m jsagent5.check_links` opens each target and checks it.

**Purpose.** A job-search agent for a fictional persona (Rohan Desai, new-grad backend/full-stack) that reads public job
boards and proposes a short list. A person (me) decides; the agent never applies, emails, messages or logs in.

- The original contract (JS1): [CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md "Refusals and boundaries")
- The persona is fictional: [persona](../persona/rohan-desai.resume.example.json "Rohan")
- What "approved" means here: [APPROVAL.md](../APPROVAL.md "I may open these postings myself and decide")
- Boards: Stripe and Figma (Greenhouse), Notion (Ashby), GET only: [collect.py](../jsagent4/collect.py "ALLOWED_HOSTS")

**Bounded use I am deciding on:** using the shortlist for my own search tomorrow — see [transfer-reflection](transfer-reflection.md "Decision").
