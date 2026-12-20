# Plan

**The watch.** The watch itself is JS4's plan:
[PLAN.md v2.2](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/blob/90b599126efe0d2053affdbce4ca7fc7d7c5bcc6/fall-2026/shreyash-y/js4-plan-evidence-memory/PLAN.md),
also in this folder as [`PLAN.md`](../PLAN.md). It covers:

- the steps and their dependencies (sections 3–4);
- the evidence on each edge (section 5);
- the stop conditions (section 6);
- the budgets and who can change them (section 7: 12 list requests, 25 lookups, 120 seconds to
  collect).

Day 4 ran under it unchanged. `python3 -m js4 check-plan` matched the approved sha256 of Appendix A
and of the budget table.

**What JS5 adds after the JS4 report.** Each step depends on the one before.

| Step | Depends on | Produces as evidence | Stops when |
|---|---|---|---|
| 1. `python3 -m js5 propose --run <run>` | `report.json`; a fresh GET of each kept posting's own page | the frozen proposal `gate/proposals/<fp>.json`, the review file, the queue with a reason for each posting not offered | an own page cannot be read (the posting is held) |
| 2. `python3 -m js5 decide --proposal <fp>` | a frozen, unexpired proposal; a person at a terminal | a record in `gate/decisions.jsonl` | no terminal; wrong name or fingerprint; the proposal expired |
| 3. `python3 -m js5 act --decision <id>` | a recorded yes; each own page asked again | tracker rows; `act` and `consume` records in `gate/audit.jsonl` | any of the 13 conditions in [APPROVAL.md section 4](../APPROVAL.md#4-the-approval-predicate-a2-a4) |
| 4. `python3 tools/check_single_use.py . <id>` | steps 1–3 | PASS or FAIL for each check | n/a: it only reads |

**Budgets.**

- At most 5 postings per proposal, Shreyash's 15-minute review (A6, an estimate nobody measured).
- 2 hours for a proposal to wait for a decision.
- 2 hours for a yes to be used.

**When to replan.**

- **A proposal expired.** Rebuild it from fresh pages. *This happened.* The 03:32 EST proposal expired
  at 05:32 EST unanswered and was rebuilt at 19:41 EST
  ([evidence](../evidence/js5/case14-real-expiry-2026-12-13.txt)). The plan's 2-hour window assumed
  Shreyash was available, and he was not.
- **A records problem or a serious violation.** The agent pauses and Shreyash reviews.
- **The register changed.** Every pending proposal must be rebuilt.
