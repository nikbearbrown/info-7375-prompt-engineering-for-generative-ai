# Implementation record: changes, failed runs, unexpected issues

Siddi asked (D10, 2026-12-19 18:21 ET): "Please preserve evidence of failed
tests, implementation changes and any unexpected issues encountered along the
way." Claude adds to this file in order and never rewrites earlier entries.
Each step's full test run is saved next to it (`NN-*.txt`). Times are US
Eastern, from the system clock.

## 00 · 18:22 ET · before any implementation

Run `00-before-implementation.txt`, on commit `b010a97e` (the freeze): 55 run,
38 pass, 18 errors. This is the expected starting point.

## 01 · 18:24 ET · permissions (D5, D8)

**Changed:**
- `js4/policy.py`:
  - a refusal log, with one line per refusal, written before the exception
  - history roots that can't be overwritten or deleted
  - `write_new`, `append_line`, `remove`, `replace_file`
  - reads of `private/` and of credential-like names refused
  - `reports/` added as a write root
  - a redirect refusal
- `js4/http.py`: redirects are logged through the policy.
- `js4/store.py`, `js4/notes.py`: the three file moves and deletes go through
  the policy.
- Regenerated reports now go to `reports/` instead of `evidence/`:
  `js5/claims.py`, `js5/links.py`, `tools/review_sheet.py`.

**Run** `01-permissions.txt`:
- The whole suite still shows 55 run and 18 errors, because the D5 file
  imports `js5.reconsider` (not built yet), so it can't load.
- Run alone with that module stubbed, D5 gives 19 run and 18 pass. The one
  error is the recheck test, which needs `reconsider.recheck_liveness`.
- The 37 inherited JS5 tests pass.

**Design choice to note:** if writing the refusal log itself fails (for
example, the disk is full), the action is still refused, but that line is
lost.
