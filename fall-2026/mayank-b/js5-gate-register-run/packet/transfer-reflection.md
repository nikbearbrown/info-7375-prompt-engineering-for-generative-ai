# transfer-reflection

Packet document 10 of 10 (Ch15 L126, L280-316). It holds the final decision about Mayank's own use of the agent, and what transfers.

- Claude Code drafted the comparison. **The weights, the choice and the reflection are Mayank's**, marked _pending_ until he gives them.
- The controlled recovery it cites is in [CONTROLLED-FAILURE.md §7–§9](../CONTROLLED-FAILURE.md).

## The question
Would Mayank rely on this agent for his own search tomorrow? His real profile would stay local; the Priya config would be swapped for his own.

## The four options, against the same criteria (drafted by Claude Code from the records)

| Criterion | Ship (use as is) | Narrow | Defer | Stop |
|---|---|---|---|---|
| Benefit | 909 → 10 reviewable postings a day across 3 boards | the same list, used as a reading list only | none until the condition is met | none |
| Data exposure | public boards only; nothing personal sent ([data-boundary](data-boundary.md)) | same | same | none |
| Action consequence | one local file; never applies | same | none | none |
| Evidence strength | the gate's refusals seen live (E1, E3); rules checked on 10 eval postings and 40 tests ([evidence](evidence.md)) | same | — | — |
| Weak evidence | rule 5 never fired on a real posting; 2 false keeps in the queue; the evaluation set is small | the narrow use doesn't depend on those | the condition names them | — |
| Reversibility | full (delete the file) | full | full | full |
| Review labour | 10 items, about 20 min a day (assumed; one inferred data point: about 15 min) | same | — | — |
| Consent | only Mayank's own data | same | same | — |
| Maintenance | boards change daily; rules need re-checking when titles shift (F1: 3 title changes in 10 days) | same, but errors cost less | — | — |
| Unresolved harm | trusting a sponsorship reading for a real visa decision; missing a good posting on a skip rule | sponsorship readings shown, never trusted; skipped postings still in `evaluated.jsonl` | — | — |

**Sensitivity (Ch15 L292).**
- Remove the external write: there is none, so nothing changes.
- Cut retention: the raw files are public anyway.
- The owner withdraws consent: he simply stops running it.
- The checker disagrees once: F1 showed the disagreement is a refusal, not a silent pass.
- The backlog doubles: the queue grows and approval still covers only 10.

## Decision (Mayank)
- **Chosen:** _pending_. Claude Code's recommendation, which he may reject: **Narrow**. Use the approved list as a daily reading list for these 3 boards only. Read every posting before acting. Never treat a sponsorship reading as an answer; ask the employer or OGS.
- **Rejected alternatives and why:** _pending_.
- **Conditions, owner, review date, change triggers:** _pending_. Suggested: owner Mayank; review date 2026-12-20, the Final Project date; re-check the rules if a week's false keeps exceed 2 of 10.
- **One sentence of epistemic restraint:** _pending_.

## Transfer (Mayank, each pointing to project evidence)

| | Mayank's answer | Evidence it points to |
|---|---|---|
| One task I will hand to an agent more readily | _pending_ | |
| One capability I will keep practising myself | _pending_ | |
| One decision that stays mine | _pending_ | |
