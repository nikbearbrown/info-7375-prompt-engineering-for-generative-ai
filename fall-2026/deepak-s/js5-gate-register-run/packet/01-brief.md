# 01 Brief

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

**What the agent is for.** It watches five real public job boards, plus one deliberately nonexistent board (stripe-js2-nonexistent) kept as a known failure, for a fictional persona, Riley Okafor, an entry-to-mid ML or AI engineer in Boston, New York, Seattle or US-remote. It filters the postings, and puts a short shortlist in front of me. **Every action stays mine:** the agent never applies, emails, messages or logs in.

**What JS5 adds.**
- A gate in front of the shortlist: a yes is bound to the exact proposal, its scope and an expiry. See [APPROVAL.md](../APPROVAL.md) "what a yes means".
- A register of data, owners, never-rules, people and deferral: [REGISTER.md](../REGISTER.md) "AI-use register for the job-search agent".
- One supervised run (day 3, run 20261213T205808Z), a controlled failure triggered on purpose, a claim-to-evidence graph, and this packet.

**Where it came from.**
- JS1 built the contract and the watch.
- JS2 built the loop and the permission policy: [JS2 GATE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#5-permission-policy) "Method: GET only.".
- JS3 built the filter: [JS3 FILTER.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/25da6f53e6295ffaf540582528ce0749dd5f94f6/fall2026/deepak-kumaran-ts/js3-filter-tool-score/FILTER.md) "what reaches me, and why (v1)".
- JS4 built the plan, evidence and memory: [JS4 PLAN.md](../PLAN.md) "the search run, planned before it runs".
- JS5 starts from JS4 commit 0791f57. Its code was imported byte-identical: [import record](../evidence/import/js4_import_0c.txt) "files compared: 201; differing: 0".

**Whose search this is (added after the review, finding F12).**
- The agent is configured for the fictional persona Riley Okafor: the role words, the markets and the résumé in examples/persona_resume.json.
- Where APPROVAL.md and REGISTER.md say "my markets" or "my eligibility", they mean these persona settings, which I chose for this project. They are not facts about me.
- For Riley, an authorization question sent to career services could not get an answer. The ESCALATE rule is designed for a real user, who would take the question there themselves.
- No run in this project used my own role words or locations. So the results say nothing direct about how the agent would do on my own search.

**The question this packet answers.** Would I rely on this agent for my own search tomorrow? My answer is narrow: [the transfer reflection](10-transfer-reflection.md) "Use it only as a liveness-checked first pass".
