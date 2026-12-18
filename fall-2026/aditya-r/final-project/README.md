# DayThread — final project (INFO 7375, Fall 2026, Aditya Raj)

**Status (2026-12-17): checkpoint 1 closed; data and training pipeline prepared, not yet trained;
application not yet implemented.** This folder holds the pre-build gate: the first six packet documents ([packet/](packet/brief.md)), a stub interface
([daythread/api.py](daythread/api.py)) and blank acceptance tests that Aditya writes before
implementation ([tests/acceptance/](tests/acceptance/README.md)). It also holds the held-out
schema, the isolated generation prompt and the validation and sealing tool
([eval/heldout/SCHEMA.md](eval/heldout/SCHEMA.md)). A separate, explicitly AI-authored reference suite written by Claude
([tests/claude/](tests/claude/README.md)) covers nine further gaps. It is not Aditya's gate.

DayThread will be a local, synthetic-data check-in workflow. It keeps a client's raw words, checks
them independently with a student fine-tuned model and deterministic rules, and shows the evidence
to a coordinator, who approves, refuses or defers before a separate executor writes a local
simulated receipt. Plan: [packet/plan.md](packet/plan.md). Earlier work:
[October pitch and replay](../final-project-film/README.md),
[November plan film](../final-project-film-2/README.md).

Process records: [FRICTIONAL.md](FRICTIONAL.md) · [VERIFICATION.md](VERIFICATION.md) ·
[CONTRIBUTIONS.md](CONTRIBUTIONS.md).

Phase 1 (prepared 2026-12-17, awaiting Aditya's review):

```bash
uv venv --python-preference only-managed --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -B -m data.generate        # deterministic train/dev data (seed 7375) -> data/*.jsonl
.venv/bin/python -B -m data.check_leakage   # exact and near-duplicate checks -> data/reports/, data/review/FLAGGED.md
.venv/bin/python -B -m data.report          # data/STATS.md and the review sample data/review/SAMPLE-40.md
.venv/bin/python -B -m unittest discover -s tests/unit -t .
.venv/bin/python -B -m train.finetune --dry-run   # loads the pinned base model; no training
```

Fine-tuning (`python -B -m train.finetune`) is launched by Aditya after he approves the keyword
baseline and the data. Application and dashboard plan: [ARCHITECTURE.md](ARCHITECTURE.md).

This README will be rewritten for a stranger once the system runs.
