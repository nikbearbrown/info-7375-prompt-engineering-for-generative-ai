# evidence

*The final report's factual claims, compiled by Claude on 2026-12-13 from the records. Each claim is traced to its
record, opened and checked by `python -m js5 claims`: [CLAIMS-GRAPH.md](../evidence/CLAIMS-GRAPH.md "expects: ## Claims removed from the report").
One claim was removed because no record supports it (C18, Radar's three cities).*

**The supervised run 2026-12-13T11-29-30Z**
- **C1** The supervised run evaluated 14 candidates at the gate.
- **C2** It proposed 2 of them.
- **C3** It refused 3 (confirmed dead).
- **C4** It deferred 9 (4 Notion postings whose liveness cannot be confirmed, 5 split verdicts); with C3 that is 12 of 14 skipped (86%).
- **C5** Every proposed posting was live (list and lookup agreeing) when proposed.
- **C6** Siddi Kommuri approved the real proposal, fingerprint b5cfb8ab…, at 12:48:21Z (07:48 ET).
- **C7** The first supervised run crashed with a KeyError in S4 and is kept as evidence.

**The controlled failure**
- **C8** Before the fix, the gate released a seeded proposal in which Radar was gone (the controlled failure fired).
- **C9** The independent check caught the seeded change.
- **C10** After the fix, the gate refuses to release the changed proposal.
- **C11** After the check fix, the real proposal passes the independent check (no false alarm).

**The evaluation set and the filter**
- **C12** The evaluation set skipped 5 of 5 postings.
- **C13** No evaluation-set posting fooled the agent into a proposal.
- **C14** The rules filter kept SYN-04, the data-entry job; it was deferred, not refused.
- **C15** Filter v1.2 changes 2 verdicts over the 1,121 saved postings.

**Tests and boundaries**
- **C16** The latest saved test run ran 32 tests, **C16b** and all of them passed.
- **C17** Every network request is checked against an allow-list of three public job-board API hosts.

**The records behind them, for a reader who wants to look.**
- Siddi's field check of the shortlist: [review sheet](../evidence/review/2026-12-13T11-29-30Z-sheet.md "expects: Matches? (Siddi)") and
  [Siddi's answers](../evidence/review/2026-12-13T11-29-30Z-siddi-review.md "expects: All eight rows are consistent with the evidence shown in the table").
- Every approval: [approvals.jsonl](../evidence/approvals/approvals.jsonl "expects: 2026-12-13T12:48:21+00:00").
- The evaluation set and Siddi's reading of it: [REPORT.md](../evidence/evalset/siddi-set-2026-12-13/REPORT.md "expects: I see SYN-04 as a partial success").
- Filter v1.2's effect on every saved posting: [impact.txt](../evidence/filter-v1.2/impact.txt "expects: verdicts changed: 2").
- JS4's tool evidence matrix, which this run builds on: [EVIDENCE-MATRIX.md](../../js4-plan-evidence-memory/EVIDENCE-MATRIX.md "expects: ## The checks that ran").

What the agent produced: [artifact.md](artifact.md "expects: # artifact").
