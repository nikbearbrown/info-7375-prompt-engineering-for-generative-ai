# premortem

*Index page compiled by Claude on 2026-12-13 from the documents it links. The predictions are Siddi's.*

**JS5.** Siddi's prediction, written and committed before the supervised run, based on an assistant draft (the
header says so): [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md "expects: I expect a posting's location or liveness status to change after approval").

- It happened as predicted when triggered on purpose (seeded):
  [What happened](../CONTROLLED-FAILURE.md "expects: ## What happened (SEEDED; 07:50 ET, commit 68060da9)").
- What the prediction did not foresee: the faulty release overwrote a legitimate one
  ([record](../CONTROLLED-FAILURE.md "expects: Not predicted: the overwrite of the earlier, legitimate release")), and
  after recovery the independent check raised a false alarm
  ([record](../CONTROLLED-FAILURE.md "expects: ## New problem found after recovery (08:54 ET, not predicted)")).
- A failure nobody predicted, before any of that: the first supervised run crashed in S4
  ([console](../runs/2026-12-13T11-26-29Z/console.txt "expects: KeyError")).

**JS4.** The premortem predicted a lost update; the experiment found it, and found corruption more often:
[JS4 FRICTIONAL.md](../../js4-plan-evidence-memory/FRICTIONAL.md "expects: My premortem predicted a lost update").

What the record shows afterwards: [evidence.md](evidence.md "expects: # evidence").
