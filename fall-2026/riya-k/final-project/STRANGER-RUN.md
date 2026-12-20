# Stranger run

**Nobody who did not help build it was available before the deadline (2026-12-20).** I am saying so, as the brief
allows, instead of inventing a stranger. So:

- **No stranger ran the README.**
- **The second-person check of 5 gold answers (CONTRACT §5, `eval/second-check.md`) was not done.** The only human
  check of the answer key is my own raw-row hand check (eval/hand-check.md). This is listed under "Not checked" in
  [SIGNOFF.md](SIGNOFF.md).

## What I did instead: a clean-clone test (run by Claude Code in my session, 2026-12-20)

To get as close to a stranger's machine as I could, every offline README command was run in a **fresh `git clone`**
of the committed repo, in a new folder, with an **empty environment** (`env -i`, a new empty `HOME`, `PATH=/usr/bin:/bin`
only): no caches, no settings, no `__pycache__`, nothing from my working copy.

| Attempt | Commit | What happened | Record |
|---|---|---|---|
| 1 | `c1d6b99` | **Two problems.** (1) With `PATH=/usr/bin:/bin`, `python3` was macOS's built-in **Python 3.9.6**, not the 3.13 I built with. On 3.9, `sqlite3` reports "one statement at a time" as a `sqlite3.Warning`, not a `ProgrammingError`, so 2 tests **errored** (`test_two_statements_refused`, `test_hidden_drop_refused_without_retry`). A stranger on a fresh Mac would have hit this. (2) The README's controlled-failure command no longer showed the failure: after my v1.1 recovery the agent *rejects* the fan-out, so the "own check passes" step it promised could not be reproduced. | [evidence/clean-clone/1-first-attempt-c1d6b99.txt](evidence/clean-clone/1-first-attempt-c1d6b99.txt) |
| fix | `dce6eb2` | `gtsql/policy.py` catches both exception types; `tools/stage_failure.py --as-v10` switches the v1.1 check off to reproduce the original failure; README updated (Python 3.9+, new commands) | git diff `dce6eb2` |
| 2 | `dce6eb2` | **Every offline README step passed on both Python 3.9.6 and 3.13.7**: 38 tests OK, 6/6 wrong versions, 30/30 recompute, offline pipeline 10/10, original failure reproduced (FAIL, fan-out, 4.62×), stubborn fan-out → could_not_answer, recovery PASS with 0 disagreements, F1/F2 refused | [evidence/clean-clone/2-after-fix-dce6eb2.txt](evidence/clean-clone/2-after-fix-dce6eb2.txt) |

**Note on hashes:** the tests ran on commits `99f3100` and `cb76fe2`, which became `c1d6b99` and `dce6eb2` when I
rebased onto the course repo (same code). The transcript files were renamed to the new hashes; their contents are
unedited raw output.

**Not covered by the clean-clone test:** the live Claude commands (they need a Claude Code login, which a stranger
would bring themselves; they were run in my own session, see packet/07-evidence.md), Linux and Windows, and a human
reading the README for the first time: the hardest part of a stranger run (unclear wording, missing steps) is exactly
what a test run by the builder's own tools cannot find.
