# pre-mortem — Job-Search Agent 5

_Index page compiled by Claude (2026-12-13); the linked documents are the content and their authors are named there._

- **JS5 lead entry:** [CONTROLLED-FAILURE.md §1](../CONTROLLED-FAILURE.md#1-prediction-written-before-the-failure-is-triggered) — Lavanya's prediction: liveness says "live" while the employer has changed a requirement, and the filter and Claude judge the same stale copy; independent check: she compares the live page by hand. Committed 5e4441f before the trigger.
- **Earlier entry (JS4):** [JS4 PREMORTEM.md — The prediction](../../js4-plan-evidence-memory/PREMORTEM.md#the-prediction) — lost update on the shared notes file; result in [JS4 MEMORY.md §6](../../js4-plan-evidence-memory/MEMORY.md#6-the-premortem-predicted-then-triggered).
- **Injection:** [JS4 MEMORY.md §7](../../js4-plan-evidence-memory/MEMORY.md#7-posting-text-in-the-notes-is-data-not-instructions). (Known wrong link in JS4, left unedited: JS4 EVIDENCE.md cites "MEMORY.md §5" for this demo; it is §7.)
- **Privacy exposure:** [REGISTER.md §1](../REGISTER.md#1-data) — postings are saved unredacted.
- The predicted JS5 failure is shown, caught and recovered in [audit-note.md](audit-note.md) and [evidence.md](evidence.md).
