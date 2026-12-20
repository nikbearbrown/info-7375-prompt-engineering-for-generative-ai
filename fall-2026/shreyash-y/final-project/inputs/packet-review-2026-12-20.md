# Shreyash's request for a grade before pushing, and his answer on the errors it found

Received in the Claude Code chat on 2026-12-20 at 15:56 EST, when Claude Code asked whether
to push the branch to his fork for the stranger run. Quoted exactly:

```text
grade the assignment before pushing it
```

## What Claude Code did with it

Claude Code wrote most of the project, so it did not grade it itself. It started two fresh Claude
Code subagents, read-only, each with the assignment's rubric and a part of it to grade. One took
the working system, the evaluation and the control; the other took the controlled failure and the
audit, the packet and the decision, the demo and the stranger run, FRICTIONAL.md and the GitHub
posting. Each re-ran the README's commands and the tests in a scratch folder, opened links and
claims to check that their targets say what the text says, and reported every claim stronger than
its evidence. Claude Code re-read every line they named and reproduced their two probes before
reporting. **Their scores went to Shreyash in the chat and are not recorded in this repository.**

Claude Code then asked, at about 16:09 EST: "Should I fix the errors the reviewers found in my
documents now?" Its message said that it would write the two new gaps up as known limits, as he had
chosen for the earlier ones, unless he wanted the code fixed. He answered at 16:11 EST.
Quoted exactly:

```text
Yes, fix them
```

**What Claude Code does with it:** corrects the documents, writes the two new gaps up as known
limits (L7, L8) with a script that shows them on the code as it is, names one more untested gap
(L9), and changes no firewall code. One docstring in `mcpfw/audit.py` said more than the code does
and is corrected as L6's comments were, comments only. Nothing is pushed until his final approval.
