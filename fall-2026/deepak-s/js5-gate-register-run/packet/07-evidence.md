# 07 Evidence

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

**Every claim in the final report is traced to a record.** [CLAIMS.md](../CLAIMS.md) "the claims in REPORT.md and the records behind them" lists 35 claims, 0 UNSUPPORTED ([check output](../evidence/claims/claims_check_final.txt) "35 supported, 0 UNSUPPORTED"). One orphan claim was removed in its own commit: [CLAIMS.md](../CLAIMS.md#removed-claims-orphans) "Every shortlisted job is live and worth applying to.".

**The evaluation set** is in [the result](../evaluation/day3-real.md) "Skipped 7 of 10 evaluated".
- 7 of 10 real items were skipped.
- The keyword-only item was skipped only because it had closed. Filter v1 still keeps it.
- The 7 of 10 follows from how the set was built: 7 items chosen to be skipped, 3 known keeps. Filter v1 alone rejected 6 of the 7. So the rate shows each check firing on a known case, not discrimination on new postings: [errata](../APPROVAL.md#errata-added-after-the-review) "It does not show how well the agent discriminates on postings it has not seen".
- When I tried to fool my own agent, the SEEDED item was rejected by filter v1 before any gate check: [adversarial result](../evaluation/adversarial-seeded.md) "filter v1 reject: no role word R01-R10 in the title".

**Independence (the JS4 grading point).** In JS4, the location and membership checks re-read the board body that the producer had used. JS4's own rule says that kind of check only catches copying errors ([JS4 EVIDENCE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/0791f57914e046f20ee6c49d6bed3a8507f6f434/fall2026/deepak-kumaran-ts/js4-plan-evidence-memory/EVIDENCE.md) "re-reading the same document only catches"). In JS5, every Greenhouse and Lever gate item gets a new GET to its own endpoint, separate from the board list ([lookups](../proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json) "per-posting endpoint"). Limits:
- Ashby items get only a new fetch of the board list. That checks whether the posting is still listed, which is a weaker check. It is still a new request, but the same kind of document the producer read. Day 3 had no Ashby item, so "every day-3 item" was checked per posting only because of that.
- Of the six boards in scope, one (stripe-js2-nonexistent) never exists, so real coverage is five boards, two of them Ashby.
- All three committed collection runs ended INCOMPLETE (exit 3), each only because of that board, and the approval predicate does not require a complete run before an approval counts: [errata](../APPROVAL.md#errata-added-after-the-review) "the approval predicate does not require a complete run".
