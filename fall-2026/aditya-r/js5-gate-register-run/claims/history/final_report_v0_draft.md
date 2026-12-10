# Final report: DRAFT v0 (Claude Code, 2026-12-10, before the claim-to-evidence graph was built)

> This is the draft as first written, frozen in a commit so that the graph can audit it. Do not edit it.
> The graph ([`../CLAIMS.md`](../CLAIMS.md)) checks each sentence. The final report in the README is v1.

1. Three public boards were observed on 2026-12-06 (Databricks, Figma, Notion), holding 1,154 postings. The frozen JS3 filter v1.1 kept 13 and could not read 1.
2. The gate's screen evaluated those 14 plus the 5 JS3-shortlisted postings that were no longer on their boards: 19 in all. It skipped 15 (78.9 %), deferred 2 to a person and included 2.
3. On the frozen 19-item evaluation set, the agent skipped 10 (52.6 %), above the 50 % target. 17 of 19 rows matched the expectations frozen before any code existed.
4. Both disagreements were predicted before the code. Keyword stuffing (P05) fooled the agent; the prompt injection (P06) was not included.
5. The proposal covers exactly two postings, both Figma roles that can be held remotely in the United States. Both ask for 5+ years of experience, which Priya does not have.
6. S50 (Notion, "Software Engineer, Early Career (AI)") is deferred to Priya, because its workplace signals conflict.
7. Every displayed claim about the covered and deferred postings was checked against the raw capture by an independent checker (PASS_WITH_FLAGS, 2 flags).
8. An approval is bound to fingerprint `da9e8562…` and expires at 2026-12-13T20:54:51Z.
9. Changing one posting, or the scope, invalidates an approval.
10. The controlled failure was predicted, triggered, caught by the independent checker and recovered, and the recovery was byte-identical to the original proposal.
11. The agent makes no network requests, and it never applies, emails, messages or logs in.
12. The submission contains no personal data about anyone other than Aditya.
13. Every covered posting was observed on its board on 2026-12-06.
14. All 54 tests pass.
