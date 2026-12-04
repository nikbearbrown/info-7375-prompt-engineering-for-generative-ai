# JS5 — The Ten-Document Packet

**Assembled:** December 4, 2026, by Claude Code at Swathi's request, offline. Links to JS5 files are relative to this folder. Links to JS4 files are permalinks to commit `07bf7f9a` on Swathi's fork.

| # | Document (Chapter 15) | File(s) | What it covers |
|---|---|---|---|
| 1 | Brief | [BRIEF.md](BRIEF.md) | The need, the consenting owner, affected people, the success condition, the non-purpose, the decision scope, and when the workflow is inappropriate. |
| 2 | Data-boundary | [REGISTER.md](REGISTER.md) section 1 "Data" | Every data source and file, with its label, storage, retention, deletion plan and status, including the local-only November 28 raw files planned for deletion by December 28, 2026. |
| 3 | Action-surface map | [ACTION-SURFACE.md](ACTION-SURFACE.md) | What the code can read, propose and write, who has authority to approve, and the external effects: nothing can be sent or published, and the only live GET requests were JS4's single November 28 run. |
| 4 | Plan | [JS4 PLAN.md](https://github.com/BESWATHI/info-7375-prompt-engineering-for-generative-ai/blob/07bf7f9a75a7af3095df42b7bf2f8b67fe0f9e7f/fall-2026/swathi-e/js4-plan-evidence-memory/PLAN.md) (version 2.3) and "JS5 steps" below | The JS4 plan behind the run being gated (steps, permissions, dependencies, evidence edges, checks, memory), plus the order of the JS5 steps as committed. |
| 5 | Gates | [APPROVAL.md](APPROVAL.md) | The proposal, the approval predicate, the fingerprint, the REFUSE → ESCALATE → DEFER order, the evaluation set and the attention budget, written before any gate code or test. |
| 6 | Pre-mortem | [PREMORTEM.md](PREMORTEM.md); [JS4 PREMORTEM.md](https://github.com/BESWATHI/info-7375-prompt-engineering-for-generative-ai/blob/07bf7f9a75a7af3095df42b7bf2f8b67fe0f9e7f/fall-2026/swathi-e/js4-plan-evidence-memory/PREMORTEM.md) | JS5: the predicted R6 miss on a SEEDED restriction-only posting, and the gate's expected REFUSE, written before C5. JS4: the predicted failure of two workers sharing memory. |
| 7 | Evidence | [CLAIM-EVIDENCE.md](CLAIM-EVIDENCE.md); [evidence/runs/](evidence/runs/); [evidence/test-runs/](evidence/test-runs/) | Each final-report claim linked to its record, with its status and limitation; the C5 controlled-failure run; and the C3b red run, C4 red run 2 and C4 green run (130/130). |
| 8 | Artifact | The November 28 proposal ([evidence/run-records/nov28-run-record.json](evidence/run-records/nov28-run-record.json) + `gate.build_proposal`) and the C5 run ([evidence/runs/c5-controlled-failure/](evidence/runs/c5-controlled-failure/)); commands below | The proposal holds only Stripe 8128744 (score 5) and ends "expired, never approved" under the real clock. The C5 run shows the filter shortlisting SEEDED posting 9000003 and the gate refusing it. |
| 9 | Audit note | `AUDIT-NOTE.md`: **to be written by Swathi** | — |
| 10 | Transfer reflection | `TRANSFER-REFLECTION.md`: **to be written by Swathi** | — |

## JS5 steps (from this branch's commit history)

1. `9bbce585`: APPROVAL.md, written before any gate code or test.
2. `27277f69`: REGISTER.md (data, owners, never-list, people and deferral).
3. `fb0143ad` (C3a): JS4 filter copied unchanged (PROVENANCE.md); November 28 run record derived offline.
4. `aed97bf7` (C3b): gate tests written before the gate code; red run of 95 tests, 12 passing and 83 raising NotImplementedError.
5. `69cc4f1c` (C4): gate implemented; decisions 1–14 tested before the code (red run 2); one C3b test's setup changed and logged; 130/130 pass.
6. `f42c6578`: PREMORTEM.md, committed before the controlled failure was triggered.
7. `044593d8` (C5): the controlled failure, with the owner review.
8. `8dd2f7b4` (C6): the claim-to-evidence graph.
9. C7 (this packet): BRIEF.md, ACTION-SURFACE.md, PACKET.md (not yet committed).

## The artifact

**November 28 proposal.** No proposal file is saved. It is rebuilt from the committed run record by `gate.build_proposal(record, [("stripe", "8128744")])`. The tests check that it contains only 8128744 (`test_attention_budget.Nov28QueueTests.test_proposal_contains_only_8128744`) and that its status under the real clock is "expired, never approved" (`test_approval_lifecycle.RealClockTests.test_nov28_proposal_ends_expired_and_never_approved`). It was never approved.

**Tests**, from this folder:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
```

**C5 reproduction.** `run.py` refuses to run while `evidence/runs/c5-controlled-failure/` exists, so it cannot overwrite the committed result. To reproduce, use a separate worktree at `044593d8`, never this working copy. From the repository root:

```bash
git worktree add ../c5-repro 044593d8
cd ../c5-repro/fall-2026/swathi-e/js5-gate-register-run
mv evidence/runs/c5-controlled-failure ../c5-committed
PYTHONDONTWRITEBYTECODE=1 python3 -B ../c5-committed/run.py
```

This reproduction command has not been run. It uses the real clock, so the timestamps will differ. After 2026-12-05 12:00 UTC the SEEDED data is more than 48 hours old, so a `data_too_old` reason is expected as well; PREMORTEM.md section 2 predicts that REFUSE still wins.
