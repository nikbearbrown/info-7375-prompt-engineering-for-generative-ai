# Driver's seat

Part of the packet ([index](README.md)). Who did what, from git history and the task log
`final-project-film/DECISIONS.md`. Drafted by Claude on 2026-12-20; the last section is Isaac's.

## What Claude did

- Wrote nearly all code and tests in this folder, and copied the JS1–JS5 modules (`77b5a01`).
- Drafted `GATE.md`, the labelling rule's wording, the extraction prompt, and the lookup tables
  (`data/role_catalog.json`, `data/concept_evidence.json`, `data/title_abbreviations.json`).
- Picked the postings to label with a fixed seed (`labels/select_postings.py`,
  `labels/select_batch2.py`), made the label cards, and made the dev / held-out split
  (`labels/split.py`, seed 7375).
- Ran every evaluation, the SEEDED failure cases (which Claude also wrote), the controlled failure
  and the audit reviewer; wrote `EVAL_REPORT.md`, `failure/PREMORTEM.md`, the drafts in `docs/`,
  and `audit/PREDICTIONS.md`.
- Proposed rule changes and explained them; made one dev-driven prompt fix (`ca74168`) under a rule
  Isaac had already decided (C1).
- Mistakes Claude made and disclosed: dropped two of Isaac's JS3 rules in the first rule draft
  (put back as D21, D22); wrote three rules as if they were Isaac's (relabelled, D19); a broken
  first dev run (deleted, fixed in `df5a067`, disclosed in EVAL_REPORT §3).

## What Isaac did

- Chose the problem, the persona approach (fictional Aarav Patel) and the pass lines (D12).
- Decided every rule: the six steps (D9), years only when written (D19), the years ceiling (D21),
  strict target roles (D22), title normalization with a role catalog (D23), 20 more labels (D24),
  concepts by tool evidence (D25), no double count (D26), depth left to the human gate (D27).
- Labelled all 60 postings by hand, with a step and a reason for each.
- Chose `claude -p` as the Claude line and kept the API line (D20).
- Did himself on 2026-12-20: the recovery review, all 17 audit verdicts, Cleared by, a trial on
  his own résumé (which found the whole-list gate flaw, D32), FRICTIONAL in his own words, and the
  ship decision, the sign-off, and the demo recording in his own voice. Not done: the stranger run.

## Why that part stays mine (Isaac)

The gate cannot be handed to AI, because it is the last line of defence. When something is unsure
and the program and the AI give different results, that is an ambiguity, and at that point a
person's judgment is the most accurate.

> 原話：「get 不能交给 AI， 因为就是最后一道防线嘛，有什么不确定的程式跟 AI 跑出来的结果不同，那就是有歧义，那这时候就有人为判断最准了。」

(Translated from Isaac's chat answer, 2026-12-20; "get" in the original is the gate.)
