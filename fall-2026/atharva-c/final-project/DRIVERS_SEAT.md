# DRIVER'S SEAT: who did what

*Claude wrote the left column from this session's actual history (2026-12-13/14). **Atharva writes the right column and the last section.***

## What Claude (Opus 5.5, Claude Code desktop) did

- Read the October pitch and the hand-run planted-fault evidence. Found the October sandbox venv and the source parquet, and checked its SHA-256 against the recorded one.
- Proposed and wrote:
  - the data slicing (`data/make_data.py`)
  - the 16-fault catalogue
  - the contract
  - the premortem
  - the budget
  - all tests
  - the 11 failure cases with predictions
- Wrote all code in `sf/`.
- Ran:
  - every test
  - the heuristic loop (v0 and v1)
  - the failure cases
  - the held-out evaluation (the controlled-failure trigger)
  - the dbt cross-check with a fixture approval
- Found and fixed its own bugs (FRICTIONAL.md): `unique_rows` SQL, the truncated heuristic, a loop attribute error.
- Drafted every document in this folder, marking what Atharva must confirm.
- Started a separate Claude subagent as reviewer.
- **Started the final on the JS5 job-search agent before Atharva corrected it to Seeded Faults.** That work is set aside on branch `final-project-js5-attempt`.

## What Atharva did

*TODO-ATHARVA, for example:*

- Chose Seeded Faults, in October and again on 2026-12-13.
- Did the October alternatives check (GX, dbt, dbt-expectations) and the first planted-fault test.
- Reviewed and accepted, or changed, the contract, the catalogue and the predictions.
- The approval session.
- The recovery decision.
- The stranger run.
- The recording.
- The rulings on the review findings.
- The decision.

## What stays mine, and why

*TODO-ATHARVA, in your own words. A prompt to react to, not text to adopt:*

- **Approving a suite for the dbt project.** It decides what a team gets paged for. I am accountable for that, and the tool cannot be.
- **The recovery trade-off.** Noise against coverage is a judgment about the people who will read the alerts.
- **Which faults are worth planting.** The catalogue defines what "good" means, so the agent must not choose its own exam.
