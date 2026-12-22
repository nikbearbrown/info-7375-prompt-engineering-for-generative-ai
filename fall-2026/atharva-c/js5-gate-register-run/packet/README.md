# The packet — ten documents (Chapter 15)

*Drafted by Claude (Opus 5.5) on 2026-12-07 for my review. Every link here is checked by `python3 -m agent.linkcheck` (result: [out/linkcheck.txt](../out/linkcheck.txt)): the target must exist, any #anchor must be a real heading, and a link followed by a `says:` note (an HTML comment holding a quoted phrase) must point at a file that actually contains that phrase.*

| # | Document | What it holds | Main sources |
| :--- | :--- | :--- | :--- |
| 1 | [Brief](01-brief.md) | What the agent is for and for whom | JS1 contract, JS4 README |
| 2 | [Data boundary](02-data-boundary.md) | What data it may touch | [REGISTER.md](../REGISTER.md), policy |
| 3 | [Action-surface map](03-action-surface-map.md) | Every action, who may take it | JS1 action surface, JS2 gate |
| 4 | [Plan](04-plan.md) | The steps of one supervised run | JS4 PLAN, JS5 additions |
| 5 | [Gates](05-gates.md) | Every gate between a fetch and an action | [APPROVAL.md](../APPROVAL.md), JS3 filter, JS4 verify |
| 6 | [Premortem](06-premortem.md) | Failures predicted before running | JS4 PREMORTEM, [CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md) |
| 7 | [Evidence](07-evidence.md) | Where every number comes from | JS4 evidence matrix, [CLAIM_GRAPH.md](../CLAIM_GRAPH.md) |
| 8 | [Artifact](08-artifact.md) | The final report, every claim tagged | claim registry |
| 9 | [Audit note](09-audit-note.md) | Predicted findings, a reviewer's findings, my rulings, the Gap Account | [AUDIT_NOTE.md](../AUDIT_NOTE.md) |
| 10 | [Transfer reflection](10-transfer-reflection.md) | The decision, and what transfers | [SIGNOFF.md](../SIGNOFF.md) |
