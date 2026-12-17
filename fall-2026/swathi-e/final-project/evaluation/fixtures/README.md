# Synthetic labels (SEEDED)

`synthetic_labels.csv` holds SEEDED labels written by Claude Code (Opus 5.5) on
2026-12-17 for the scorer tests only. They are not Swathi's reference labels and
not human judgments; they were chosen so that the SEEDED replay run in
`fixtures/synthetic/` has known P1, P2 and P3 counts. The real frozen labels stay
outside the repository and are never read by the agent loop or by Claude.

Columns: `company, title, label` (label: Match, No match or Ambiguous, any case).
The last row belongs to no input in the run; the scorer must ignore it and must
not copy it into its results.

Expected score of the full SEEDED replay run (12 inputs): P1 correct = 4
(001, 008, 009, 010), P2 incorrect matches = 1 (006), P3 model ambiguous = 1 (009);
referrals: model ambiguous 1, check failed 6, invalid model response 1.
