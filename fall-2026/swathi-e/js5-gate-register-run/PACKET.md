# JS5 — The Ten-Document Packet

**Assembled:** December 4, 2026, by Claude Code at Swathi's request, offline; updated December 5, 2026 after the independent review, the C9/C9b corrections and the audit note. Links to JS5 files are relative to this folder. Links to JS4 files are permalinks to commit `07bf7f9a` on Swathi's fork.

| # | Document (Chapter 15) | File(s) | What it covers |
|---|---|---|---|
| 1 | Brief | [BRIEF.md](BRIEF.md) | The need, the consenting owner, affected people, the success condition, the non-purpose, the decision scope, and when the workflow is inappropriate. |
| 2 | Data-boundary | [REGISTER.md](REGISTER.md) section 1 "Data" | Every data source and file, with its label, storage, retention, deletion plan and status, including the local-only November 28 raw files planned for deletion by December 28, 2026. Dated corrections (Dec 5, 2026) at the end. |
| 3 | Action-surface map | [ACTION-SURFACE.md](ACTION-SURFACE.md) | What the code can read, propose and write, who has authority to approve, and the external effects: nothing can be sent or published, and the only live GET requests were JS4's single November 28 run. Inspected at `8dd2f7b4`, before the C9/C9b gate changes. |
| 4 | Plan | [JS4 PLAN.md](https://github.com/BESWATHI/info-7375-prompt-engineering-for-generative-ai/blob/07bf7f9a75a7af3095df42b7bf2f8b67fe0f9e7f/fall-2026/swathi-e/js4-plan-evidence-memory/PLAN.md) (version 2.3) and "JS5 steps" below | The JS4 plan behind the run being gated (steps, permissions, dependencies, evidence edges, checks, memory), plus the order of the JS5 steps as committed. |
| 5 | Gates | [APPROVAL.md](APPROVAL.md) | The proposal, the approval predicate, the fingerprint, the REFUSE → ESCALATE → DEFER order, the evaluation set and the attention budget, written before any gate code or test. |
| 6 | Pre-mortem | [PREMORTEM.md](PREMORTEM.md); [JS4 PREMORTEM.md](https://github.com/BESWATHI/info-7375-prompt-engineering-for-generative-ai/blob/07bf7f9a75a7af3095df42b7bf2f8b67fe0f9e7f/fall-2026/swathi-e/js4-plan-evidence-memory/PREMORTEM.md) | JS5: the predicted R6 miss on a SEEDED restriction-only posting, and the gate's expected REFUSE, written before C5. JS4: the predicted failure of two workers sharing memory. |
| 7 | Evidence | [CLAIM-EVIDENCE.md](CLAIM-EVIDENCE.md); [evidence/runs/c5-controlled-failure/](evidence/runs/c5-controlled-failure/); [evidence/runs/c7-gate-demonstration/](evidence/runs/c7-gate-demonstration/); [evidence/test-runs/](evidence/test-runs/): [C3b-red-run.txt](evidence/test-runs/C3b-red-run.txt), [C4-red-run-2.txt](evidence/test-runs/C4-red-run-2.txt), [C4-green-run.txt](evidence/test-runs/C4-green-run.txt), [C9-red-run.txt](evidence/test-runs/C9-red-run.txt), [C9-green-run.txt](evidence/test-runs/C9-green-run.txt), [C9b-red-run.txt](evidence/test-runs/C9b-red-run.txt), [C9b-green-run.txt](evidence/test-runs/C9b-green-run.txt) | Each final-report claim linked to its record, with its status and limitation (built December 3, before the review); the C5 controlled-failure run; the C7b gate demonstration (positive control, F1, F2, real-clock deferral); and the test runs: C3b red (95), C4 red run 2, C4 green (130/130), C9 red and green (140), C9b red and green (144/144). |
| 8 | Artifact | The November 28 proposal ([evidence/runs/c7-gate-demonstration/proposal.json](evidence/runs/c7-gate-demonstration/proposal.json), built from [evidence/run-records/nov28-run-record.json](evidence/run-records/nov28-run-record.json) by `gate.build_proposal`) and the C5 run ([evidence/runs/c5-controlled-failure/](evidence/runs/c5-controlled-failure/)); commands below | The proposal holds only Stripe 8128744 (score 5). It was approved only under the labelled simulated clock (not a real approval) and is deferred under the real clock because its data is more than 48 hours old. The C5 run shows the filter shortlisting SEEDED posting 9000003 and the gate refusing it. |
| 9 | Audit note | [AUDIT-NOTE.md](AUDIT-NOTE.md); [evidence/review/REVIEW-2026-12-04.md](evidence/review/REVIEW-2026-12-04.md) | Part 1: Swathi's predictions, committed before the review. The independent review (fresh Claude Code session, December 4, 2026, 10 findings). Part 2: her judgment of each finding and predictions vs findings. Part 3: corrections, unresolved findings and the Gap Account. |
| 10 | Transfer reflection | [TRANSFER-REFLECTION.md](TRANSFER-REFLECTION.md) | The decision (NARROW) with its reasons, one task to hand to an agent more readily, one to keep practising, and what carries into another project. |

## JS5 steps (from this branch's commit history)

1. `9bbce585`: APPROVAL.md, written before any gate code or test.
2. `27277f69`: REGISTER.md (data, owners, never-list, people and deferral).
3. `fb0143ad` (C3a): JS4 filter copied unchanged (PROVENANCE.md); November 28 run record derived offline.
4. `aed97bf7` (C3b): gate tests written before the gate code; red run of 95 tests, 12 passing and 83 raising NotImplementedError.
5. `69cc4f1c` (C4): gate implemented; decisions 1–14 tested before the code (red run 2); one C3b test's setup changed and logged; 130/130 pass.
6. `f42c6578`: PREMORTEM.md, committed before the controlled failure was triggered.
7. `044593d8` (C5): the controlled failure, with the owner review.
8. `8dd2f7b4` (C6): the claim-to-evidence graph.
9. `85da9f84` (C7): BRIEF.md, ACTION-SURFACE.md and this packet index.
10. `72f6000a` (C7b): the gate demonstration.
11. `f4f27bfd`: AUDIT-NOTE.md Part 1, predictions before the independent review.
12. `c59b1b64`: the independent review.
13. `bb8fd7c8`: AUDIT-NOTE.md Part 2, judgments on the findings, before fixes.
14. `4269d560` (C9 red) and `9886fccb` (C9 green): review finding 1, proposal sources and K2/K3 bound to the run record in `decide` and `approve`.
15. `173c22f0` (C9b red) and `dc30f6a6` (C9b green): missing sources refused; `check_use` and `proposal_status` require the run record; 144/144 pass.
16. `a7c1d1e1` and `fa1046d8` (C10): REGISTER.md corrections after review findings 5 and 7.
17. `f00d7b30`: AUDIT-NOTE.md Part 3 and TRANSFER-REFLECTION.md.

## The artifact

**November 28 proposal.** Saved by the C7b demonstration as `evidence/runs/c7-gate-demonstration/proposal.json` (fingerprint `461b4fe3…`), built from the committed run record by `gate.build_proposal(record, [("stripe", "8128744")])`. The tests check that it contains only 8128744 (`test_attention_budget.Nov28QueueTests.test_proposal_contains_only_8128744`) and that its status under the real clock is "expired, never approved" (`test_approval_lifecycle.RealClockTests.test_nov28_proposal_ends_expired_and_never_approved`). C7b approved it only under the labelled simulated clock; that approval cannot authorize real use (F2), and it was never approved under the real clock.

**Tests**, from this folder:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
```

**C5 reproduction.** `run.py` refuses to run while `evidence/runs/c5-controlled-failure/` exists, so it cannot overwrite the committed result. To reproduce, use a separate worktree at `044593d8`, never this working copy (the current gate requires a run record in `proposal_status`, which this script does not pass). From the repository root:

```bash
git worktree add ../c5-repro 044593d8
cd ../c5-repro/fall-2026/swathi-e/js5-gate-register-run
mv evidence/runs/c5-controlled-failure ../c5-committed
PYTHONDONTWRITEBYTECODE=1 python3 -B ../c5-committed/run.py
```

This reproduction command has not been run. It uses the real clock, so the timestamps will differ. Since 2026-12-05 12:00 UTC the SEEDED data has been more than 48 hours old, so a `data_too_old` reason is expected as well; PREMORTEM.md section 2 predicts that REFUSE still wins.
