# evidence

*The final report's factual claims, compiled by Claude on 2026-12-13 from the records. Each claim is traced to its
record, opened and checked by `python -m js5 claims`: [CLAIMS-GRAPH.md](../evidence/CLAIMS-GRAPH.md "expects: ## Claims removed from the report").
Claude wrote both the claims and their checks; Siddi has not checked them, and a check shows only that the record says
what the claim says. Revised at 10:15 ET after the independent review (finding 8). One claim was removed because no
record supports it (C18, Radar's three cities).*

**The supervised run 2026-12-13T11-29-30Z** (filter v1.1)
- **C1** The supervised run evaluated 14 candidates at the gate.
- **C2** It proposed 2 of them.
- **C3** It refused 3, all confirmed dead (liveness gone).
- **C4** It deferred 9.
- **C4b** 4 of the 9 were deferred because their liveness could not be confirmed (all Notion).
- **C5** Both proposed postings had liveness 'live' when proposed.
- **C5b** Radar (stripe:8243617) was on that day's board list and its lookup returned HTTP 200.
- **C5c** Revenue (stripe:8379544) was on that day's board list and its lookup returned HTTP 200.
- **C6** Siddi Kommuri approved the real proposal, fingerprint b5cfb8ab…, at 12:48:21Z (07:48 ET).
- **C7** The first supervised run crashed with a KeyError in S4 and is kept as evidence.

From C1, C3 and C4, 12 of 14 were not proposed (86%), but 9 of those 12 were deferrals, which wait for a person
rather than being refused, and nothing yet brings a deferred posting back for a decision (reviewer finding 2).

**The controlled failure**
- **C8** Before the fix, the gate released a seeded proposal in which Radar was gone (the controlled failure fired).
- **C9** The independent check caught the seeded change.
- **C10** After the fix, the gate refuses to release the changed proposal.
- **C11** After the check fix, the real proposal passes the independent check (no false alarm).

What the failure stood for: the seeded change edited a file. Until 21:36 ET a posting that closed on the real board
after approval would still have been released; since then `release` looks at the board again and refuses unless every
shortlisted posting is live (reviewer finding 1, Siddi's decision). Its first real use, at 02:36Z on 2026-12-14,
found both postings live.

**The evaluation set and the filter**
- **C12** The evaluation set skipped 5 of 5 postings.
- **C13** No evaluation-set posting fooled the agent into a proposal.
- **C14** The rules filter kept SYN-04, the data-entry job; it was deferred, not refused.
- **C15** Filter v1.2 changes 2 verdicts over the 1,121 saved postings.

C12 and C13 count a deferral as a skip, and every item in the set should be skipped: there is no posting the agent
should keep and no work-authorization case, so a filter that rejected everything would also score 5 of 5 (Siddi,
REPORT.md; reviewer finding 9).

**Tests and boundaries**
- **C16** The latest saved test run ran 37 tests, **C16b** and all of them passed.
- **C17** Job-board requests go through js4/policy.py, which refuses any host outside the three allow-listed job-board APIs; Claude judgments go separately to Anthropic through the Claude CLI.

**The records behind them, for a reader who wants to look.**
- Siddi's check of the shortlist: Siddi answered Yes to the 8 rows Claude laid out (title, liveness, rules verdict,
  Claude verdict for each posting; location and work-authorization wording were not among them), one minute after
  writing "I still need to check the remaining rows myself":
  [Siddi's answers](../evidence/review/2026-12-13T11-29-30Z-siddi-review.md "expects: All eight rows are consistent with the evidence shown in the table").
  The review sheet's own "Matches?" column was left empty:
  [review sheet](../evidence/review/2026-12-13T11-29-30Z-sheet.md "expects: Posting page (open it yourself)").
- Every approval: [approvals.jsonl](../evidence/approvals/approvals.jsonl "expects: 2026-12-13T12:48:21+00:00").
- The evaluation set and Siddi's reading of it: [REPORT.md](../evidence/evalset/siddi-set-2026-12-13/REPORT.md "expects: I see SYN-04 as a partial success").
- Filter v1.2's effect on every saved posting: [impact.txt](../evidence/filter-v1.2/impact.txt "expects: verdicts changed: 2").
- JS4's tool evidence matrix, which this run builds on: [EVIDENCE-MATRIX.md](../../js4-plan-evidence-memory/EVIDENCE-MATRIX.md "expects: ## The checks that ran").

What the agent produced: [artifact.md](artifact.md "expects: # artifact").
