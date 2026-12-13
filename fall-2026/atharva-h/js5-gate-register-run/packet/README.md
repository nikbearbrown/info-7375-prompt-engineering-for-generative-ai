# The packet: ten documents (Chapter 15)

**What it is:** the JS1–JS5 work, pulled into the ten documents of the supervised capstone. Each document is short, and it points to the work that already does the job instead of copying it.

**Every link is a claim.** After a link comes "— says:" and a quotation of what the target says. A line holds at most one quoted link. `python3 check_packet.py` (in the JS5 folder) opens every target, confirms it exists, and confirms the quoted text is in it. It ignores Markdown emphasis and line breaks when it compares.
- **Its limit:** it confirms the quoted words are in the target. It doesn't judge whether those words support the sentence around the link; that reading was Claude's, and it's open to Atharva's review.
- **First run (2026-12-10):** it caught one wrong quote. `evidence.md` quoted `eval.md` as saying "Frozen by", but `eval.md` says "frozen by Atharva Hambir". Claude fixed the quote. Now 79 links, 64 with a checked quote, 0 failing.

| # | Document | What it answers | Status |
|---|---|---|---|
| 1 | [brief.md](brief.md) | What the agent is for, and for whom | assembled |
| 2 | [data-boundary.md](data-boundary.md) | What data comes in, what is kept, and what never enters | assembled |
| 3 | [action-surface-map.md](action-surface-map.md) | What the agent can do, and what only a person does | assembled |
| 4 | [plan.md](plan.md) | How a run goes, step by step, and when it stops | assembled |
| 5 | [gates.md](gates.md) | Every place a person or a check must agree before the next step | assembled |
| 6 | [premortem.md](premortem.md) | The failures predicted before they were tested, and what happened | assembled |
| 7 | [evidence.md](evidence.md) | The records behind every claim | assembled |
| 8 | [artifact.md](artifact.md) | What the agent produced | assembled |
| 9 | [audit-note.md](audit-note.md) | The reviewer's findings, judged; the Gap Account | **Atharva's, written 2026-12-13** |
| 10 | [transfer-reflection.md](transfer-reflection.md) | The decision, and what transfers | **Atharva's, written 2026-12-13 (decision: narrow)** |

**Who assembled what:** Claude assembled documents 1–8 from the existing work on 2026-12-10. Every judgment they report is quoted from, or linked to, the document where Atharva made it.
