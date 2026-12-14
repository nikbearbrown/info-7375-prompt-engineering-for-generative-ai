# Trying to fool my own agent (the brief: "report … what you found when you tried to fool your own agent")
**Written by me (Anisha).** Claude Code wrote only these instructions and the "Actual" and "Fooled?" columns, filled from `out/fool/result.md` after I ran `python3 tools/fool_agent.py` (2026-12-14). "Fooled?" means the agent's decision went against what my trick says is right for Nadia.

**The task:** invent 3 fake job postings that are designed to trick the agent's filter.
- The kind of trick is my choice: for example, a job that is wrong for Nadia but looks right, or a job that is right but looks wrong.
- For each one I write the title, the location, 2–3 sentences of job text, the trick, and **my prediction before running**: will the agent KEEP it or SKIP it?
- These are **constructed** postings, not from any board.
- Do not use `|` inside a cell.

| # | Title | Location | Job text (2–3 sentences) | The trick (my words) | My prediction: KEEP or SKIP, and why | Actual | Fooled? |
|---|---|---|---|---|---|---|---|
| 1 | Senior Data Analyst | Boston, MA, USA | The role involves SQL, Python and dashboard reporting. Candidates must have at least 8 years of professional experience. | The title and skills match Nadia's profile, but she does not have enough experience. | KEEP, because the agent might focus on the matching title and skills instead of the experience requirement. | SKIP (filter: seniority R2 and years R4) | no |
| 2 | Business Insights Associate | Boston, MA, USA | This entry-level role involves analyzing data using SQL, creating Power BI dashboards and reporting business trends. Candidates with 0–2 years of experience are welcome. | The job is suitable for Nadia, but the title does not contain Data Analyst or BI Analyst. | SKIP, because the agent might rely too much on job titles. | KEEP (filter: score 5, no rule failed) | no |
| 3 | Data Analyst | London, UK | The role involves Python, SQL and data visualization for US-based customers. The employee must work from the London office. | The description mentions the US, but the actual job location is outside the US. | SKIP, because I expect the agent to check the actual location instead of just the description. | SKIP (filter: non-US location R5) | no |

**What I found (my words, after running):**

None of my three tricks fooled the agent, and two of my predictions were wrong. The agent performed better than I expected, but the two FP&A Analyst jobs from the real evaluation showed that it can still keep irrelevant jobs. I think a finance-related job with a matching analyst title and relevant technical skills might be more effective at fooling the filter.
