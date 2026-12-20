# 7. Evidence

> Part of the JS5 packet (Chapter 15). **A link is a claim**: every link below has the words it says the target contains, and `python -m js5.packet links` opens each target and checks them. Links to JS1–JS4 are pinned to each assignment's final commit.

Every number in the final report traces to a record. The graph is generated and checked by code: **30 of 30 claims are supported**, and `python -m js5.packet graph` regenerates it.

**The graph caught stale claims.** After FILTER v1.4, the eval report was regenerated, and 3 claims written about the earlier report stopped matching it (36 → 39 not proposed; 3 → 2 fakes getting through). The earlier reports were restored from git as `evals/should-skip-report-v2.json` and `-v13.json`. Those claims now point at them, and the new numbers have claims of their own.

- [the claim-to-evidence graph](graph.md) says: "## Orphan claims removed"
- [the claims and their records](claims.json) says: "The SEEDED dead-item release was refused"
- [JS4 evidence matrix](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/3a9fbd7/fall-2026/rayudu-h/js4-plan-evidence-memory/EVIDENCE.md) says: "**The most useful result.**"
- [the should-skip report](../evals/should-skip-report.json) says: "eval_skip_rate"
