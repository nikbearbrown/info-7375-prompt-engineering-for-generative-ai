# Development A vs C verification, 2026-12-20 UTC

**Who did what.** Aditya ran `python3 -m productlens.evaluation ab --split development`. He confirmed live mode and approved the batch of six Gate 1 research plans. Claude Code then inspected the results read-only and wrote this summary. No prompt, code, corpus, split, contract, prediction or threshold was changed.

**Blind-safe.** Aditya will blind-grade these briefs (`blind` reads every `ab-*-live.json`, so the development briefs are included). This summary therefore gives figures for each approach only in aggregate. It names no scenario for any C-specific finding and does not describe any brief's content. The raw files below do show which brief is which. **Aditya should not open `evidence/ab-development/`, `eval/results/ab-development-live.json` or `runs/` until grading is finished.** Details that need the A/C mapping will be added after `score`.

## Raw evidence (preserved verbatim, in `ab-development/` with `SHA256SUMS`)

| File | SHA-256 |
|---|---|
| `eval/results/ab-development-live.json` | `8508169204441ecfa44ff02164f1d0ad540834c081a04b059424bdceef6b48f8` |
| `eval/results/gate1-batch-development-live.txt` (the six plans Aditya approved) | `9fd1a91f5c12d4489a024d2dc976a60da4aaf3493eb8c7d3fda9d09580e5101a`, matching the hash Aditya reported |
| `eval/ledger.json` after this run | `3b01ea961525b556d3bdf474704acfa97c641f43501482f2edee487801166222` |
| `runs-c/<run_id>/` (events, state, gate1.txt, gate2.txt for the six C runs) | listed in `ab-development/SHA256SUMS` (27 files, all OK) |

The `eval/` originals were hashed before they were read, and the hashes still matched after the copies were made.

## Approval evidence

- **Bound to the plans.** All six C runs record a Gate 1 `approve` with `via: batch`. Each record's `reason` names the batch file and the hash `9fd1a91f…`. Each record's `seen_hash` appears in that run's own `gate1.txt`, and all six `gate1.txt` files appear word for word in the batch file. The approval is therefore bound to the plans that were shown.
- **Record timestamps are processing times.** The tool writes each run's record just before that run resumes, so the six timestamps run from 05:00:50 to 05:10:56 UTC. They show when each run was processed, not six separate decisions.
- **Approval timing.** The batch file was written at 05:00:43 UTC, and the first approval was recorded at 05:00:50 UTC, 7 seconds later. This is reported as logged, without interpretation; the audit may raise it.
- **No Gate 2 decision.** None was made. Under the `ab` design, C runs stop at Gate 2 and are measured there.

## 1. Completion status (12 runs)

| Approach | Runs | Outcome |
|---|---|---|
| A (single call, baseline) | 6 | 6 completed, 0 errors, 6/6 schema-valid |
| C (full workflow) | 6 | **5 reached Gate 2** (`paused_gate2`). **1 stopped as `partial`** with "1 unresolved critical issue(s) after the revision limit". All 6 produced three sections |

## 2. Calls, time and cost

| | A | C | Total |
|---|---|---|---|
| Model calls | 6 | 57 (9 to 11 per run; limit 12) | **63** |
| Time | 174.5 s of call latency (22.8 to 33.1 s per run) | 691.2 s active (86 to 162 s per run; limit 600 s per run) | 875 s wall clock from confirmation (05:00:42) to results (05:15:17), Gate 1 review included |
| Reported cost | $0.023413 ($0.0030 to $0.0044 per run) | $0.127088 ($0.0161 to $0.0290 per run; limit $1) | **$0.150501** |

C used about 9.5× the calls and 5.4× the cost of A. That fits the plan's own note that C gets more computation, so the comparison cannot isolate which component helps. No run came near its budget, and none recorded an overrun.

## 3. Deterministic evidence validation

- **C (labels as Gate 2 would show them).** Across the 6 runs, 87 claims were drafted and 56 were proposed as `supported`. Code kept **53 supported** and downgraded 3.
  - 0 downgrades for a quote not in its source.
  - 0 for an unknown source.
  - 3 for a number not in the quote, all in one run:
    - **2 were false downgrades.** The claim text named a standard by its document number, and the number check read the digits as statistics. The quote itself was accurate. This is a limitation of the check, recorded below. It fails safe: the claim becomes a hypothesis and is never wrongly marked supported.
    - **1 was conservative but correct by the rule.** The claim text mentions a second figure while saying it does not rely on it, and that figure is not in the quote.
  - So no fabricated quotation reached a C brief: every claim labelled supported passed the quote check.
- **A (the measurement is held back until after grading).** All 6 A outputs were schema-valid. The same code checks were run on them for measurement, and A's own labels are kept for grading. Those results are exactly what Aditya will grade as "unsupported presented as supported". Reporting them now would prime his grading, so they will be reported after `score`.

## 4. Evaluator findings, revisions, unresolved issues (C only; A has no evaluator)

- **First evaluation (6 runs):** 30 issues: 3 critical, 17 major, 10 minor.
- **Revisions:** 9 sections revised in all, at most one per section. Every run revised at least its risk section.
- **Final evaluation:** 27 issues: **1 critical**, 19 major, 7 minor.
  - By kind: vague_experiment 14, other 6, unsupported_meaning 4, caveat_ignored 2, contradiction 1.
- **The 3 first-round critical issues**, all in one run, were resolved by its revisions.
- **The 1 unresolved critical issue** was first raised in the *second* evaluation, after that run's one allowed revision. It flagged a risk mitigation that recommends the very change two of the run's own experiments are meant to test first. The code allows no second revision, so the run stopped as `partial` and did not reach Gate 2. This is the stop rule working as designed ("not done because the model said so"). The contradiction was read and is about the content, not caused by duplicate ids.
- **Major issues rose between rounds** (17 → 19). Revisions fixed some issues and the second pass raised new ones. This matches the evaluator variability already recorded in the F9 and F3 runs.

## 5. Failed, incomplete or budget-exhausted runs

- **Failed:** 0. Every A call parsed and every C run finished in a recorded state.
- **Incomplete:** 1 C run, `partial`, as described in section 4. By design it is not approvable. Its sections are still in the results, and `blind` will include them as written.
- **Budget-exhausted:** 0. The most any run used was 11 of 12 calls, 162 of 600 s and $0.029 of $1.
- **Interrupted:** 0.

## 6. Blocking implementation problems?

**None found.** Two non-blocking limitations showed up. Neither is fixed, per Aditya's instruction (no changes unless blocking):

1. **Document numbers read as statistics.** The number check reads digits in a document identifier, such as a standard's number, as figures that must appear in the quote. It downgraded 2 accurate claims. It never lets an unsupported claim through. **Effect on the evaluation:** it slightly lowers C's count of supported claims, which works *against* C on the "useful supported findings" threshold. A's labels in grading are its own, so A is not affected.
2. **Claim ids reused across sections.** Already known, from the F3 run. Here it happened in 3 of 6 C runs: the risk or customer section reused ids such as C1–C5. Labels are still correct, because checks run on each claim object. But an evaluator issue that names one of those ids is ambiguous, and so is any revision that targets it.

Neither problem causes a wrong label, a fabricated quote, an unauthorised action, an invalid approval or a budget breach. Fixing either now would mean changing code after seeing development results and just before the held-out runs, and the instruction was not to.

## 7. Recorded spending so far

| | Reported cost |
|---|---|
| Evaluation ledger (cap $15): live suite $0.105729 + development A vs C $0.150501 | **$0.256231** |
| Controlled failures, outside the ledger (per-run budgets): F9 $0.01717, F3 $0.01647, interrupted F9 attempt $0.004597 plus one in-flight call of unknown cost | $0.038237 |
| Development checks by Claude Code, 2026-12-17 (`dev-2026-12-17-claude-checks.md`) | $0.014481 |
| **All recorded live spend** | **about $0.3089**, plus the one unknown in-flight call |

## What this does not show

- **Small sample.** Six development scenarios, one run per approach, one model (Haiku).
- **Not yet graded.** The useful-findings, unsupported-claim, actionability and coverage thresholds need Aditya's blind grading, and the held-out runs.
- **No Gate 2 approvals.** C briefs were measured at Gate 2, so "approved brief" thresholds are measured on briefs presented for approval, not approved ones.
