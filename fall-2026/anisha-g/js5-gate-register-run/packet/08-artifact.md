# 08 · Artifact: what the agent produced, and what I approved
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

- **The agent's proposal (3 postings), refused by my gate:** [out/dec13/proposal.json](../out/dec13/proposal.json), which says: "FP&A Analyst, Cloud Finance".
- **The shortlist I approved (1 posting), valid 24 hours from 2026-12-14 03:11 IST:** [out/dec13/proposal_narrowed.json](../out/dec13/proposal_narrowed.json), which says: "Data Analyst, Intern".
- **The final report:** [out/report/report.md](../out/report/report.md), which says: "Every shortlisted job was live as of" (a dated claim, since review finding #4 was fixed).
- **Nothing was sent anywhere.** The agent has no code that sends anything. Every request goes through [js4/policy.py](../js4/policy.py), which says: "only GET (read-only) is allowed". No application, email or message was made in any run. My rule is in [REGISTER.md §3](../REGISTER.md), which says: "send emails or messages".
