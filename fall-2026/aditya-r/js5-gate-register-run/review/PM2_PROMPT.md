# The prompt given to the PM-2 technical-review agent (verbatim)

- **Sent:** 2026-12-10, about 05:07 UTC, by Claude Code.
- **To:** a new, separate general-purpose agent, with no shared context.
- **Access:** read-only access to the repository folder and git. It could run code only in its own copy.
- **The only edit:** the absolute path of the folder is replaced by `<the JS5 folder in the course-repo working tree>`.

---

You are a read-only technical reviewer. A student's course submission includes a "controlled failure" demonstration called PM-2. Review whether that demonstration and its recovery are sound. Report real problems with located evidence; do not invent problems, do not soften real ones.

Repository folder (a git working tree; do NOT modify anything in it, do not commit, do not checkout other revisions in place):
  <the JS5 folder in the course-repo working tree>

You MAY run read-only git commands there (git log, git show, git diff between commits). To run any code, first copy the folder to a new temporary directory of your own (cp -R "<folder>" "$(mktemp -d)/copy") and run it in the copy with /usr/local/bin/python3 (standard library only, offline). 

What PM-2 claims (read these first):
- packet/pre-mortem.md, section "PM-2: a consistently tampered capture" (the prediction Q-a..Q-e, the independent check, the recovery criterion).
- evidence/controlled_failure_2/README.md (the casebook), evidence/controlled_failure_2/before_fix_observed/ and evidence/controlled_failure_2/formal/ (outputs).
- Code: js5/failure2.py, scripts/verify_manifest.py, js5/inputs.py (check_provenance, read_capture), js5/gate.py (G3), tests/test_boundaries.py::TestProvenance.
- The commit sequence claimed: 61df12b7 (prediction) -> b80fe7d2 (trigger code) -> 7dba1834 (harness fix) -> f09ef227 (before-fix evidence) -> 6dcf5e35 (recovery). Verify the order and contents with git, including that the prediction commit contains no PM-2 code and that the before-fix evidence was committed before the recovery code.

Questions to answer with evidence:
1. Was the prediction committed before any PM-2 code and before any PM-2 output? Is there any sign of an earlier run?
2. Does the before-fix evidence actually show what the casebook says (checker PASS, synthetic gate APPROVED, manifest check catches exactly two files)?
3. Is the manifest check genuinely independent of the run in the way claimed, and what does it share?
4. Does the recovery do what the recovery criterion says (run refuses, gate G3 SCOPE_INVALID, untampered outputs unchanged, before-fix state reproducible)? Try at least one tamper variation of your own in your copy (e.g., tamper a different raw file, or tamper only the sidecar, or also rewrite MANIFEST.sha256) and report what happens.
5. Does the provenance_check=False keyword create a reachable bypass from the command line?
6. Anything else wrong, overstated, or mislabeled in the PM-2 record.

Report format (plain text):
1. First line: your model identifier as you know it, and today's date as you know it.
2. Scope: what you opened and the commands you ran.
3. Findings T1, T2, ...: title; location; what is wrong; evidence (short verbatim quote or command output); severity (high/medium/low).
4. Answers to questions 1-6 in one or two lines each.
5. What you could not check.
Keep it under about 1,000 words.
