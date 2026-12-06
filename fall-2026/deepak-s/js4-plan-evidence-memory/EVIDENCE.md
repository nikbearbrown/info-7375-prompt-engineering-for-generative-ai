# EVIDENCE.md: the tool evidence matrix

Job-Search Agent 4. Deepak Kumaran T S, INFO 7375, fall 2026. Matrix drafted by Claude Code
(claude-opus-5-5) on 2026-12-06 from the code at bdb4ae3 (jobwatch/js4steps.py). Which checks
count as independent of their producers is Deepak's judgment, quoted in the section below. It is
not decided by Claude Code.

No model reads posting text anywhere in JS4: every producer and every check below is named code.
The Claude judge from JS1 and JS3 is not used. The only Claude output in JS4 is the plan review
(evidence/plan-review/).

## The matrix

| claim | producer (S6) | check (S7) | the failure the check catches | why it fails differently from the producer | what it does not catch |
|---|---|---|---|---|---|
| live (posting in today's list) | `list_membership`: the posting is in the S3 dataset, built by the JS3 provider parsers | `raw_membership`: the id is parsed straight from the raw list body. The body's sha256 must equal manifest.json, which equals the trace line of the fetch | a dataset built from a different body; a posting attributed to the wrong board or run; a raw body edited after the fetch | It uses a different code path (a direct JSON id scan, not providers plus dataset), and it is tied to the trace's sha256 | Staleness. It reads the same document at the same fetch time, so it is not a fresh lookup |
| live / gone for a posting memory says is live but today's list lacks | the memory fact from an earlier run (`list_membership`, source run in the fact) | `liveness_lookup` (S5): a fresh per-posting GET (Greenhouse `/v1/boards/<slug>/jobs/<id>`, Lever `/v0/postings/<slug>/<id>`). A 404 on a board whose S2 status is OK means `gone (404)` and a 200 means `live (lookup)`. Ashby: `list_membership` in the fresh list (`gone (list membership)`) | memory that is fresh but not true: a posting remembered as live that is gone at the source | It asks the source again, at a different time, through a different endpoint, independent of the earlier run's data | A Greenhouse 404 body is byte-identical for a missing board and a missing job (CAPTURE.md), so a 404 counts only when the same run fetched the board OK. Ashby has no per-posting check here, only list membership. Only 3 + 3 lookups per run (decision 15) |
| gone (the S5 result as a claim) | `liveness_lookup` / `list_membership` | `trace_match`: a fetch line in runs/R/js4/trace.jsonl with the same url and http_status, written by the tools layer, plus board status OK. Ashby: `raw_membership` on the list body | a gone claim with no request behind it; a misrecorded status | It reads the tool's own event log, not the producer's result object | Whether the source itself was right |
| new | `diff_vs_state`: dataset keys against state_before.json seen_ids | `state_lookup`: uses state_before.json only if its sha256 equals the trace line that read state/seen.json in S1, then re-checks membership | a diff against the wrong state version, or against a state file changed after S1 read it | It ties "new" to the exact bytes of the version S1 read | A logic error shared by both: they are the same set-membership idea. It catches input mix-ups, not a wrong definition of "new" |
| location | `dataset_location`: the JS3 dataset field | `raw_field_lookup`: `location.name` (Greenhouse), `categories.location` (Lever), `location` (Ashby), normalized the same way | dataset and raw disagreeing; a wrong posting mapping | It reads the raw body, not the dataset | It reads the same raw field as the producer's source, so it is not independent of that field. It says nothing about whether the location is true |
| remote | `remote_text`: the word "remote" in the dataset location or title (PLAN.md section 8, entry 3) | `raw_field_lookup` on the structured field: Lever `workplaceType`, Ashby `isRemote` and `workplaceType`. Greenhouse has no field, so `not_stated` | text says remote but the field says hybrid or onsite; the field says remote but the text is silent | Different fields: free text against a structured field | Greenhouse postings (no field). Ashby's two fields can disagree with each other (CAPTURE.md: 2 jobs with `isRemote` true and `workplaceType` 'Hybrid') |
| sponsorship / work authorization | `auth_regex` (`visa\|sponsor\w*\|authori[sz]ed to work\|work authori[sz]\w*`) on the dataset text; the quote is the matching sentence | `exact_quote`: the quote must occur in the posting's raw field after `normalize_field`, and it must contain work-authorization context (`visa`, `immigration`, `work authorization`, `authorized to work`, `H-1B`, `green card`, `right to work`) | keyword false positives ("executive sponsorship", "event sponsorships"; CAPTURE.md found 6 such matches in 4 Ashby jobs and 22 regex hits in day-1 Stripe postings); a quote that is not in the source | It uses a context vocabulary the producer never looks at, and a lookup against the source rather than the producer's text | Meaning. "We are unable to sponsor H-1B visas" passes as `stated`, and the claim is only that the employer says something, quoted. No quote means `not_stated`, never "no". A context word used in another sense would pass |
| pay | `pay_regex` (`\$\s?[0-9][0-9,]{2,}`) on the dataset text; the quote is the matching sentence | `exact_quote` with pay context (`salary`, `base pay`, `pay range`, `compensation`, `per year`, `/year`, `annual`, `hourly`, `OTE`, `wage`) | "$100B market opportunity" and other dollar amounts that are not pay; a quote that is not in the source | Same reason as sponsorship | Whether the number is the pay for this role and location; pay given without a dollar sign |
| every number in a run summary | the loop (S2) writes summary.json | `recount`, which checks three things. (1) The fetch lines in runs/R/trace.jsonl equal `requests_used`; per board, retries equal fetch lines minus 1, and the sha256 and posting count are recomputed from the raw body. (2) The fetch lines in runs/R/js4/trace.jsonl equal liveness.json `lookups_sent`. (3) Their sum is ≤ max_requests. `check --summary FILE` recounts another summary against the same trace | a summary number that differs from the trace: "the trace says N, the summary says M" | It recomputes from the event log and the bodies, never from the summary writer's own variables | A trace that is itself wrong (both come from the same process) |

## Tests that exercise the checks (SEEDED, offline, ran in this session)
- `tests/js4/test_js4_pipeline.py::test_quote_check_handles_entity_encoded_greenhouse_content`: the
  normalized quote passes against entity-encoded raw content (review round 1, C2).
- `tests/js4/test_js4_pipeline.py::test_keyword_false_positives_fail_the_context_check`.
- `tests/js4/test_js4_pipeline.py::test_no_quote_is_not_stated_never_no`.
- `tests/js4/test_js4_pipeline.py::test_fresh_is_not_true_memory_v1_said_live_source_says_gone`.
- `tests/js4/test_js4_recount.py::test_planted_requests_used_is_caught`: the trace says 3, the
  SEEDED summary says 99, and `check` exits 7.
- `tests/js4/test_js4_recount.py::test_planted_board_count_is_caught`.
- `tests/js4/test_js4_liveness_budget.py`: the caps, the shared max_requests, no retries, and a
  failed board never gone.

Two mutation checks ran on 2026-12-06 before bdb4ae3, each restored and checked with `cmp`.
- With the version comparison in jobwatch/js4cas.py disabled, 4 tests failed.
- With the context gate in `check_quote` disabled, 1 test failed.

## Which checks count as independent (Deepak's judgment)
Collected by AskUserQuestion on 2026-12-06.
- **First answer** (decision 64): all four check families.
- **His sentence** (decision 65, chosen from options drafted by Claude Code): "A check counts as
  independent only when it gets its evidence from somewhere the producer never looked: the live
  source today, or the trace instead of the summary; re-reading the same document only catches
  copying mistakes."
- **The contradiction.** Asked again with both answers quoted, he chose (decision 67, chosen
  from options drafted by Claude Code): "Liveness + recount only". That option read: "Matches the
  sentence. Exact quote and raw field / membership are checks, but not independent of their
  producers. They catch copying, mapping and keyword-context errors only."

| check | counted as independent by Deepak |
|---|---|
| `liveness_lookup` (fresh per-posting GET or fresh list) | yes |
| `recount` (trace and raw bodies against the summary) | yes |
| `exact_quote` with a context gate (pay, sponsorship) | no: same posting text as the producer |
| `raw_membership`, `raw_field_lookup`, `state_lookup`, `trace_match` | no: same document or same idea as the producer |

## Check outputs on real data (run 20261206T190004Z, commit 166b96c)
The full output is in evidence/checks/real_check_outputs.txt, made by
`python3 scripts/check_outputs.py runs/20261206T190004Z`. It covers 7698 claim checks.

| claim | check | pass | fail | not_stated |
|---|---|---|---|---|
| live | raw_membership | 1266 | 0 | 0 |
| new | state_lookup | 1266 | 0 | 0 |
| location | raw_field_lookup | 1266 | 0 | 0 |
| remote | raw_field_lookup | 375 | 140 | 751 |
| pay | exact_quote | 340 | 15 | 911 |
| sponsorship | exact_quote | 5 | 35 | 1226 |
| gone (S5 lookups) | trace_match | 6 | 0 | 86 (not looked up) |
| gone (Ashby lists) | raw_membership | 10 | 0 | 0 |

What the outputs show:
- **Pay.** All 15 failures are dollar amounts without pay context. The first is
  greenhouse:stripe:8029043: "Revenue suite Product Sales is tasked with attacking a $100B market
  opportunity ...". The first passes are Ashby Linear's "the expected cash compensation range for
  this role is $174,000—$245,000".
- **Sponsorship.** The 35 failures are marketing and event uses ("rather than sponsored",
  "sponsorship offers"). **Of the 5 passes, the first three by key are not work-authorization
  statements:**
  - "A candidate in Sydney gets a visa on a timeline they can plan around." (ashby:notion:c25bba57-...)
  - "Familiarity with card network protocols, BIN sponsorship models, or issuing bank integrations
    (Visa, Mastercard, or equivalent)." (greenhouse:stripe:8177513)
  - "... critical partners, such as Visa, Mastercard, and American Express ..."
    (greenhouse:stripe:8415849)

  Bare "visa" is one of the context words, so card-network text passes. This is the gap the
  matrix names ("a context word used in another sense would pass"), now shown on real data.
  Deepak chose to record it and not change the check after the run (decision 66, "Record it,
  change nothing (Recommended)", chosen from options drafted by Claude Code).
- **Remote.** The 140 failures are disagreements between the text producer and the structured
  field. The first three are Ashby Linear postings with `isRemote` true and `workplaceType`
  'Remote' whose location text never says "remote".
- **Recount.** It passed with 19 items: requests_used 6 = 6 fetch lines; per-board retries,
  sha256 and counts; lookups 6 = 6; S2 + S5 = 12 ≤ 20.

## The planted error (evidence/checks/planted_error_recount.txt)
- `python3 scripts/plant_summary_error.py runs/20261206T190004Z fixtures/seeded/SEEDED_summary_planted_wrong.json`
  copied the real summary and changed `requests_used` from 6 to 99. The copy is labeled SEEDED.
- `python -m jobwatch check --run runs/20261206T190004Z --summary fixtures/seeded/SEEDED_summary_planted_wrong.json`
  printed "recount mismatch: requests_used (runs/R/trace.jsonl fetch lines): the trace says 6,
  the summary says 99" and exited 7.
- The real summary recounts clean.
