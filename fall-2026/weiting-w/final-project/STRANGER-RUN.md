# STRANGER-RUN

## Run 1 (2026-12-20)

- **Who:** a friend from my major, who had not seen the project before and is not a
  programmer. I showed them how to open a terminal and paste commands; nothing about the
  project itself.
- **Machine and Python version:** Windows x64, Python 3.15, Git Bash (UCRT64).
- **What they did:** Followed the README without modifying the project code. Installed the
  dependencies, ran the unit tests, completed the rule-mode demo and G2 approval, ran all
  five evaluation sets, attempted the real-project evaluation, tested the controlled
  failure, and completed the packet link check. The optional live Claude run was not
  performed.
- **Where they got stuck:**
  - Unit tests: "2 failed, 76 passed in 2.44s". Two tests failed because Windows paths
    used backslashes while the tests expected forward slashes.
  - Evaluation: dev 8/22, held-out 6/15, my held-out 2/8, hard 0/15, audit 3/7. All five
    sets reported `"expected_findings_matched": 0`.
  - Real-project evaluation: `PermissionError: [WinError 5]` (access denied) while
    deleting a temporary Git directory.
  - The demo, G2 approval, controlled failure, and packet link check all completed
    successfully.

| step | expected | on Windows |
|---|---|---|
| install | works | pass |
| unit tests | 78/78 | 76/78 |
| rule-mode demo | 5 findings | 5 findings |
| G2 approval | Reviewed | Reviewed |
| dev / held-out / my held-out / hard / audit | 22, 15, 8, 6, 7 | 8, 6, 2, 0, 3 |
| real projects | finishes | PermissionError |
| controlled failure | wrong fix rejected | rejected |
| packet link check | 0 failed | 0 of 108 failed |

- **What I changed afterwards:**
  - Cause of the test and evaluation failures: the report wrote file paths with the
    operating system's separator (`Assets\Scripts\X.cs` on Windows), and the evaluation
    compares them with `Assets/Scripts/CaseUnderTest.cs`. Every finding looked like it
    was in another file, so only the cases that expect no findings passed (8 of dev's 22
    are such cases). All paths in reports, traces and the index are now written with `/`
    on every system.
  - Cause of the PermissionError: git marks its own files read-only, and Windows refuses
    to delete read-only files. The real-project harness now clears that flag before
    deleting, and no longer copies `.git` into each planted copy.
  - Linux: 78 tests passed and every evaluation gave the same numbers as before. Not yet
    re-run on Windows.
  - Commit: "Fix Windows paths found in the stranger run" (the same commit as this record).
