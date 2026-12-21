# Acceptance tests (the gate) — Aditya's

These tests are written by Aditya Raj before DayThread is implemented. Claude wrote only the blank
scaffold (2026-12-16) and does not edit the test bodies. Claude's extra tests live separately in
`../claude/` and are credited there.

## Run

From `final-project/` (no packages needed; Python 3.10+):

```bash
python3 -B -m unittest discover -s tests/acceptance -t . -v
```

Before implementation every test either skips as `UNWRITTEN` or, once written, errors with
`NotImplementedError: pre-build stub`. Errors are expected at that point: the test is written and
the code does not exist yet.

## Write a test

1. Open a `test_*.py` file. Each method's docstring asks the questions the test must answer.
2. Replace `self.unwritten()` with your test. Use `self.app()` for a fresh DayThread on a fresh
   temporary database, `Turn(speaker, text)` for turns, and the interface in `daythread/api.py`.
3. For each handoff H1–H5 write at least one success and one broken input. Add more broken inputs as
   extra methods.
4. Shapes, reason codes and hashing: `daythread/INTERFACE.md` (current version in its title). Doubles in
   `daythread/testing.py`: `ConstantChecker(score)`, `RecordingChecker(score)`, `FailingChecker()`,
   `corrupt_turn_text(db_path, turn_id, new_text)` (simulates editing SQLite directly), and
   `load_trained_checker_or_skip(self)` for tests that need the real model.
5. Commit your tests before asking Claude to implement anything against them.

If the interface cannot express something your contract needs, say so; changing it is a recorded
decision, not a silent edit.
