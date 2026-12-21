# Commit map: hashes that changed when the work was rebased onto the class repo
*Written by Claude Code (facts). Pushing to the shared class repository required `git pull --rebase`, which gives unpushed commits new hashes. Two commit **messages** (which cannot be edited without rewriting history) still name the old hashes. Code comments in the final-project code were updated to the new ones; two files copied unchanged from JS5 keep their JS5 references.*

| Old hash (named in) | New hash on GitHub | What it is |
|---|---|---|
| `d3dce4c` (message of `f590fd3`, the tests for findings #1/#2) | `fcbaa11` | my judgments of the 10 review findings and my decision to fix #1 and #2 |
| `66412e4` (message of `e42e8aa`, the review) | `0bb613d` | my review prediction, committed before the review |
| `df8ba8f` (`tests/test_gate.py`, copied unchanged from JS5) | `2fcbd65` | my JS5 expected gate answers (`../js5-gate-register-run/eval/gate_scenarios.md`) |
| `5c8f47f` (`tools/trigger_failure.py`, the JS5 trigger, kept unchanged) | `e49f6f5` | my JS5 failure prediction |
