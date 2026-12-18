# DayThread — final project (INFO 7375, Fall 2026, Aditya Raj)

**Status (2026-12-18): application and dashboard implemented and tested; data reviewed; keyword
baseline frozen; the checker is not trained yet (Aditya launches training).** This folder holds the pre-build gate: the first six packet documents ([packet/](packet/brief.md)), a stub interface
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

Phase 1 (prepared 2026-12-17; Aditya's review applied and keyword baseline frozen 2026-12-18):

```bash
uv venv --python-preference only-managed --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -B -m data.generate        # deterministic train/dev data (seed 7375) -> data/*.jsonl
.venv/bin/python -B -m data.check_leakage   # exact and near-duplicate checks -> data/reports/, data/review/FLAGGED.md
.venv/bin/python -B -m data.report          # data/STATS.md (add --sample-out PATH for a new review sample)
.venv/bin/python -B -m eval.score --split dev          # keyword + untrained (+ fine-tuned once it exists)
.venv/bin/python -B -m eval.score --split challenges
.venv/bin/python -B -m unittest discover -s tests/unit -t .
.venv/bin/python -B -m train.finetune --dry-run   # loads the pinned base model; no training
```

Fine-tuning (`.venv/bin/python -B -m train.finetune`, optionally `--max-dev-fpr 0.15`) is launched by
Aditya only. Application and dashboard plan: [ARCHITECTURE.md](ARCHITECTURE.md).

Run it (local only, http://127.0.0.1:8765; Python 3.12, no Node needed):

```bash
./start.sh
```

Without a trained model the dashboard says so and every check stays `incomplete` (sentences kept as
`needs_review`, no proposals). Tests:

```bash
.venv/bin/python -B -m unittest discover -s tests/acceptance -t .   # Aditya's gate (model tests skip until trained)
.venv/bin/python -B -m unittest discover -s tests/claude -t .       # Claude's reference suite
.venv/bin/python -B -m unittest discover -s tests/unit -t .
.venv/bin/python -B -m unittest discover -s tests/server -t .
```

Stack note: the course contributor guide (`AGENTS.md`) asks for Python-only implementations and its
validator (`scripts/validate_course.py`) flags the TypeScript files in `web/`. Aditya chose the
React/TypeScript dashboard on 2026-12-17; see [ARCHITECTURE.md](ARCHITECTURE.md). Third-party
front-end packages and licences: [web/package.json](web/package.json) (MIT, ISC, Apache-2.0; the
Geist font is OFL-1.1).

This README will be rewritten for a stranger before submission.
