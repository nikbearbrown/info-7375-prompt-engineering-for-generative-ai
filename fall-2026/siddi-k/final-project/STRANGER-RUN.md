# STRANGER-RUN

The brief: "Someone who did not help build it (a classmate, a friend, or a TA) runs your project from your README on a
clean machine, and you write STRANGER-RUN.md: who it was, what they did, where they got stuck, and what you changed. If
you cannot find anyone, say so and describe how you tested from a clean clone yourself."

The three sections below are kept apart, as Siddi asked (D26): an independent stranger's run, Siddi's own
verification, and Claude's pre-release check.

## 1. The stranger run

*Siddi's own account is still to come, in Siddi's own words: who each person was (named as they agree to be), what
they did, where they got stuck, and what Siddi changed. Until then, this section holds only Siddi's messages, quoted
exactly, the stranger's saved output, and Claude's labelled comparison.*

### The run on Windows

**Siddi, 2026-12-20 17:35 ET (typed, verbatim):** "Ok he has done it all without stuttering, he even sent me his
terminal script as proof"

- **The stranger's terminal output, as he sent it to Siddi** (his account name redacted):
  [evidence 68](evidence/implementation/68-stranger-run-terminal.txt "expects: The stranger run: the stranger's terminal output").
- **The copy:** `final-project-stranger-2705ca3f.zip`, a `git archive` of commit `2705ca3f` that Claude built at
  16:12 ET (SHA-256 `1e4e821a2d8f9246ee9779e342e99f779e43e84dbbc60bcebf6bdf5f0ececcb4`). He ran it in Windows
  PowerShell on his own computer, with Python 3.12.10.

*Compared by Claude, step by step, with the expected lines in README.md's "First run on a clean machine":*

| Step | What his terminal printed | As expected? |
|---|---|---|
| 1 | `Python 3.12.10`; `ssh-keygen -?` printed `unknown option -- ?` and its usage | yes for ssh-keygen. README asks for Python 3.13 and says older versions were not tested; 3.12.10 ran every step |
| 2 | `Expand-Archive` and `cd` into `final-project`, with no message | yes |
| 3 | `Ran 218 tests in 55.662s`, `OK (skipped=2)` | yes |
| 4 | `evaluated 15: propose 1, refuse 3, defer 11, escalate 0`, then RECONSIDERED (9) | yes |
| 5 | `NO VALID APPROVAL: no approve decision for this run` (the exit code was not printed) | yes |
| 6 | `NO APPROVAL names this proposal … nothing authorizes it` | yes |
| 7 | `release refused: the shortlist is not released without a counting approval`; one line in `evidence/refusals.jsonl` at 22:31:57Z | yes |
| 8 | `found 3 ['D03', 'D06', 'D07'] … recall 1.00 … correct 10/10` | yes |
| 9 | `18 documents, 150 links, 0 not OK`; 18 claims `SUPPORTED` | yes |
| 10 | not run (optional) | — |

*Seen by Claude in the output, not raised by the stranger:* the independent check prints two different fingerprints
(stored `7174258a…`, recomputed `f8764b62…`) with no explanation on screen. Siddi's run printed the same (evidence 67).
The reason is that this proposal was built under the 8-field fingerprint used before 2026-12-20
([audit-note.md](packet/audit-note.md "expects: Historical fingerprints: what changed")).

### An earlier attempt, on a Mac

Another friend started first, on macOS. Siddi's messages, quoted exactly (typed):
- 16:53 ET: "no matches found - ? for ssh-keygen". This was README step 1. In zsh, the Mac's default shell, an
  unquoted `?` is a filename wildcard, so the command never reached ssh-keygen.
- 17:26 ET: "ok his mac has an issue so i asked another friend with a windows im doing it again from step 1".

What the Mac's issue was, and how far that attempt got, is not recorded.

### Changed after the stranger runs

Claude changed README.md's step 1 after these runs. It now gives macOS users the quoted form `ssh-keygen '-?'`, and it
says that a stranger's run passed with Python 3.12.10 (`df79371a`, 17:39 ET). The quoted form was not tried on a Mac.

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
