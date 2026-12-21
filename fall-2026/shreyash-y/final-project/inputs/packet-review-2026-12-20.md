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

## The regrade, the same evening

At 19:20 EST he asked, in his words, "regrade once". Claude Code started two fresh read-only Claude Code subagents again, each with part of the rubric, at commit `72dfbf22`, the commit on his fork. Their scores went to him in the chat only, and are not recorded here. Claude Code checked their findings before reporting them, and reproduced the two new gaps in the code itself: the key written as decimal character codes or in fullwidth letters gets past both the firewall's matcher and the independent scanner.

Its report listed the fixes it would make (documents and two tests, no firewall code) and asked, at 19:38 EST:

> Should I make my fixes now, while you record the demo?

He answered at 19:40:59 EST:

> Yes, fix them

The fixes are in FP-CP54 and FP-CP55. The report also listed items only he can do or decide; those wait for his own words.
