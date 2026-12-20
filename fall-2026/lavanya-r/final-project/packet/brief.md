# Brief

> Sections marked **[Lavanya R writes]** are for the author's own words. Bullets under each are
> questions to answer, with links to the evidence the answer should point at. Delete the bullets when done.

## The need
**[Lavanya R writes]**
- What goes wrong today when someone follows a README? (Your October `webapp` failures are real material: [October brief](../../final-project-film/PROJECT-BRIEF.md).)

## Who owns it, who is affected
**[Lavanya R writes]**
- Owner: who decides to run it and answers for it.
- Affected: README authors whose work gets a verdict; people who rely on the report. How could an author contest a verdict? (Every verdict cites a receipt line and command: [artifact](artifact.md).)

## What success looks like (observable)
**[Lavanya R writes]**
- Your held-out target was "≥4 of 5 caught, ≤1 false alarm" ([answer key](../eval/answer-key.json)). Say also what the result must *not* be (e.g. an outage blamed on the README). Results: [eval/RESULTS.md](../eval/RESULTS.md).

## What it is not for
**[Lavanya R writes]**
- It reports; it never fixes a README. It does not run anything without a person's approval. What else?

## What would make it inappropriate
**[Lavanya R writes]**
- e.g. READMEs that need secrets, real accounts, `sudo`, or private networks; anything where running the steps has effects outside the container. See [action-surface map](action-surface-map.md) and [data boundary](data-boundary.md).

## Changed since the October pitch
**[Lavanya R writes]** One container per README run instead of one per step ([decision](../notes/2026-12-15-container-decision.md)); narrowed scope; batch gate ([fixture plan](../notes/2026-12-15-fixture-plan-v1.md), section 2).
