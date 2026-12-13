# 1. Brief

**The agent:** a supervised job-search agent for **Riley Navarro**, a fictional entry-level data analyst who needs H-1B sponsorship. It collects public postings from 14 job boards, filters them, and proposes a shortlist. A person approves or refuses each item before anything enters Riley's tracker.

**What it is for, in one line:** to turn public postings into a short, evidenced list that Atharva decides on, without the agent ever acting on Riley's behalf.

**Where each part comes from:**
- **The persona and the rule (JS1):**
  - [JS1 CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md) — says: "needs H-1B sponsorship"
  - [JS1 CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md) — says: "Applying to jobs, emailing or messaging anyone, or logging in anywhere."
  - [the persona](../../js1-contract-and-watch/persona/resume.json) — says: "_fictional"
- **The loop over three board systems (JS2):** [JS2 GATE.md](../../js2-loop-tools-diff/GATE.md) — says: "Real boards the loop watches"
- **The filter and score (JS3):** [JS3 FILTER.md](../../js3-filter-tool-score/FILTER.md) — says: "Version 1.2, 2026-11-25"
- **The plan, evidence, and memory (JS4):** [JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) — says: "Stop conditions and refusal paths"
- **The approval gate and register (JS5):**
  - [APPROVAL.md](../APPROVAL.md) — says: "What approval means: an approved posting goes into a local tracker for Riley to read in full."
  - [REGISTER.md](../REGISTER.md) — says: "the AI-use register for the JS5 job-search agent"

**The question JS5 has to answer:** would Atharva rely on this agent for a real search tomorrow? That decision is in [transfer-reflection.md](transfer-reflection.md).
