# 04 · Plan

## My plan (written by me)
*Label added by Claude Code: written on 2026-12-14 at about 04:05 IST, **after** all the runs, in answer to a self-audit. It describes the order I followed. My rules written **before** the gate were [APPROVAL.md](../APPROVAL.md), which says: "This file is committed before any gate code exists".*

*In 5–7 short steps, in your own words: the order you decided the work must follow and why. For example, what had to be written or frozen before what was built or run.*

**My plan:**
1. Label the 20 job postings and freeze my answers before seeing the agent's decisions.
2. Write my approval rules before building the gate so the agent follows my rules.
3. Write my expected gate answers before Claude builds the tests and code.
4. Run the tests and evaluation to check whether the agent follows my expectations.
5. Check the approval results and complete the data register.
6. Predict a failure before triggering it, then check the failure and recovery results.
7. Review the weaknesses and make my final decision based on the evidence.

I chose this order because I wanted to make my own decisions before seeing the agent's results and avoid changing my expectations afterwards.

## Facts and links (by Claude Code)
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

- **This assignment's plan is my approval rules,** written before the gate existed: [APPROVAL.md](../APPROVAL.md), which says: "This file is committed before any gate code exists".
- **The order the work followed** (each step committed before the next; see `git log`):
  1. my blind labels;
  2. APPROVAL.md;
  3. my expected gate answers;
  4. tests;
  5. code;
  6. my runs;
  7. my failure prediction;
  8. the trigger.

  My expected answers are in [eval/gate_scenarios.md](../eval/gate_scenarios.md), which says: "written BEFORE any gate code or test exists".
- **The plan underneath, from JS4:** [the JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md), which says: "Job-Search Agent 4".
  - **Note: that plan was written by Claude Code,** as [the JS4 README](../../js4-plan-evidence-memory/README.md) states. It says: "PLAN.md §1–11, PREMORTEM.md and the 2026-11-27 write-ups were written by Claude Code".
- **This assignment's order is different:** my decisions came first.
