# FRICTIONAL: README Checker final project

> **Entries: [Lavanya R writes].** The facts table below was compiled by Claude from commits and saved files on
> 2026-12-20 so entries can cite them; it is not an account of experience. Label any entry written after the
> fact as retrospective, with the date it was written.

## Facts to cite (dates, commits, evidence)

| Date | What happened | Evidence |
|---|---|---|
| 2026-12-13 | Project chosen: README Checker, narrowed | — |
| 2026-12-14 | Verdict rules and premortem drafted in four rounds after gap checks | [draft 1](notes/2026-12-14-rules-and-premortem-draft1.md) → [draft 4](notes/2026-12-14-rules-draft4.md) |
| 2026-12-15 | 13 test cases and two decisions; tests failing before code | `1189501e`; [failing output](evidence/test-runs/2026-12-15-all-tests-before-code.txt) |
| 2026-12-15 | Container choice A (one per README run, not per step: a change from the pitch) | [decision](notes/2026-12-15-container-decision.md) |
| 2026-12-15 | Loop and gate rules; first gated run approved in the terminal | `42fdc41e`; [transcript](evidence/gate/2026-12-15-smoke-decide-terminal.txt) |
| 2026-12-15 | Fixture table and answer key; batch-gate rule change | [fixture plan](notes/2026-12-15-fixture-plan-v1.md) |
| 2026-12-16 | pip in the container prints a root-user `WARNING`, so rows 3 and 13 could not be "pass" | [pip output](evidence/test-runs/2026-12-16-pip-output-index-up-plain-install.txt); `318041a2` |
| 2026-12-19 | Answer key changes (row 17 → incorrect config path; rows 3/13 → warning); held-out sealed | [decisions](notes/2026-12-19-answer-key-decisions.md); `f272798e` |
| 2026-12-19 | First dev gate refused: prerequisite lines listed as steps; prompt tuned | [refused](out/dev-2026-12-19/REFUSED.md); [tuning 1](evidence/tuning/2026-12-19-extract-prompt-prerequisites.md) |
| 2026-12-19 | First approved dev run: d04 and d05 missed; Claude called the outage blocked; network check found nothing | `out/dev-2026-12-19-b/`; [controlled failure](evidence/controlled-failure/README.md) |
| 2026-12-19 | Seeded replay before/after recovery; 5 real judgments; file-list fix | [tuning 2](evidence/tuning/2026-12-19-judge-file-list-and-signals.md); [decisions](notes/2026-12-19-recovery-and-d04-decisions.md) |
| 2026-12-20 | Tuning frozen; dev rerun 3 of 3; held-out once 5 of 5; baseline also 5 of 5 on held-out | [results](eval/RESULTS.md); [freeze](notes/2026-12-20-path-rule-freeze-audit-predictions.md) |

## Entries

Use the course prompts (date and work; tried/expected; what happened; what I did; what Claude contributed;
what I understand now / still do not; evidence and next step). Aim for 5–7 short entries covering:

1. **[Lavanya R writes]** Writing the verdict rules: what the gap checks made you change (fail vs blocked, "confirmed").
2. **[Lavanya R writes]** The pip root-user WARNING and your rows 3/13 decision.
3. **[Lavanya R writes]** Refusing the first gate screen.
4. **[Lavanya R writes]** The premortem not happening for real, and choosing the seeded replay.
5. **[Lavanya R writes]** The baseline also scoring 5 of 5 on held-out: what it means for your claims.
6. **[Lavanya R writes]** What you accepted, modified, or rejected from Claude (e.g. accepted: test code from your cases; modified: ...; rejected: ...).
7. **[Lavanya R writes]** Unresolved: what you still do not know.
