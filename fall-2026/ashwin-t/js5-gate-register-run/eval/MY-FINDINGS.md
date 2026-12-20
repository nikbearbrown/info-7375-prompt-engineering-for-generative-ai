# What I found when I tried to fool my agent

My own words, typed in chat on 2026-12-13 shortly before 14:24 ET (the time of the commit that added this text) and pasted verbatim by Claude Code, after reading
`eval/RESULT.md` (agent 11/14 skipped; disagreements P1, P2, E6). The facts I was answering are in `RESULT.md`.

* P1: The conflicting location fields exposed a filtering weakness. I would require manual review when location fields disagree.
* P2: Explicit sponsorship restrictions should result in a skip rather than just a warning. Unknown sponsorship should remain separate.
* E6: Rejecting every Engineer II title is too restrictive because experience requirements vary between companies.

The 78.6% skip rate exceeded my minimum expectation of 50%, but the incorrect decisions matter more than the percentage. I would document these gaps and leave the current implementation unchanged to preserve the original evaluation results.
