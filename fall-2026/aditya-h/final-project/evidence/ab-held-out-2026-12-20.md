# Held-out A vs C verification, 2026-12-20 UTC

**Who did what.** Aditya ran the freeze checks and then `python3 -m productlens.evaluation ab --split held_out` (S04, S06, S09, S10). He confirmed live mode and approved the batch of four Gate 1 plans. Claude Code inspected the results read-only, checked the freezes again, and wrote this summary. Nothing was changed or rerun.

**Blind-safe.** Figures are given only as totals per approach, with no scenario named for any C-specific finding and no brief content described. **Aditya should not open `evidence/ab-held-out/`, `eval/results/ab-held_out-live.json` or `runs/` until grading is finished.** Details that need the A/C mapping will be added after `score`.

## Raw evidence (preserved verbatim, in `ab-held-out/` with `SHA256SUMS`, 19 files, all OK)

| File | SHA-256 |
|---|---|
| `eval/results/ab-held_out-live.json` | `1b5fb732eae23b640c4e5c19f53444b24dd8ff2140e5c69f5054aeb753f4e76b` |
| `eval/results/gate1-batch-held_out-live.txt` | `3fde330c5f15025fe34857a62792d2e990813bbf3facd93d75cc79b73a036fa6`, matching the hash Aditya reported |
| `eval/ledger.json` after this run | `fa1d6319d6b0a761eb2278e1cebb0ec83599f124ae288598aebe40785c43b6a2` |
| `runs-c/<run_id>/` (events, state, gate files, `partial.md` where written) | in `SHA256SUMS` |

The originals were hashed before they were read and again after copying; the hashes were unchanged.

## Freezes re-verified (after the run, by Claude Code)

- **Prompts and configuration.** `shasum -a 256 -c eval/PROMPT-CONFIG-FREEZE.sha256` passes for all 25 files. Since tag `prompts-config-freeze-2026-12-20` (6cf9673), nothing has changed in `productlens/`, `tests/`, `tools/`, `corpus/`, `packet/`, `CONTRACT.md` or `eval/split.json`, either in commits or in the working tree.
- **Corpus.** `corpus/verify_corpus.py` reports 10 scenarios, 44 sources, 0 failures, and all 15 frozen files match `corpus/FREEZE.json`. That set covers the split, plan (thresholds), pre-mortem (predictions) and contract.
- **Earlier gate commits.** bc8232c (split), b18f001 (pre-mortem) and a484362 (signed contract) are still present. Tag `corpus-freeze-2026-12-19` still points to 2771a2d.
- **Tests.** All 67 pass.
- **Aditya's own check.** Aditya reports that he ran the freeze check and the corpus verifier before the run and both passed. That check is his, and it is not repeated here as Claude Code's.

## Approval evidence

- All four C runs record a Gate 1 `approve`, `via: batch`. Each record's reason names the batch file and hash `3fde330c…`.
- Each run's `seen_hash` appears in its own `gate1.txt`, and each `gate1.txt` appears word for word in the batch file.
- The batch file was written at 05:27:29 UTC and the first approval was recorded at 05:27:36 UTC, about 7 seconds later. This is reported as logged, as for the development batch.
- Per-run record times (05:27:36 to 05:33:22) are the times each run was processed.
- No Gate 2 decisions were made; by design, C runs are measured at Gate 2.

## Completion and budget

| Approach | Runs | Outcome |
|---|---|---|
| A | 4 | 4 completed, 0 errors, 4/4 schema-valid |
| C | 4 | **2 reached Gate 2**; **2 stopped `partial`** with "1 unresolved critical issue(s) after the revision limit" |

| | A | C | Total |
|---|---|---|---|
| Model calls | 4 | 36 (9 per run; limit 12) | **40** |
| Time | 113.3 s call latency (24.4 to 34.7 s per run) | 454.8 s active (89 to 135 s per run; limit 600 s) | 575 s wall clock, from confirmation (05:27:29) to results (05:37:04) |
| Reported cost | $0.015188 | $0.081706 ($0.0171 to $0.0221 per run; limit $1) | **$0.096894** |

**Budget compliance:** no run came near any limit, none recorded an overrun, and none ran out of budget. The ledger now stands at **$0.353124 of $15**: suite $0.105729, development A vs C $0.150501, held-out $0.096894.

## Evidence checks (C, in aggregate)

- **Claims:** 56 drafted, 41 proposed `supported`; code kept **37** and downgraded 4, all for `number_not_in_quote`. There were 0 quote-not-in-source and 0 unknown-source downgrades, so no fabricated quotation reached a C brief.
- **Correct downgrade:** 1 of the 4. The claim text added a figure that is not in its quote.
- **False downgrades:** 3 of the 4. In each, the claim text gave a **year** for context (for example "a 2016 survey"), and the number check read the year as a statistic that must appear in the quote. This is the same limitation the development run showed with document identifiers, now seen with years. It fails safe: the claim becomes a hypothesis and is never wrongly marked supported. It works against C on "useful supported findings".
- **A:** results of the same code checks on A are held back until after `score`, because they are what Aditya grades.

## Evaluator, revisions and unresolved issues (C)

- **First evaluation:** 22 issues, all non-critical: 0 critical, 15 major, 7 minor.
- **Revisions:** 4 sections revised, one per run, at most once each.
- **Final state:** 21 issues: **2 critical**, 14 major, 5 minor. By kind: vague_experiment 10, other 4, unsupported_meaning 3, overgeneralization 1, caveat_ignored 1, contradiction 1, schema 1.
- **Both critical issues appeared only after the single allowed revision:**
  - **The evaluator's critical issue.** In one run, the second evaluation found that an experiment's decision rule would let the team adopt a change with no evidence on whether it is safe.
  - **The code's critical issue.** In the other run, the revised section failed the code's schema check because an experiment threshold was not measurable. The code rejected the invalid revision, and the stored sections are schema-valid; I checked every stored section of all 20 briefs.
- **Outcome:** no further revision is allowed, so both runs stopped as `partial`. Neither reached Gate 2, and nothing was exported.

## Unexpected behaviour and limitations

1. **Partial runs: 3 of the 10 C runs** across both splits (1 development, 2 held-out). In all three, the blocking issue was **first raised after the one allowed revision**: twice by the evaluator, once by the code's schema check.
   - So the revision step can introduce or uncover a blocking problem that the run then has no chance to fix.
   - This is the revision limit Aditya set (one per section) doing what it was designed to do. The stop rule worked each time.
   - But it means C delivered a Gate-2-ready brief in 7 of 10 scenarios.
   - The pre-mortem did not specifically predict this failure mode; it is recorded here, not tuned away.
2. **Contextual numbers read as statistics.** Years and document identifiers in a claim's text are treated as figures that must appear in the quote. Across both splits, 5 accurate claims were downgraded this way: 2 for identifiers and 3 for years. This is recorded, not fixed.
3. **Claim ids reused across sections.** This happened in 1 of the 4 held-out C runs, and 4 of 10 overall.
4. **Evaluator variability.** Critical issues appeared in the second evaluation that the first did not raise.
5. **Fast batch approvals.** In both splits, the batch approval was recorded about 7 seconds after the batch file was written. This is reported as logged.
6. **Small sample.** There were 4 held-out scenarios, one run per approach, and one model. The held-out results describe these runs, not general performance.

## What happens next

- **Blind grading** covers all 20 briefs (10 A, 10 C), the partial ones included, graded as written. Nothing is excluded.
- **Thresholds** (`packet/plan.md` §10) are computed only after `score`, then reported unchanged.
