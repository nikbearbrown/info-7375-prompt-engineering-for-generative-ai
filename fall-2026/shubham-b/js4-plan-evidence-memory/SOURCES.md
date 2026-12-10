# Sources

## Job-Search Agent 4 — the plan, the evidence, and the memory

**Started from:** my own Job-Search Agent 3 (this repository). I did
not use the Reallocation Engine or Lectern code.

### External sources (JS4)

| Source | Used for |
|---|---|
| [JS4 assignment](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/assignments/assignment-js4-the-plan-the-evidence-and-the-memory.md), the course AI policy, and the course case-exam pages for Chapters 10–12 (hidden dependency; retries and idempotency; check-then-act race) | The requirements, and the three failure shapes the plan guards against |
| Greenhouse Job Board API (`/v1/boards/<token>/jobs?content=true&pay_transparency=true`, `/jobs/<id>`) and Ashby posting API (`/posting-api/job-board/<token>?includeCompensation=true`) | The live lists, per-job lookups and structured pay. Query parameters confirmed by the probe of 2026-11-30, not from documentation |
| Claude Code 2.1.330 (`claude` CLI), model `claude-sonnet-5-5` | The day-run summary (O2), one call per run |
| Python standard library (`os.link` for the atomic write, `graphlib` for the plan order); the JS1–JS3 toolchain | No new dependency |

### What I wrote (JS4)

* Draft Plan: I drafted the v0.1plan, fresh session of claude was asked to review it and give crictics.I verified the C1 counterexample, and understood the critics. Based on it I revised the plan to v0.2.
* C1 verification (`PLAN.md` §4): Personally checked the November 9 and November 11 Stripe snapshots using `jq`, `comm`, and `wc -l`. Confirmed the 18 dropped IDs and verified the counterexample underlying the plan review.
* Budget decision (`PLAN.md` §6): Decided to keep `max_per_job_checks=15` unchanged for future runs despite the remaining Greenhouse backlog.
* Premortem review (`PREMORTEM.md`): Reviewed the saved premortem output and its limitations, distinguishing Claude's seeded replay on a copy of memory from the live runs.
* README sign-off and driver's seat: Wrote the JS4 sign-off and driver's-seat sections, identifying the checks I personally performed, the limitations I could not verify, and why evidence and independence decisions remain my responsibility.
* Frictional (`FRICTIONAL.md`): Wrote the JS4 reflection entries documenting my verification, decisions, corrections to earlier wording, accepted or rejected claims, and unresolved limitations.

### What Claude contributed (JS4)

- **The review of PLAN.md v0.1** was done by a separate, fresh Claude agent (read-only); Claude
  then checked the v0.1 plan and gave critics for me to review and if needed do change.
- **Code** in `src/job_search_agent/js4/` (memory store, plan checker, standard-library checks,
  watcher, orchestrator, report, CLI), the seeded injection fixture, and reviewed the `tests/js4/`. A separate
  Claude agent fixed lint and types without changing behaviour.
- **Runs:** the seed, day 1, the planted error, the premortem trigger, day 2 (live, 2026-11-30
  21:33 UTC) (three `claude` calls so far, $0.038: $0.024 + $0.014 for the day-2 summary), and the analysis in `docs/js4/*`.
- **Claude did not draft or adopt the plan, decide which checks count as
independent, or write the sign-off, the driver's seat or Frictional.**
