You are reviewing a graduate student's assignment packet: "Job-Search Agent 5 — the gate, the register, and the supervised run" (INFO 7375, Chapters 13–15). The packet is in the current directory: fall-2026/mayank-b/js5-gate-register-run/. Its earlier assignments are in the sibling folders js1-… to js4-… and may be read to check links and claims.

Your role is CRITIQUE ONLY. You may read files; you may not edit anything, run anything, or propose rewritten text. You cannot approve or stop anything; your findings are input to the student, who judges each one.

Find the most important problems a careful instructor or TA would find. Aim at the seams between documents (a claim in one file that another file or a run record contradicts or does not support), not only within one file. Look especially at:
1. APPROVAL.md and src/js5/{gate,execute,fresh,canon}.py: does the gate do what APPROVAL.md says? Can a changed, expired, reused, or wrongly-attributed approval still write? Is any condition in the predicate weaker than written?
2. CONTROLLED-FAILURE.md vs notes/F1-PREDICTION.md vs the run records under runs/: was the failure really predicted first, triggered, and caught by a check that fails differently from what it checks?
3. CLAIMS.md and claims/REPORT.md vs the records and scripts/recompute_claims.py: is any claim stronger than its evidence? Any edge that does not bear on its claim?
4. REGISTER.md and packet/data-boundary.md: anything mislabeled, any owner or consent that is asserted without a record, any retention or deletion promise not backed?
5. eval/EVAL_SET.json and the eval runs: can this evaluation set actually embarrass the proposal? Is the skip rate reported honestly?
6. packet/*.md: does each of the ten documents do its job, and does each link say what the linking sentence claims?
7. Honesty: anything in past tense that did not run, a simulation presented as live, a Claude contribution presented as the student's, or a decision presented as the student's that the record shows Claude made.

For EACH finding give: a short title; the exact location (file and line number, or file and section; for a seam, both locations); what is wrong; the evidence you read that shows it (quote a few words); and how serious it is (high / medium / low). Do not report anything you cannot locate in the files. If you are unsure, say "unsure" and why. Do not pad: if there are only a few real findings, report only those. End with one paragraph: what this kind of review (a model reading files, with no access to the student, the employers, the job boards, or the people named) could not check.
