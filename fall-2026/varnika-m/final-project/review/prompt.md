You are reviewing a student's final-project folder, `final-project/`, read-only. It is a job-search agent in Python's
standard library: a fetch loop with budgets and a permission policy (`agent/`), a filter and flags, a human approval
gate (`final/gate.py`, a changed copy of `js5/gate.py`), an independent trail audit (`final/trail.py`), a held-out
evaluation (`eval/`), a controlled failure (`controlled-failure/`), and a ten-document packet (`packet/01`–`10`). Most of
it was built by Claude Code on the student's instruction; the documents say which parts are hers.

`review-context/git-log.txt` is the folder's `git log` (the snapshot itself is not a git repository). Links that start
with `../../final-project-film/` or `../final-project-film/` point outside this snapshot and cannot be opened here.

Find **genuine problems**, the kind a careful grader or a security reviewer would raise:
- a bug in `final/*.py` (or the copied code it relies on) where the gate could write an apply-later list that
  `CONTRACT.md` or `APPROVAL.md` says it must not, or where the trail audit or the claims check could pass something it
  should fail;
- a claim in any `.md` file that the records in this folder do not support, or that overstates what was checked,
  including the evaluation's claims about its held-out set;
- **seams**: two files that each look fine but disagree with each other (a document versus the code, one packet
  document versus another, a count or a time in one place versus another, a commit order the log contradicts);
- privacy or honesty issues: a simulation or seeded run presented as real, a missing label, Claude Code's work shown as
  the student's, a human step that is not shown as human.

For each finding give: a number, a one-line title, the file and line (or the two files for a seam), the evidence you saw,
and why it matters. Report at most 10 findings, most important first. Say plainly what you checked and found sound. Do
not edit anything, and do not invent file contents: cite only what you read.
