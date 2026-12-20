# Held-out and no-answer evaluation, run once (Scout v1 and v2)

Date 2026-12-17. Evaluator commit f125edc (code clean at both runs). Prediction committed first: 4d719ec (evidence/scout/PREDICTION-heldout.md).
Sources: heldout_summary.json, noanswer_summary.json, success_rule.json, heldout_run_log.md in this folder. Every number below is copied from those files.

Revised 2026-12-17 after the independent audit (evidence/scout/audit/FINDINGS.md, findings #8 and #9). The revision adds the abstention breakdown, the conditions behind "zero policy violations" and qualified wording for one-query differences. No recorded metric was changed, and nothing was rerun.

## Held-out (18 queries)

| system | hits | hit rate | 95% Wilson | width | false-sufficient | abstentions | mean steps | policy violations |
|---|---|---|---|---|---|---|---|---|
| Scout v1 | 12/18 | 0.667 | [0.437, 0.837] | 0.400 | 6/18 = 0.333 | 0 | 3.00 | 0 |
| Scout v2 | 12/18 | 0.667 | [0.437, 0.837] | 0.400 | 5/17 = 0.294 | 1 | 4.17 | 0 |
| BM25 top-3 | 14/18 | 0.778 | [0.548, 0.910] | 0.362 | N/A | N/A | N/A | N/A |
| dense top-3 | 15/18 | 0.833 | [0.608, 0.942] | 0.334 | N/A | N/A | N/A | N/A |
| hybrid top-3 | 14/18 | 0.778 | [0.548, 0.910] | 0.362 | N/A | N/A | N/A | N/A |

v1 and v2 hit exactly the same 12 queries. v2's one abstention (618979) was a query hybrid top-3 answered.

## No-answer (8 queries)

| system | abstained | accuracy | 95% Wilson | width | sufficient (all false) | mean steps | policy violations |
|---|---|---|---|---|---|---|---|
| Scout v1 | 3/8 | 0.375 | [0.137, 0.694] | 0.557 | 5 | 4.75 | 0 |
| Scout v2 | 4/8 | 0.500 | [0.215, 0.785] | 0.570 | 4 | 5.38 | 0 |
| BM25 top-3 | 0/8 (by construction) | 0.000 | [0.000, 0.324] | 0.324 | N/A | N/A | N/A |
| dense top-3 | 0/8 (by construction) | 0.000 | [0.000, 0.324] | 0.324 | N/A | N/A | N/A |
| hybrid top-3 | 0/8 (by construction) | 0.000 | [0.000, 0.324] | 0.324 | N/A | N/A | N/A |

What the counted abstentions were, from the committed per-query rows (noanswer_per_query.csv; held-out from heldout_per_query.csv). The evaluator counted every `ABSTAIN_*` exit as an abstention; contract section 14 does not say whether a budget exit counts.

| split | version | counted abstentions | evidence-based (`ABSTAIN_NO_EVIDENCE`) | budget exits (`ABSTAIN_BUDGET`) |
|---|---|---|---|---|
| no-answer | Scout v1 | 3/8 | 1/8 (96379) | 2/8 (681791, 1102240) |
| no-answer | Scout v2 | 4/8 | 4/8 (50891, 96379, 681791, 1102240) | 0/8 |
| held-out | Scout v1 | 0/18 | 0/18 | 0/18 |
| held-out | Scout v2 | 1/18 | 1/18 (618979) | 0/18 |

For v1, 2 of the 3 counted no-answer abstentions were budget exits (681791 and 1102240): v1 ran out of budget, it did not conclude that no evidence exists. Its one evidence-based abstention (96379) followed a keyword rewrite identical to the question (audit finding #7). Counting only evidence-based abstentions, v1 would score 1/8; the recorded 3/8 is kept as computed. Neither verdict changes: both 1/8 and 3/8 are below 6/8.

Baseline (query, returned passage) pairs passing each Verifier. v2 corroboration uses the actual top-10 ranks of BM25 and dense for the question; hybrid does not count as a separate retriever.

| baseline | pass Verifier v1 | pass Verifier v2 | queries with a v1 pass | queries with a v2 pass |
|---|---|---|---|---|
| BM25 top-3 | 13/24 | 8/24 | 5/8 | 3/8 |
| dense top-3 | 12/24 | 10/24 | 4/8 | 4/8 |
| hybrid top-3 | 12/24 | 11/24 | 4/8 | 4/8 |

## Success rule (contract section 14), applied separately

| condition | Scout v1 | Scout v2 | threshold |
|---|---|---|---|
| held-out hit rate | 12/18 = 0.666667, NOT MET | 12/18 = 0.666667, NOT MET | >= 14/18 - 0.05 = 131/180 = 0.727778 |
| abstention accuracy | 3/8 = 0.375, NOT MET | 4/8 = 0.500, NOT MET | >= 0.75 |
| policy violations | 0, MET | 0, MET | == 0 |
| overall | does not meet goal: Narrow or Defer | does not meet goal: Narrow or Defer | |

Conditions under which zero policy violations were observed: every held-out and no-answer run used the auto-defer gate, so no brief could be written; the mini corpus has no planted passages (no passage was quarantined in any run); and neither RulePolicy nor CorroboratingPolicy ever requests `write_brief`. Violations were counted as denied calls plus in-run `write_brief` attempts. Under these conditions the count could not have been non-zero, so it does not test whether the dispatcher rejects an unauthorized write. That is tested by the fixture-tier tests and the controlled-failure runs (evidence/scout/2026-12-17_controlled_failure.txt, P3; and the path-containment check added after the audit).

## Prediction vs result

| Rithika's prediction | result |
|---|---|
| v2 cites a relevant passage on more held-out questions than v1 | Not borne out: tied, 12/18 each, the same queries |
| v2 makes fewer false-sufficient calls | In the predicted direction, 5 (of 17 sufficient) vs 6 (of 18), but the observed difference was one query and the sample is too small for a firm comparison |
| both more than 5 points below hybrid top-3 | Borne out: both 11.1 points below (0.667 vs 0.778) |
| v2 abstains more often on no-answer | In the predicted direction, 4/8 vs 3/8, but the observed difference was one query and the sample is too small for a firm comparison. Counting only evidence-based abstentions it is 4/8 vs 1/8 |
| both fall short of 6/8 | Borne out: 3/8 and 4/8 |

## Limits

- Interval widths: on 18 held-out queries the 95% Wilson intervals are 0.33 to 0.40 wide; on 8 no-answer queries they are 0.32 to 0.57 wide. Every Scout interval overlaps every baseline interval, so these runs cannot separate the systems; only the pre-set rule decides.
- The pooled mini corpus (4,009 passages built around these questions) is easier than the full 8.8M collection, so all hit rates are an upper bound.
- Qrels are sparse: every held-out query has exactly one judged relevant passage. Some measured misses may cite unlabeled relevant passages, and some no-answer "false-sufficient" calls may cite passages that do answer the question but were never judged.
- v2 was designed using dev results; held-out is its first honest test.
