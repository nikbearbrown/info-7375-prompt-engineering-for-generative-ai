# JS5 verify command

`python fall-2026/hsuan-t/js5-gate-register-run/verify.py` runs every JS5 check in one go and
says which pass, which fail and which are not built yet.

## Sub-features

- `tests`: the whole pytest suite (old `tests/` and `fall-2026/hsuan-t/js5-gate-register-run/tests`, per `pytest.ini`) exits 0.
- `order`: `check_order.py` — APPROVAL.md and REGISTER.md committed before any gate code (C1). "Before" is git ancestry, not clock time: the first commit under `gate/` must be a descendant (後代) of the commit that added both documents. A gate commit made on a branch without the documents, or one that is an ancestor of them but carries a later timestamp, is `FAIL`. With the documents committed and no gate code yet it is `PENDING`.
- `baseline`: the pre-change pytest output is saved in `fall-2026/hsuan-t/js5-gate-register-run/evidence/baseline-pytest.txt`.
- `approval` and `skip-rate`: see [JS5 approval gate](./js5-approval-gate.md) and [JS5 skip rate](./js5-skip-rate.md).
- `gate-tests`: `tests/test_gate.py` exists and the suite passes.
- `controlled-failure`: the three files in `failure/evidence/` exist and `check_order.py` prints `prediction-before-trigger: PASS`.
- `audit-order`: `check_order.py`'s `prediction-before-review` line — `PENDING` until `audit/reviewer-raw.txt` is committed, then `FAIL` if the commit adding `## Prediction` to `docs/09-audit-note.md` comes after it (or is missing), `PASS` if it is an older ancestor, and `PASS (same commit <sha>; order not provable from git history, ...)` when both landed in one squashed commit (on this repository: `6ef7f89`).
- `documents-and-links`: the ten `docs/` files exist and [check_links.py](./js5-check-links.md) prints `broken: 0`; any broken link is `FAIL`.
- `sign-off`: the last section of the JS5 `README.md`. `FAIL` when a subsection is missing or Not checked has fewer than 3 items. While only the person's fields are open it prints exactly `sign-off: PENDING (Cleared by, Review verdicts, Decision, Signed)` — the agent never fills these; Isaac does. Right after it comes a bare `person-fields: PENDING` line (the same status, for readers that only parse `<name>: STATUS`).

## Reading the output

- `PASS`: the check holds. `FAIL`: it does not; the reason is the indented line on stderr. `PENDING`: waiting for something not done yet (usually a person).
- Exit code 1: at least one line is `FAIL` — something is broken. Exit code 2: no `FAIL`, but something is `PENDING` — the expected state until Isaac signs. Exit code 0: all `PASS`.

## How to get to it (user POV)

From the repository root, type the command above. A TA does the same from a clean clone.

## Driving it

Preconditions: a checkout with `.venv` set up as in `docs/skills/verify-job-search-agent/SKILL.md` `## Launch` step 1 (pytest installed). JS5 needs no Launch/Doctor/Cleanup of the JS4 helper. Type a literal `<run>` path (e.g. `.verify-runs/js5-1`); the helper `docs/skills/verify-job-search-agent/scripts/js5-verify` saves each command and its output in `<run>/evidence/js5-<verb>.txt` and logs it to `<run>/evidence/actions.jsonl`.

- Run all checks with evidence: `python docs/skills/verify-job-search-agent/scripts/js5-verify verify <run>` — same expected result as the next step.
- Order check with evidence: `python docs/skills/verify-job-search-agent/scripts/js5-verify order <run>` — expected `order: PENDING` while APPROVAL.md and REGISTER.md are not committed or no gate code exists yet.
- Read the rule documents: `cat fall-2026/hsuan-t/js5-gate-register-run/APPROVAL.md` — expected headings Proposal, Scope, Expiry, Predicate, Fingerprint rule, Outcomes (approve, refuse, defer, escalate each with a condition), Attention budget, Cleared by and Approved fingerprint, the last two holding `PENDING`. `cat fall-2026/hsuan-t/js5-gate-register-run/REGISTER.md` — expected `## Data`, `## Owners`, `## Never`, `## People`, `## Deferral`; Never lists 不投遞、不寄信、不傳訊息、不登入、真實履歷不上 GitHub.
- Lock test and order tests (criteria 3 and 5): `python docs/skills/verify-job-search-agent/scripts/js5-verify tests <run>` — expected each test of `tests/test_notes_lock_processes.py` (two spawned processes, 50 notes each, 100 unique ids) and of `test_check_order.py` (FAIL when gate/ is committed first or on a branch without the documents, PASS when gate/ descends from the documents commit, PENDING with documents and no gate) listed `PASSED`, none skipped or xfailed.
- Break an old test to see FAIL: `python docs/skills/verify-job-search-agent/scripts/js5-verify break <run>` — copies the checkout into a temporary folder, adds one `assert False` test to its `tests/`, runs verify there; expected `tests: FAIL`, last line `xfail: N`, `Exit code 1`. The real `tests/` is never touched; the copy is deleted afterwards.
- Run all checks without the helper: `python fall-2026/hsuan-t/js5-gate-register-run/verify.py` — expected: `tests: PASS`, `order: PASS`, `baseline: PASS`, `approval: PASS`, `skip-rate: PASS`, `gate-tests: PASS`, `controlled-failure: PASS`, `audit-order: PENDING` (until the review is committed), `documents-and-links: PASS`, `sign-off: PENDING (Cleared by, Review verdicts, Decision, Signed)`, and the last line `xfail: N` (today `xfail: 0`). No line ends in `FAIL`. Shown as `Exit code 2` because something is PENDING.
- Run the order check alone: `python fall-2026/hsuan-t/js5-gate-register-run/check_order.py` — expected once `APPROVAL.md` and `REGISTER.md` are committed and there is no gate code yet: `order: PENDING - rule documents committed; no gate code yet` (`Exit code 2`). Once gate code exists: `PASS` (`Exit code 0`) only if the first commit under `gate/` is a descendant (後代) of the commit that added APPROVAL.md and REGISTER.md; otherwise `FAIL` (`Exit code 1`). A second line `prediction-before-trigger: PASS|FAIL|PENDING` follows (C4, see [JS5 controlled failure](./js5-controlled-failure.md)); its `FAIL` also makes the exit code 1.

## Gotchas

- Takes about 10 s: it runs the full pytest suite, including a test that starts two processes.
- Per-check reasons are printed on stderr, indented, so stdout stays one status per line.
- `order` reads `git log`; outside a git checkout it reports `PENDING`.

## Code

- `fall-2026/hsuan-t/js5-gate-register-run/verify.py`, `fall-2026/hsuan-t/js5-gate-register-run/check_order.py`
- Tests: `fall-2026/hsuan-t/js5-gate-register-run/tests/test_verify_skeleton.py`, `tests/test_notes_lock_processes.py`
