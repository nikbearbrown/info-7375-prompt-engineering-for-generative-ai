# 01 · Brief

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

**What the agent is.** A job-search agent for **Jack Spencer, a fictional persona** (a data engineer who needs visa sponsorship). It watches three public job boards, filters what it collects, checks every claim it makes about a posting against something other than its own reading, and ends with a **proposal**: a shortlist that a person must approve before anyone acts on it. It never applies, emails or logs in.

**Who it is for, and who decides.** The persona is fictional. The person accountable for acting on a shortlist is me: only I can approve one ([APPROVAL.md, section 2](../APPROVAL.md) <!-- says: "Only **Akshit Verma** can approve" -->).

**How it got here, one assignment at a time:**
- **JS1:** a contract written before code: what the agent reads, returns and refuses ([CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md) <!-- says: "## Refuses" -->).
- **JS2:** a bounded loop with a permission policy enforced in code ([GATE.md](../../js2-loop-tools-diff/GATE.md) <!-- says: "## 6. Permission policy (enforced in code, not in a prompt)" -->).
- **JS3:** a readable filter, an audit of what it rejected, and a tool server ([FILTER.md](../../js3-filter-tool-score/FILTER.md) <!-- says: "## 1. The filter rules" -->).
- **JS4:** a reviewed plan, an evidence matrix, and versioned memory ([PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "## 9. The counterexample from review that changed the plan" -->).
- **JS5 (this):** the approval gate, the register, and one supervised run ([README.md](../README.md) <!-- says: "Job-Search Agent 5" -->).
