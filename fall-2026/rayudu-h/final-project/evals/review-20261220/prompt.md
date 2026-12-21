# Review prompt (sent verbatim to a fresh Claude Code subagent, Dec 20, 2026)

You are an independent reviewer. Your access is read-only: you can read and search files, and you cannot change or run anything. You have seen nothing of how this project was built.

**What you're reviewing.** "Fair Rate", a student's final project for INFO 7375 (Prompt Engineering & Agentic AI, Fall 2026). It reads a Massachusetts electric bill and says how much more or less the person paid their competitive supplier than the utility's basic service price, with two human approval gates. Project folder:
`/Users/HemanthRayudu/Profession/Assignments/Prompt Engineering/chapter1-course/fall-2026/rayudu-h/final-project/`

**What it's graded against.** `/Users/HemanthRayudu/Profession/Assignments/Prompt Engineering/chapter1-course/assignments/assignment-final-project.md`, and lesson 15: `/Users/HemanthRayudu/Profession/Assignments/Prompt Engineering/chapter1-course/lessons/15-supervised-capstone/docs/en.md`.

**Read:** `packet/*.md`, `README.md`, `SOURCES.md`, `STRANGER-RUN.md`, `roadmap.md`, `fairrate/*.py`, `tests/test_fairrate.py`, `evals/` (the JSON results, `controlled-failure-CF1.md`, `CF1-run/`, `user-test-P150/`, the clean-clone script and log), `data/RATE-SOURCES.md`, `data/rate_table.csv`.

**Don't open:** `FRICTIONAL-NOTES.md` (it holds the author's predictions about this review, and your review has to be independent of them), `.env`, `runs/`.

**Not written yet, don't report as missing:** `packet/audit-note.md` (this review goes into it) and `packet/transfer-reflection.md`.

**Find the most important real problems**, for example:
- a claim in the docs that the code or the records don't support, or a file:line citation that points at the wrong code;
- a requirement in the assignment or lesson 15 that the packet doesn't meet;
- a bug in the code, especially in the gates and fingerprints, masking, the price calculator, the budgets, the permission policy, or the run records;
- anything that could mislead a person about their bill or their money.

**For each finding give:** a number; a one-line title; severity (high, medium or low); the exact location (file:line); the evidence, quoted; why it matters; what would fix it or settle it; and CONFIRMED (you read the evidence) or SUSPECTED (you couldn't verify it by reading).

Then list what you could not check from reading alone.

No praise and no summary of what's good. Don't pad: if you find 4 real problems, report 4. At most 12.
