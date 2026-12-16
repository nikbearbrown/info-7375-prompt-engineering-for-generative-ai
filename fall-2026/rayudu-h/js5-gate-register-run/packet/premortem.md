# 6. Premortem

> Part of the JS5 packet (Chapter 15). **A link is a claim**: every link below has the words it says the target contains, and `python -m js5.packet links` opens each target and checks them. Links to JS1–JS4 are pinned to each assignment's final commit.

- **JS4** predicted a lost update in the shared notes and triggered it on purpose: 103 entries were lost with the version check off, and 0 with it on.
- **JS5, Claude's prediction:** a dead posting slips through on a valid yes. It was triggered, and the release was refused.
- **JS5, Hemanth's predictions (H1–H6):** H1–H4 are Claude's four examples, which Hemanth pasted back; H5–H6 are in Hemanth's own words. Each was triggered before any fix. The results, before → after:
  - **H1** (a yes reused after expiry, on another list or another run): refused → refused.
  - **H2** (an approval Claude writes itself): one naming Claude Code is refused. One naming Hemanth is still **accepted**, and Hemanth chose to keep it as a known limit.
  - **H3** ("four years" in words): got through → skipped.
  - **H4** ("Toronto, CA"): got through → skipped.
  - **H5** (Applied AI titles first): not ranked → the 2 that qualify are ranks 1–2.
  - **H6** (the Microsoft stack): not matched → matched. **0 of the 34 real postings are proposed**: 27 are skipped and 7 are Staff/Senior roles deferred over the budget.

- [JS4 premortem](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/3a9fbd7/fall-2026/rayudu-h/js4-plan-evidence-memory/PREMORTEM.md) says: "## Prediction 1 (to be triggered on purpose): the lost update"
- [JS5 controlled failure, the prediction](../CONTROLLED-FAILURE.md) says: "## 1. The prediction, written before the failure was triggered"
- [Hemanth's predictions after the fix](../evals/hemanth-predictions-report-after.json) says: "a record naming Hemanth, written by Claude with no message from Hemanth"
