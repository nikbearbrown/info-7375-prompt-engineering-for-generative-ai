# STRANGER-RUN

The brief: "Someone who did not help build it (a classmate, a friend, or a TA) runs your project from your README on a
clean machine, and you write STRANGER-RUN.md: who it was, what they did, where they got stuck, and what you changed. If
you cannot find anyone, say so and describe how you tested from a clean clone yourself."

The three sections below are kept apart, as Siddi asked (D26): an independent stranger's run, Siddi's own
verification, and Claude's pre-release check.

## 1. The stranger run

*Not written yet. Siddi's to write, in Siddi's own words: who it was, what they did, where they got stuck, and what
Siddi changed. If no one was available, Siddi says so here.*

## 2. Siddi's own clean-clone verification

*Not written yet. Siddi's to write: what Siddi ran, on which copy, and what each step printed.*

## 3. Claude's pre-release check (not a stranger run, and not Siddi's verification)

Claude built this project, so this is no stranger run. It shows only that the README's steps worked once on the machine
they were written on.

- **2026-12-20 08:16–08:18 ET:** Claude extracted a zip of commit `ff80c6ab` (the project folder alone) into an empty
  folder outside the repository. It then ran README.md's "First run on a clean machine" steps 3–9 exactly as written,
  on Windows 11 with Python 3.13.2
  ([evidence 63](evidence/implementation/63-readme-first-run-in-clean-extraction.txt "expects: README 'First run on a clean machine'")).
- **What each step printed:**
  - step 3, the tests: `OK` with Git's ssh-keygen (the saved output keeps only its last lines); 211 tests, `OK`
    with 2 skipped, when Windows' ssh-keygen came first;
  - steps 5–7: `check`, the independent check and `release` each refused with exit code 1, and the refusal was
    logged in the copy;
  - step 8, the dev replay: 10/10;
  - step 9: links 0 not OK; every claim SUPPORTED.
- **Changed afterwards:** the README now says that some tests print `released 1 postings -> runs/R/...`, and that
  this is expected (`6ab6b3ee`).
- **Again after D26, 2026-12-20 08:58 ET:** a zip of commit `295bc8fb`, extracted the same way. Steps 3–9 matched
  the README: 218 tests OK (OK with 2 skipped with Windows' ssh-keygen); check, the checker and release refused;
  10/10; links 0 not OK; 18 claims SUPPORTED
  ([evidence 66](evidence/implementation/66-regression-after-d26-and-prerelease-check-2.txt "expects: Claude's pre-release check 2")).
- **Earlier:** an export of commit `c52751e7`, also outside the repository, passed its 162 tests and reproduced the
  dev replay
  ([evidence 32](evidence/implementation/32-fresh-export-c52751e7.txt "expects: Ran 162 tests")).
- **Not covered:** macOS and Linux, another Windows machine, a GitHub clone (nothing is pushed yet), and the optional
  live run (step 10).
