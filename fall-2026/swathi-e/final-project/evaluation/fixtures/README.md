# Synthetic dev labels (SEEDED)

`synthetic_dev_labels.csv` holds SEEDED labels written by Claude Code (Opus 5.5)
on 2026-12-17 for the scorer tests only. They are not Swathi's reference labels
and not human judgments; they were chosen so that the SEEDED replay run in
`fixtures/synthetic/` exercises every rule in packet/PLAN.md section 10. The real
frozen labels stay outside the repository and are never read by the agent loop
or by Claude. As in section 10.5, this file plays the role of a dev label file.

Columns (section 10.5): `company, posting_title, label, legal_entity`.
label: Match, No match or Ambiguous (any case). legal_entity: a legal employer
name (case and punctuation are ignored), `none found` or `Unresolved`
(`Unresolved` only with an Ambiguous label, section 11.4). Its company and
posting_title pairs are exactly the 12 inputs of `fixtures/synthetic/inputs.csv`
(section 11.5).

Expected score of the full SEEDED replay run (12 inputs, pre-gate classifications):

| Input | Pre-gate | Label | legal_entity | Counted as |
|---|---|---|---|---|
| 001 | match | Match | Brightwater Robotics, Inc. | P1 correct: label match and every cited filing is this entity after normalization (11.3) |
| 006 | match | No match | Oakhaven Foods Inc. | occupation error (10.3) |
| 008 | match | No match | none found | P2 (10.2, none found) |
| 009 | ambiguous | Ambiguous | Unresolved | P1 correct |
| 010 | match | No match | Harborview Ledger Holdings LLC | P2 (10.2, different legal entity) |

P1 correct = 2, P2 = 2, occupation errors = 1, P3 (model ambiguous) = 1,
match on an ambiguous label = 0; referrals: model ambiguous 1, check failed 6,
invalid model response 1.

3x3 comparison (rows pre-gate, columns label), total 12:

| Pre-gate \ Label | match | no match | ambiguous |
|---|---:|---:|---:|
| match | 1 | 3 | 0 |
| no match | 0 | 0 | 0 |
| ambiguous | 4 | 3 | 1 |
