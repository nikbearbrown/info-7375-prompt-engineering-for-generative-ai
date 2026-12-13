# 10 Transfer reflection

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). The decision, its reasons and both transfer sentences are my words, typed in AskUserQuestion answers on 2026-12-13. The evidence summary is by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

## The evidence I decided from

- **Shortlist size.** Day 3 kept 3 of 1247 postings: [filter output](../evidence/phase3/filter_v1_20261213T205808Z.txt) "keep 3".
- **Miss rate.** JS3's reject audit put filter v1's miss rate among rejects at 14.7% to 49.4%: [JS3 AUDIT.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/25da6f53e6295ffaf540582528ce0749dd5f94f6/fall2026/deepak-kumaran-ts/js3-filter-tool-score/AUDIT.md) "14.7% to 49.4%".
- **Evaluation set.** 7 of 10 were skipped, but the set was built so that they would be. The keyword-only item fooled the filter: [errata](../APPROVAL.md#errata-added-after-the-review) "On its content, the agent was fooled".
- **Controlled failure.** It was caught, but the closure was SEEDED: [Caught by](../CONTROLLED_FAILURE.md#caught-by) "exit 8, verdict REFUSE, approved 0".
- **Limits.**
  - Ashby liveness is only a check that the posting is still listed.
  - The approver is a name, not authentication.
  - Every run used the fictional persona's settings: [whose search](01-brief.md) "No run in this project used my own role words or locations".

## Decision: narrow

"Narrow. Use it only as a liveness-checked first pass for ML/AI roles across the five boards, alongside my own independent search. I will not rely on it as a complete search because the 14.7%–49.4% miss rate among rejected postings is too high. Every shortlisted posting must pass my own review, including relevance, location, eligibility, and verification of the live posting." (my words; typed in Other. Its first sentence follows the wording of the "Narrow" option drafted by Claude Code.)

Claude Code note (added after TA review 1): "liveness-checked" holds per posting only for Greenhouse and Lever. For the two Ashby boards, the check is whether the posting is still in a freshly fetched list (APPROVAL.md, Errata F8).

## Reasons

"I chose to narrow because the 14.7%–49.4% miss rate among rejected postings means the three retained postings cannot be treated as a reliable or complete shortlist. The controlled failure showed that the system could detect a seeded closure, but it did not prove overall filtering accuracy or protection against real-world failures. Since every run used a fictional persona's settings rather than my actual role preferences and locations, the results are not yet validated for my job search. I will use it only as a first-pass aid alongside independent searching and manually review every shortlisted posting." (my words)

## One task I will hand to an agent more readily

"I would delegate comparing two job-search runs to identify newly added, removed, and changed postings, while keeping final relevance and application decisions under my own review." (my words)

## One task I will keep practicing myself

"I will keep personally evaluating whether each job posting genuinely matches my skills, experience, role preferences, and location requirements before deciding whether it belongs on my shortlist." (my words)
