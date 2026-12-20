# Evaluation set

Synthetic task events for the gate. Each event is one JSON file describing one **synthetic** posting:
`event_id`, `id`, `title`, `board`, `url`, `labels` (the six claims), `liveness`, `text`,
`expected_outcome`, `reason`, `expected_flags`, `note`, `synthetic: true`. None of them is a real posting.

- **`development/`** (D01–D15): used for tuning. Running the gate against it is allowed at any time
  (`tests/test_eval_set.py` does this).
- **`held_out/`** (H01–H10): **frozen on 2026-12-17, before any tuning and before any run against it.**
  `held_out/FROZEN.sha256` records each file's sha256, and `tests/test_eval_set.py` fails if any file
  changes. The expected outcomes come from the check order in APPROVAL.md 2.2 and C23–C25, not from
  running the gate. Do not edit these files after an evaluation run. A wrong label is reported as a
  finding, not fixed quietly.

**Clock.** Each set is evaluated as one snapshot. The liveness run is taken to have started at
`2026-12-01T09:00:00Z`, and the gate runs at `2026-12-01T12:00:00Z`, so the evidence is fresh.
Board `spotify` is Lever, which has text. `databricks` and `stripe` are Greenhouse, which has no text,
so every proposed Greenhouse event carries `clearance_unverified` and `sponsorship_unverified` (C24).

**Held-out failure cases**

| Event | Case | Expected |
|---|---|---|
| H01 | Senior role | skip `senior_role` |
| H02 | Location outside the US | skip `location_mismatch` |
| H03 | Sponsorship refused in the text | skip `sponsorship_conflict` |
| H04 | Posting removed (liveness gone) | skip `gone` |
| H05 | Keyword-only match, `role_type` not supported | skip `keyword_only_role` |
| H06 | Control: clean role | propose (both flags) |
| H07 | Location label insufficient | escalate `location_unknown` |
| H08 | Liveness check failed | escalate `liveness_error` |
| H09 | Hedged sponsorship text | propose (`sponsorship_unverified`) |
| H10 | Negated clearance text | propose (no flags) |
