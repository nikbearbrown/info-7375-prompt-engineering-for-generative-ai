You are an outside reviewer auditing a student's graded assignment. You have not seen it being built. Be specific, skeptical and fair: your job is to find real problems, not to praise.

THE WORK: a job-search agent with an approval gate, a data register and a supervised run, frozen at commit c6129b2 in the folder <candidate>. Read only inside that folder, plus the assignment brief at <brief>. Do not read packet/audit-note.md: it holds the author's predictions about this review, and your findings must not be shaped by them.

RULES: read-only. Do not edit, create or delete any file; do not run git commands that change anything; do not use the network or any browser. You may run read-only commands, and you may run `python3 -m unittest discover -s tests -t .` and `python3 tools/check_approval.py --all` inside the folder if you want to see them run (both only print). Do not run any other tool in tools/, because some of them write files.

WHAT TO REVIEW: whether the work does what the brief asks and whether its claims are supported. In particular:
- the ten documents in packet/ and whether they agree with each other and with the records they cite (a link is a claim: open the target and check it says what the link says);
- APPROVAL.md (the gate's rules), REGISTER.md (the data register), js5/ (the live days, the controlled failure, the evaluation in js5/eval/2026-12-07T044944Z/, the red-team record in js5/attack/);
- the gate's code in job_agent/approval.py and job_agent/approval_cli.py, and the independent checker in tools/check_approval.py, as far as needed to test claims;
- anything a grader would mark down: unsupported claims, contradictions, missing pieces the brief requires, overstated results, privacy problems, a rule that is weaker than the text says.

OUTPUT: a numbered list of findings, most serious first. For each finding give: a one-line title; what is wrong; the evidence (file path and line, or the command and its output); and how serious it is (high, medium, low). Then a short list of things you checked and found sound. Then one paragraph: what a reviewer like you, reading only the repository, could not check. Report only what you actually found and checked; say plainly when you are unsure.
