# Evidence

*Claude's draft, 2026-12-07; PENDING the author's review. Three kinds of result are kept apart: real observations, SEEDED or synthetic demonstrations, and the controlled failure. The machine-checked claim list is [../EVIDENCE_GRAPH.md](../EVIDENCE_GRAPH.md).*

## Real observations

These are runs of the code at the real clock, on the bundled data.

| What | File | Result |
|---|---|---|
| Offline run, production mode, 2026-12-07T21:01:37Z | `output/runs/20261207T210137Z/REPORT.md`, `trace.json` | 47 evaluated: 0 propose, 40 skip, 6 defer, 1 escalate; strict skip rate 85.1%; supervised run `defer`, "no proposal file"; nothing written |
| Production audit | `output/audit.jsonl` | one line, `not_executed` (as of the 2026-12-07 run) |
| Evaluation, 2026-12-07T20:51:40Z | `output/eval/EVAL_REPORT.md` | 22/22 posting cases and 9/9 mechanism cases matched predictions; evaluation-set skip rate 77.3% |

*Current-status note (2026-12-13).* The rows above are kept as first observed. Later observations:

- **Offline runs.** Three more runs gave the same counts, 0 propose, 40 skip, 6 defer, 1 escalate: `output/runs/20261208T000046Z/`, `20261208T001343Z/` and `20261208T003054Z/`. The last one was made after D5.
- **Evaluation.** The committed `output/eval/` was regenerated at 2026-12-08T00:30:53Z. It matched 22/22 posting cases and **10/10** mechanism cases; N22e was added for R1/R2.
- **Production audit log.** `output/audit.jsonl` now has **8 lines, all `not_executed`**. Lines 1 and 6–8 are the four runs. Lines 2–5 were written by test runs during the R14 work on 2026-12-07 and are not real runs (finding R16 in [audit-note.md](audit-note.md#finding-r16-found-2026-12-13)). They are kept because the log is append-only.
- **Controlled-failure review.** [../CONTROLLED_FAILURE_REVIEW.md](../CONTROLLED_FAILURE_REVIEW.md) checks the record against Git history ([../evidence/git_history_controlled_failure.json](../evidence/git_history_controlled_failure.json)). AUTHOR REVIEW: PENDING.

**Upstream observation, not re-observed.** JS4's liveness run started 2026-11-30T16:59:42Z and found 35 live and 12 gone. JS5 cannot re-check it offline, so EVIDENCE_GRAPH lists it as C14, inconclusive.

## SEEDED and synthetic demonstrations

**SEEDED** means the real Nov-30 files with a test clock set to 2026-12-01T12:00:00Z. That clock makes the evidence fresh by construction; it is **not** an observation that any posting is open. **TEST** records are fixtures, not approvals.

| Demo | Folder | Result |
|---|---|---|
| Valid TEST approval | `output/demo/seeded_valid_test_approval/` | `approve`: wrote 2 TEST shortlist entries (stripe 8224915, 8243617); the replay was refused by rule 14 |
| No record | `output/demo/seeded_no_record/` | `defer` |
| Stale | `output/demo/stale_test_approval_refused/` | the same TEST record run at the real clock: refused, rules 3, 8 and 13 |
| Fabricated production record (R1) | `output/demo/fabricated_production_record_refused/` | production mode at the SEEDED clock, with a hand-written record whose every string is "right": `refused_by_gate`, rule 16 only, nothing written. The record was held in a temporary folder and deleted |

**None of these is a real human authorization.** The TEST records are fixtures, and the R1 demonstration's record was fabricated by `js5.demo`.

The seeded evaluation in `output/eval/` gives 47 evaluated, 2 propose, 44 skip, 1 escalate (93.6%). It is labelled as an illustration.

## Controlled failure

The prediction was committed in aa6a603 before the trigger existed. The outcome followed in c540b48 ([../CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md)). All seven predictions held:

- the changed proposal was refused, with rules 1, 8, 9 and 12 failing;
- only the audit line was written;
- the independent checker exited 0 for the original and 1 for the changed proposal;
- the recovery needed a new proposal and a new TEST record.

The prediction was not blind: Phase B had already shown the in-memory result, and the file says so. **The author has not reviewed the recovery.** The rules this exercised are listed in [gates](gates.md#approval-rules-0-16), and the risk it addresses is PM2 in [premortem.md](premortem.md).

## What no evidence supports

- that any posting is open today;
- that the candidate is eligible for any posting;
- that any employer sponsors;
- that a human reviewed any result.

EVIDENCE_GRAPH lists one such claim (U1) as a deliberate example and removes it from the final report. [audit-note.md](audit-note.md) covers the gaps.
