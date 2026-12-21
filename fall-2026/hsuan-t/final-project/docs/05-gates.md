# 05 · Gates

Packet document 5 of 10 ([index](README.md)). Drafted by Claude on 2026-12-20. Every human approval
in this project, what the approver saw when making it, and who cleared it. **"Cleared by" is Isaac's:** he confirmed
each cell in chat on 2026-12-20 and Claude typed it. Claude cleared no gate; for G5 Claude ran the
held-out set, but only after Isaac said to go on.

## The runtime gate (the one the system enforces)

The morning-list gate ([GATE.md](../GATE.md) §5, `agent/gate.py`).

- **What the approver sees:** the cards (board, id, title, location, URL, label, reason, quotes,
  SHA-256 of the posting text) and the fingerprint of exactly those cards, printed by
  `python -m agent gate <run folder>` before the question.
- **How Isaac answers:** per card, by number (since 2026-12-20, his catch while trying the agent
  on his own résumé: one answer per list could not say "card 3 yes, card 5 no"). "Approve which
  cards?" then "Refuse which cards?"; every card not named is deferred.
- **How the approval is bound to that:** the approval stores each card's own hash and the whole-list
  fingerprint. At check time each card's hash is computed again from the cards on disk. A changed
  or added card falls back to defer; the other cards keep their answers. An approval older than
  24 hours, a future time, or `cleared_by` other than Isaac approves nothing.
- **Outcomes:** approve, refuse, defer per card; escalate when the cards or the approval cannot be
  read. With nobody at the terminal every card is deferred.
- **Tests:** `tests/test_contract_gate.py`, `tests/test_loop_and_gate_cli.py`, `tests/test_gate_per_card.py`.
- **Used so far:** once, in `runs/SEEDED-e2e/runs/2026-12-20T170142Z/approval.json`, the answer was
  `defer` with `cleared_by: nobody`, because the run was scripted and no person answered.
  On 2026-12-20 Isaac answered the gate himself at a terminal, card by card, in the recorded demo:
  approve 2, refuse 1, defer 1 ([runs/SEEDED-demo-recorded/](../runs/SEEDED-demo-recorded/), `approval.json`).

## Project gates (approvals during the build)

| Gate | What the approver saw | Evidence | Cleared by |
|---|---|---|---|
| G1 Labelling rule approved before the first label | `labels/LABELING_RULE.md` (+ `.zh.md`) | rule commit `578e7c7` before labels `8539379`; approval date line in the rule | Isaac, 2026-12-20, confirmed in chat before the first label |
| G2 Rule changes D19, D21–D23, D25–D27 | each change explained in Chinese, with example postings | task log `DECISIONS.md`; commits in [04-plan.md](04-plan.md) | Isaac, each change decided in chat (his words quoted in `DECISIONS.md`) |
| G3 Hand labels, 60 postings | the label cards `labels/label_cards*.md` (persona skills at the top) | `labels/labels.csv`, `labels/labels_b2.csv` | Isaac, labelled all 60 by hand |
| G4 Gate contract before code (R36) | `GATE.md` and its tests | `f174f8a` | Claude drafted it on 2026-12-20 from Isaac's decisions, his final-project plan (film) and his own JS2 `GATE.md` (written by Isaac, 2026-11-08); Isaac read it and agreed. (原話：恩 我有看過 他也是按照我期末專案的film 去寫的 所以某種程度上也是我同意的) |
| G5 Held-out run, once, with final code | the final commit `ca74168` | `6c70a98`; [EVAL_REPORT.md](../EVAL_REPORT.md) §4 | Claude ran it once, after Isaac said to go on (「那我標完了 你可以接著做了」) |
| G6 Recovery review after the controlled failure | `failure/evidence/01-planted.*`, `02-recovery.*`, the diff | [failure/RECOVERY_REVIEW.md](../failure/RECOVERY_REVIEW.md), Isaac's section | Isaac, 2026-12-20, signed in chat |
| G7 Audit findings judged genuine or false positive | `audit/reviewer-raw.txt` | [09-audit-note.md](09-audit-note.md), Isaac's column | Isaac, 2026-12-20, judged all 17 in chat |
| G8 Ship / narrow / defer / stop | this packet | [10-transfer-reflection.md](10-transfer-reflection.md) | Isaac, 2026-12-20: ship (answered in chat) |
| G9 Sign-off, signed or withheld | this packet | [SIGN-OFF.md](SIGN-OFF.md) | Isaac, 2026-12-20: signed (asked Claude to type it, in chat) |
