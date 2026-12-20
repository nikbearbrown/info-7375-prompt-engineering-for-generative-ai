# plan

*Index page compiled by Claude on 2026-12-13 from the documents it links.*

**The run's plan is JS4's, and its authorship is stated as it is.** The step order (collect, diff against memory, two
workers, liveness, checks, versioned memory write), budgets and stop conditions are in
[JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md "expects: Claude drafted it on 2026-12-06 at Siddi's choice"):
Claude drafted it and Siddi edited and approved it, which JS4's grading marked down. JS5 ran that pipeline unchanged
except where Siddi approved a change.

**What JS5 decided before anything ran (Siddi's own words):**
- the gate, before any gate code existed: [APPROVAL.md](../APPROVAL.md "expects: before any gate code existed");
- the failure to expect and the check that should catch it, before the supervised run:
  [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md "expects: ## Prediction (written before the run)").

**Changes Siddi approved during the day,** each before the run or rerun it affected:
- the S4 crash fix: [s4-fallback.diff](../evidence/crash-fix/s4-fallback.diff "expects: def posting(k):");
- the gate fix and the never-overwrite rule: [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md "expects: ## Siddi's recovery decisions, verbatim (07:53 ET)");
- the independent check fix: [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md "expects: ## Siddi's decision on the false alarm, verbatim");
- filter v1.2: [config/filter.v1.2.json](../config/filter.v1.2.json "expects: decided by Siddi 2026-12-13").

The plan invokes the gates: [gates.md](gates.md "expects: # gates").
