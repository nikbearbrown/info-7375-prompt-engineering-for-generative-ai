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

**Siddi, 2026-12-20 11:21 ET (typed, verbatim):** "Here is the terminal I think we got everything as expected"

- **Siddi's terminal output, as Siddi pasted it** (the account name redacted):
  [evidence 67](evidence/implementation/67-siddi-clean-clone-verification-terminal.txt "expects: Siddi's own clean-clone verification").
- **The copy:** a zip of commit `a6286ac0` that Siddi built with `git archive`, extracted into a new folder on the
  Desktop at 11:18 ET. Run in Windows PowerShell with Python 3.13.2.

*Compared by Claude, step by step, with the expected lines in README.md's "First run on a clean machine":*

| Step | What Siddi's terminal printed | As expected? |
|---|---|---|
| 1 | `Python 3.13.2` | yes |
| 3 | `Ran 218 tests in 31.655s`, `OK (skipped=2)` | yes (Windows' ssh-keygen; the 2 skipped tests need Git's ssh-agent) |
| 4 | `evaluated 15: propose 1, refuse 3, defer 11, escalate 0` | yes |
| 5 | not in the first paste. Siddi ran it afterwards; Siddi, 11:27 ET (typed, verbatim): "just tested step 5 too expected result came out". The output was not pasted, so it is not in evidence 67 | Siddi's report: yes |
| 6 | `NO APPROVAL names this proposal … nothing authorizes it` | yes |
| 7 | `release refused: the shortlist is not released without a counting approval`; one line in `evidence/refusals.jsonl` at 16:20:06Z | yes |
| 8 | `found 3 ['D03', 'D06', 'D07'] … recall 1.00 … correct 10/10` | yes |
| 9 | `18 documents, 147 links, 0 not OK`; 18 claims `SUPPORTED` | yes |

*Anything more about this run is Siddi's to add, in Siddi's own words.*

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
