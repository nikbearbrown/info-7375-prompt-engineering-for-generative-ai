# 10 · The decision and the transfer reflection

> **Authorship.** The decision and both transfer choices are Smit's (2026-12-04), chosen from options
> Claude offered. The reasons are written up by Claude from the records each one cites.

## The decision: **NARROW**

*Would Smit rely on this agent for his own search tomorrow?* **Only for a narrow job.** He would use
it as a dead-posting and location filter that produces a fingerprinted shortlist, and he reads every
proposed posting himself. He does not trust a "propose" on its own.

**Why not ship:**

- Four of six hand-written postings built to fool the gate got through: every skill stuffed into a
  "nice to have" list, "Software Engineer III", a US location field with London in the text, and
  "must be a U.S. citizen" ([REPORT.md](../REPORT.md) <!-- says: "Four of six" --> ).
- Of the 7 real traps, only the dead and location ones were caught by the rule meant for them.
- The agent's recall was never measured: no one labeled the 462 postings, so missed good jobs are
  invisible ([REPORT.md](../REPORT.md) <!-- says: "recall was never measured" --> ).
- 417 of the 459 refusals were title rejects, so the 99.8% skip rate says more about the boards
  than about the gate (audit finding 11).

**Why not stop:**

- The parts it does well are checked against the source and fail safely. Two postings memory still
  listed were refused as dead by a live 404. Foreign locations were refused. Unclear visa wording now
  escalates instead of guessing.
- The approval gate did its one job when tested: a changed shortlist could not ride on an old yes
  ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md) <!-- says: "fingerprint mismatch" --> ).

**Why not defer:** the narrow use needs no fix first. The weaknesses are in the gate's "propose", and
the narrow use does not rely on it.

## Transfer

**One task Smit will hand to an agent more readily: checking liveness and what is new.** Is a posting
still open, and what changed since last time? Each answer can be checked against the source by a
request the agent did not make up. Across three days the agent found 36, then 28, postings gone, each
with a 404 on the posting and a 200 on its board list in the same run
([JS4 EVIDENCE.md](../../js4-plan-evidence-memory/EVIDENCE.md) <!-- says: "36 of 36 gone postings" --> ).
It also showed where its memory is blind: "new" only means new to this memory
([JS4 MEMORY.md](../../js4-plan-evidence-memory/MEMORY.md) <!-- says: "New is not new" --> ).

**One task Smit will keep practicing himself: reading the posting.** Every layer found something a
rule missed on the page itself: skills only in "e.g." lists
([JS3 SHORTLIST.md](../../js3-filter-tool-score/SHORTLIST.md) <!-- says: "e.g." --> ), "5+ years …
including 3+ years" read as 3 ([JS3 AUDIT.md](../../js3-filter-tool-score/AUDIT.md) <!-- says: "including 3+ years" --> ),
"conference sponsorship" read as visa sponsorship, and in this layer a "III" and a London office
hidden in the text. A person reading the posting catches these; the rules so far have not.
