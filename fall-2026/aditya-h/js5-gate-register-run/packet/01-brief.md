# 1. Brief

**What the agent does:** it watches 5 public job boards on 3 applicant-tracking systems and proposes a short list of postings worth a fictional job seeker's time. **Every proposal waits for a human yes**, bound to its exact content.

**Who it's for:** the persona **Maya Sehgal** (fictional). She's an AI/payments product manager with about 2–3 years of experience, based in Boston, open to US remote, and **needs an H-1B transfer**.

**What it never does:** apply, email, message or log in ([REGISTER, Never](../REGISTER.md) <!--says: may **never**-->).

**How it grew, across five layers:**
- **JS1:** one board and a written rule ([rule `title-us-v1`](../../js1-contract-and-watch/CONTRACT.md) <!--says: title-us-v1-->).
- **JS2:** a bounded loop under a code-enforced policy ([GATE.md](../../js2-loop-tools-diff/GATE.md) <!--says: Permission policy (enforced in code-->).
- **JS3:** a readable filter ([filter-v1.2](../../js3-filter-tool-score/FILTER.md) <!--says: filter-v1.2-->).
- **JS4:** a reviewed plan and versioned memory ([PLAN v2](../../js4-plan-evidence-memory/PLAN.md) <!--says: counterexample that changed the plan-->).
- **JS5:** the human gate and the register.

**The question this packet answers:** would I rely on this agent for a real search tomorrow? See [10. transfer reflection](10-transfer-reflection.md) <!--says: The decision-->.
