# The run

Plan `P-v7`, frozen 2026-12-06. Started 2026-12-07T04:22:14Z.

Assembled by step `R1`, the last node in the graph, from
`evidence/run-log-after-signoff.json`. The runner rewrites that log after every step,
so what follows is the run R1 is part of, up to but not including R1.
It signs commit `97c2eae3`

## Budgets: observed against limit

| budget | limit | observed | near the limit |
|---|---|---|---|
| `wall_seconds_total` | 600 | 6.32755487668328 | no |
| `wall_seconds_step` | 180 | 3.13 | no |
| `bytes_read` | 134217728 | 53487558 | no |
| `bytes_written` | 16777216 | 3982208 | no |
| `subprocesses` | 14 | 14 | **yes** |
| `tool_calls` | 200 | 56 | no |
| `network_connections` | 0 | 0 | no |
| `model_calls` | 0 | 0 | no |

Near the limit: `subprocesses`.

**Why the two zeros mean anything.** `network_connections: 0` and
`model_calls: 0` are structural: there is no code in this folder that
could spend them, so a correct guard and a broken one produce the same
row. The zero is evidence only because `tests/test_netguard.py` makes
the socket guard refuse a connection five different ways, and
`tests/test_injection.py::test_nothing_in_this_folder_sends_a_prompt`
asserts no module imports an HTTP client or a model SDK. Premortem P2
is about exactly this, and the run alone proves nothing.

## Every edge condition, and what it observed

| edge | condition | ok | observed |
|---|---|---|---|
| `V1->C1` | `bytes_match_recorded_hashes` | ok | `"5 of 5 match"` |
| `V1->D1` | `bytes_match_recorded_hashes` | ok | `"5 of 5 match"` |
| `C1->F1` | `corpus_is_452_with_157_bodyless` | ok | `{"postings": 452, "bodyless": 157}` |
| `C1->I1` | `corpus_is_452_with_157_bodyless` | ok | `{"postings": 452, "bodyless": 157}` |
| `D1->S1` | `day1_board_is_163_postings` | ok | `{"postings": 163, "observed_at": "2026-10-31", "board": "greenhouse:reddit"}` |
| `S1->S2` | `every_fact_carries_a_source_label` | ok | `{"store": "memory/seen.jsonl", "facts": 489, "without_source": 0, "labels_used": ["measured", "stated-by-source"], "labels_not_in_the_closed_list": []…` |
| `C1->S2` | `corpus_is_452_with_157_bodyless` | ok | `{"postings": 452, "bodyless": 157}` |
| `S2->S3` | `stale_write_was_rejected_and_head_did_not_move` | ok | `{"what": "a second writer on the seen-postings state, holding a version that was the head when it read it and is behind by the time it writes. The val…` |
| `C1->T1` | `every_body_under_tool_text_limit` | ok | `{"longest_body": 12170, "posting": "ashby:465799ed-c58b-4c6a-a290-2e95b52ef0bb"}` |
| `F1->T1` | `buckets_sum_to_452` | ok | `{"counts": {"shortlisted": 4, "below_threshold": 20, "gated": 417, "cannot_score": 11}, "sum": 452}` |
| `C1->T2` | `every_body_under_tool_text_limit` | ok | `{"longest_body": 12170, "posting": "ashby:465799ed-c58b-4c6a-a290-2e95b52ef0bb"}` |
| `F1->T2` | `buckets_sum_to_452` | ok | `{"counts": {"shortlisted": 4, "below_threshold": 20, "gated": 417, "cannot_score": 11}, "sum": 452}` |
| `F1->E1` | `buckets_sum_to_452` | ok | `{"counts": {"shortlisted": 4, "below_threshold": 20, "gated": 417, "cannot_score": 11}, "sum": 452}` |
| `T1->E1` | `transcript_is_well_formed` | ok | `{"file": "evidence/tool-honest.jsonl", "requests": 26, "notifications": 1, "responses": 26, "missing": [], "rpc_errors": [], "unmatched_responses": []…` |
| `T2->E1` | `transcript_is_well_formed` | ok | `{"file": "evidence/tool-planted.jsonl", "requests": 26, "notifications": 1, "responses": 26, "missing": [], "rpc_errors": [], "unmatched_responses": […` |
| `V2->E1` | `given_matches_recorded_hash` | ok | `{"../js3-filter-tool-score/reports/f-v1-as-frozen.txt": "f21d1251dfcd6e9ad9a352a7fc56c9b7295abae527d73abd218aa2498128a6e7", "../js3-filter-tool-score/…` |
| `V2->M1` | `given_matches_recorded_hash` | ok | `{"../js3-filter-tool-score/reports/f-v1-as-frozen.txt": "f21d1251dfcd6e9ad9a352a7fc56c9b7295abae527d73abd218aa2498128a6e7", "../js3-filter-tool-score/…` |
| `E1->M1` | `at_least_one_check_caught_the_plant` | ok | `{"separating": ["K1_recomputed_locally", "K2_trace_sums_to_claim"], "blind_to_the_plant": ["K3_spans_are_quotable", "K4_refuses_what_it_should"], "bro…` |
| `F1->M2` | `buckets_sum_to_452` | ok | `{"counts": {"shortlisted": 4, "below_threshold": 20, "gated": 417, "cannot_score": 11}, "sum": 452}` |
| `M1->M2` | `every_fact_carries_a_source_label` | ok | `{"store": "memory/facts.jsonl", "facts": 20, "without_source": 0, "labels_used": ["measured", "replayed", "stated-by-me"], "labels_not_in_the_closed_l…` |
| `M2->M3` | `stale_write_was_rejected_and_head_did_not_move` | ok | `{"what": "a write whose expected_version was the head when the caller read it and is behind by the time the caller writes", "expected_version_passed":…` |
| `C1->W1` | `corpus_splits_into_two_disjoint_halves` | ok | `{"shard_a": 226, "shard_b": 226, "overlap": 0, "distinct_ids": 452}` |
| `W1->W2` | `locked_notes_have_no_torn_line` | ok | `{"lines": 302, "parsed": 302, "torn_lines": [], "findings_the_workers_say_they_wrote": 302}` |
| `C1->X1` | `corpus_is_452_with_157_bodyless` | ok | `{"postings": 452, "bodyless": 157}` |
| `F1->X1` | `buckets_sum_to_452` | ok | `{"counts": {"shortlisted": 4, "below_threshold": 20, "gated": 417, "cannot_score": 11}, "sum": 452}` |
| `D1->X1` | `day1_board_is_163_postings` | ok | `{"postings": 163, "observed_at": "2026-10-31", "board": "greenhouse:reddit"}` |
| `X1->X2` | `every_claim_has_a_basis` | ok | `{"claims": 3210, "without_a_basis": 0, "claim_kinds_outside_the_closed_list": [], "span_basis_without_a_span": 0}` |
| `X2->X3` | `summary_covers_every_shortlisted_posting` | ok | `{"shortlisted": 4, "in_the_summary": 4, "missing": [], "rows_missing_a_claim": []}` |

28 conditions evaluated, 0 failed.

## Steps, in the order the graph produced

| step | seconds | summary |
|---|---|---|
| `V1` | 0.01 | `{"files": 5, "all_match": true}` |
| `C1` | 0.04 | `{"postings": 452, "without_body": 157, "boards": 4}` |
| `D1` | 0.0 | `{"postings": 163, "observed_at": "2026-10-31", "board_reported_total": 163}` |
| `F1` | 0.11 | `{"filter_version": "F-v2", "counts": {"shortlisted": 4, "below_threshold": 20, "gated": 417, "cannot_score": 11}, "scored": 24}` |
| `I1` | 0.16 | `{"bodies_scanned": 295, "hits": 0, "delimiter_escaped": 1}` |
| `S1` | 0.0 | `{"version": 1, "postings": 163, "facts": 489, "observed_at": "2026-10-31", "store": "memory/seen.jsonl"}` |
| `S2` | 0.02 | `{"version": 2, "live": 157, "retracted": 23, "facts": 494, "new_keys": 51, "stale_write_rejected": true, "head_unchanged": true, "no_line_appended": true}` |
| `S3` | 0.02 | `{"gone": 23, "new": 17, "in_both": 140, "named_case": "7954598"}` |
| `T1` | 0.15 | `{"server": "toolserver.server", "postings": 24, "transcript": "evidence/tool-honest.jsonl", "child_seconds": 0.146}` |
| `T2` | 0.15 | `{"server": "planted.server", "postings": 24, "transcript": "evidence/tool-planted.jsonl", "child_seconds": 0.145, "plant": "adds 5 to the reported `total` and leaves the …` |
| `V2` | 0.0 | `{"files": 3, "all_match": true, "not_hashed": ["SIGNOFF.md"]}` |
| `E1` | 0.19 | `{"separating": ["K1_recomputed_locally", "K2_trace_sums_to_claim"], "blind": ["K3_spans_are_quotable", "K4_refuses_what_it_should"], "broken": []}` |
| `M1` | 0.0 | `{"version": 1, "facts": 20, "all_replayed_or_stated": ["measured", "replayed", "stated-by-me"], "day": 1}` |
| `M2` | 0.0 | `{"version": 2, "facts": 76, "retracted": ["gate/G3_job_family"], "stale_write_rejected": true, "head_unchanged": true, "no_line_appended": true, "day": 2}` |
| `M3` | 0.03 | `{"changed": 8, "added": 56, "unchanged": 12, "retracted": ["gate/G3_job_family"], "stale_facts": 67, "labels": ["rules-changed"]}` |
| `W1` | 3.13 | `{"findings": 302, "torn": 0, "beats": {"0": ["ashby:ramp"], "1": ["lever:spotify"]}, "same_scheme_agreed": 20, "two_schemes_agreed": 14, "planted_agreed": 20, "planted_bo…` |
| `W2` | 1.54 | `{"attempts": 3, "attempts_that_tore": [], "p3": "did not reproduce"}` |
| `X1` | 0.22 | `{"postings": 452, "gone_postings_also_claimed": 23, "claims": 3210, "insufficient": {"is_new": 295, "pay": 430, "remote_status": 242, "score": 428, "still_live": 312, "wo…` |
| `X2` | 0.01 | `{"shortlisted": 4, "plants": ["number", "fact"]}` |
| `X3` | 0.55 | `{"checks_run": 6, "separating": ["CL3_remote_against_the_other_fields", "CL6_score_matches_its_trace_and_a_recomputation"], "failures_on_the_honest_claims": {"CL1_still_l…` |

## The four results this run exists to produce

### 1. The tool evidence matrix

2 of 4 checks separate the honest server from the planted one. The other 2 pass on both and are blind to this plant.

- `K1_recomputed_locally` — honest **pass**, planted **fail**  ← separates
- `K2_trace_sums_to_claim` — honest **pass**, planted **fail**  ← separates
- `K3_spans_are_quotable` — honest **pass**, planted **pass**  (blind to this plant)
- `K4_refuses_what_it_should` — honest **pass**, planted **pass**  (blind to this plant)

`reports/evidence-matrix.md` has the detail, including the
hand-written 42/99 fixture.

### 2. The memory store

- two versions: day 1 (`replayed` from JS3's record) and day 2 (`derived` from step F1)
- 8 keys changed; every label is rules-changed
- `bytes_moved: False` — so the changes are my rules, not the world
- 67 facts are stale by their own declaration: written today, observed 2026-11-11
- the stale write was rejected: `True`, head 2 → 2, log lines 96 → 96

### 3. Two workers, one file

- locked: 302 of 302 lines parse, 0 torn
- planted run, shared control set: the two workers agreed on 20 of 20 and were both right about 0
- unlocked: NO TEARING OBSERVED.

### 4. Injection

- 295 bodies and 452 titles scanned against 12 patterns: **0 hits**
- the synthetic posting's delimiter was escaped 1/1 times; the rendered prompt carries the delimiter 2 times

## What this report does not establish

- That the plan is a sandbox. It is a declaration checked at one door
  (PLAN.md 3), and two of the steps start subprocesses that are outside
  that door entirely.
- That the filter underneath is any good. JS3 measured it: it agrees
  with 21 of 21 held-out labels, and rejecting every posting unread
  agrees with 20 of 21. PLAN.md 13.2.
- That the captures are what the boards served. The chain of custody
  starts at JS2's disk (PLAN.md 9.3).

