# transfer-reflection

Packet document 10 of 10 (Ch15 L126, L280-316). It holds the final decision about Mayank's own use of the agent, and what transfers.

- Claude Code drafted the comparison. **The choice and the reflection are Mayank's**, quoted verbatim below.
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
- **Chosen: Defer.** Mayank's words, verbatim ([notes/answers-chat-2026-12-13.txt](../notes/answers-chat-2026-12-13.txt) message 5):
  > "Decision: Defer, there are few errors to be fixed, I'd only use this agent once these are fixed and the figures are trustable, currently I'd only use this agent for getting me job listing and i'd be specific for the agent to not send auto-emails, not make sponsorship decisions, and no fit judgments."
- Claude Code had recommended **Narrow** in the draft; Mayank chose differently.
- **Rejected alternatives and why:** not stated separately by Mayank beyond the sentence above.
- **Conditions and owner:** owner Mayank. The condition, in his words, is "once these are fixed and the figures are trustable": the acknowledged findings in [audit-note.md](audit-note.md#findings-judged-by-mayank), including the two code bugs (11, 12). No review date was set.
- **Epistemic restraint:** his sign-off line in [SIGNOFF.md](../SIGNOFF.md).

## Transfer (Mayank, each pointing to project evidence)

| | Mayank's answer | Evidence it points to |
|---|---|---|
| One task I will hand to an agent more readily | "currently I'd only use this agent for getting me job listing"; "drafting email by the agent is fine" | the 909 → 10 proposal; [FRICTIONAL e](../FRICTIONAL.md) |
| One capability I will keep practising myself | "its better to undersatnd whats going on, get a full understanding and then writing the log or answer" | [FRICTIONAL d, f](../FRICTIONAL.md); TA feedback on JS3/JS4 |
| One decision that stays mine | "I would not let this agent email the recruiters automatically or decide on sponsoring questions, im gonna do that myself ... I wouldnt let it judge whether a job fits me or not, anything that's out my understanding i'll contact OGS myself" | rules 5–6, [REGISTER.md](../REGISTER.md) never-list |

*The transfer rows quote Mayank's answers to FRICTIONAL d–f and his decision (2026-12-13); Claude Code placed each quote in a row.*
