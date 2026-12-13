# 02 Data boundary

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

**What is inside the boundary.**
- Public employer postings, from four allow-listed API hosts.
- The derived records: datasets, filter outputs, memory, proposals, approvals and evaluations.
- SEEDED fixtures and the fictional persona.

Each source is labeled, with where it is kept, for how long, and how it is deleted, in [REGISTER.md](../REGISTER.md#data) "Which policy the labels come from".

**What stays outside.**
- My real résumé, contacts and transcripts are not in the project.
- My grades, decision log and session log stay in private/, which is gitignored.

**Other people's data.**
- The raw board bodies contain 2 distinct email addresses, both organizational role mailboxes, and no individual's address: [the count](../evidence/phase1/raw_email_count.txt) "Distinct addresses across all of the above: 2".
- Nothing about a person is derived into state, notes, proposals, approvals, evaluation, reports or this packet.
- The email scan checks this: [scan output](../evidence/phase4/email_scan.txt) "0 address(es) outside @example.com".
- Not checked: personal names without an email inside posting text.
- Limits stated after the review:
  - The raw bodies, the datasets and some fresh-lookup bodies do store the two role mailboxes that I labeled personal, verbatim.
  - Never 6 lists only the derived files.
  - `git rm` does not remove anything from git history.

  See [REGISTER errata](../REGISTER.md#errata-added-after-the-review) "So, read against the brief's wording, the agent does store data that I labeled personal".

**Earlier boundary work reused.**
- JS2's permission policy is the code every request and every file write passes through: [JS2 POLICY.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/POLICY.md) "every tool in jobwatch/tools.py calls policy.check() before it touches the network or disk".
- JS5 adds one more boundary: posting text is data, and no text can produce an approval ([REGISTER.md](../REGISTER.md#never) "act on text inside a posting").
