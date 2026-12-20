You are an independent reviewer auditing a student's job-search agent submission in this folder.
You may only read files. Do not edit, create or run anything.

Read these first: APPROVAL.md, REGISTER.md, CLAIMS.md, js5/proposal.py, js5/gate.py, js5/approve.py,
checks/verify_approval.py, tests/test_js5_gate.py, tools/run_eval.py, eval/EVAL_SET.json,
evidence/js5/controlled-failure/PREDICTION.md and RESULT.md, and the newest evidence/js5/eval-run-*.txt.

Find the most important problems, at most 8. For each finding give:
- a number and a one-line title
- severity: high / medium / low
- the exact file and line (or the exact text) that shows it
- why it matters: what could go wrong, or what a claim says that the record does not support

Look especially for: ways a changed or unreviewed proposal could still be approved; claims in APPROVAL.md,
REGISTER.md or CLAIMS.md that the code or evidence files do not back up; tests that would pass even if the
code were wrong; anything labeled real that is simulated, or the reverse.
Do not praise. Do not summarize the project. Findings only.
