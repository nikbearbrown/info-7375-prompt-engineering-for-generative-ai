# SOURCES.md — Job-Search Agent 4

Originally compiled by Claude Code on 2026-12-04. Updated by Tushar Patel.
Tushar Patel · INFO 7375 · Fall 2026

## What I wrote or decided

- **PLAN.md v0.1** (commit `20836137`, 2026-11-30 15:30 −05:00): my draft, before review.
- **PLAN.md v0.2** (commit `8ed5038e`, 2026-11-30 16:18 −05:00): my revision after review. It
  includes the review record, where I verified and decided R1–R5, and the changelog. The text
  still says the v0.2 commit is "pending", and I did not edit it after committing.
- **The review decisions:** accepting R1–R5, the follow-up corrections to R2 and R5, choosing
  R1 and R4 as the counterexamples that changed the plan, and the budget and limit values in
  PLAN section 4.
- **EXPECTED.md** (commit `99f768b7`, 2026-12-04): committed before JS4 implementation. I drafted the predictions and proposed the N → N + 1 corruption; the subsequent reports show those cases were implemented and checked. These are my predictions.
- **The live day-2 run:** I ran it myself in Terminal on 2026-12-04
  (`run-20261204T175113Z-77684b`, started 17:51:13Z, exit 0, 23 attempts).

## What Claude contributed

### Claude chat (claude.ai; Claude Opus 5.5)

- **2026-11-30, before my plan draft:** nine suggested decisions covering the starting point, baseline, liveness, budgets, memory, workers, evidence checks, premortem and injection. The later plan and reports show the following outcomes; these suggestions preceded my draft.

| Suggestion | Outcome recorded in the conversation |
|---|---|
| Copy JS3 into a separate JS4 folder and output root | Retained. JS3 is the starting point; its state is not the JS4 output root. |
| Import November 22 as day 1; run a fresh day 2 | Retained, with day 2 postponed until December 4 for the exam. The comparison uses the actual timestamps. |
| Stripe absence plus single-job lookup; Ashby membership only | Retained, with the lookup cap and Ashby's weaker evidence stated explicitly. |
| 30 combined attempts, 20 lookups, 120 seconds | Retained. Only a dated user decision can change the plan's limits. Supervisor timing details and extra exit codes were Claude Code choices. |
| Versioned memory, source labels, stale-write rejection and snapshots | Retained and implemented. |
| Greenhouse and Ashby workers using shared memory | Retained; review clarified one controller with two threads and a supervisor-owned output-root lock. |
| Liveness, recount, summary, location, sponsorship and pay checks | Modified: the real corruption moved to step V; pay remains not checked; Ashby uses addressCountry; Stripe offices[].name was added. The actual location check covers the JS3 baseline only. |
| A stale-writer premortem | The plan retained that failure scenario after Claude supplied an example of its shape. The controlled demonstration rejected Ashby; the live run rejected Greenhouse. |
| Store instruction-like posting text as data | Retained and demonstrated offline with escaped text. |

- **Review corrections:** R1 was qualified as an ordering ambiguity because a synthetic summary could be tested before a real run. R4 narrowed “new” to JS4's imported-baseline scope instead of importing all earlier history. R5 added a testable listing gate. Claude chat's claim that Stripe lacked structured location data was wrong: Claude Code identified `offices[].name`. The follow-up also corrected Ashby's country-field name.
- **Review of PLAN v0.1 (R1–R5)**, saved verbatim in
  [evidence/review/claude-review-v0.1-2026-11-30.md](evidence/review/claude-review-v0.1-2026-11-30.md),
  including a second pass on the v0.2 draft.
- **The prompts** I gave Claude Code for the recon, the v0.2 check, step B/I, step V and this write-up.

### Claude Code (CLI; commits name Claude Opus 5.5; version 2.1.336 at the time of the write-up)

- **Recon** of the JS1–JS3 files before the review (cited as recon items in R1–R5).
- **The read-only check of PLAN v0.2's review record**:
  [evidence/review/claude-code-check-v0.2-2026-11-30.md](evidence/review/claude-code-check-v0.2-2026-11-30.md).
- **All JS4 code:**
  - the new modules in `agent/` (`js4limits`, `listing_gate`, `memory`, `js4io`,
    `sharedbudget`, `js4trace`, `watchers`, `report`, `controller`, `supervisor`, `importer`,
    `offline`);
  - the additions to `agent/policy.py` and `agent/transport.py`, and the replaced `agent/__main__.py`;
  - every checker in `checks/`;
  - the synthetic demonstrations in `demos/`;
  - `evidence/checks/live-day2/two-day-recount.py`.
  Every build choice the plan left open is listed in [BUILD-NOTES.md](BUILD-NOTES.md) (C1–C30, A1–A4).
- **Tests:** all tests in `tests/test_expected_cases.py` (they assert my EXPECTED.md predictions) and all `test_claude_*` tests in `tests/test_claude_extra.py`.
- **Runs:**
  - step B, the offline synthetic EXPECTED cases 1–17 and the suite;
  - step I, the supervised offline import;
  - step V, every check on my live run, the two-day recount, the fresh-is-not-true extraction and the case-18 planted error;
  - the final suite.
  Claude Code did not run the live day-2 fetch, and made no Claude API call in JS4.
- **Drafts:**
  - BUILD-NOTES.md and `evidence/expected-vs-actual.md` (the actual results; the predictions are quoted from my file);
  - `evidence/diff-day1-day2.md`;
  - README.md, RESULTS.md and the first five columns of EVIDENCE-MATRIX.md;
  - FACTS-FOR-SIGNOFF.md and this file.

### Claude through the API

None in JS4. The sponsorship check reads JS3's saved API output (`claims-v1.jsonl`,
`claude-sonnet-5-5`, 2026-11-23); it is model output, not labels.

## Sources reused from JS1, JS2 and JS3

| Source | Where | How JS4 uses it |
|---|---|---|
| JS3 agent | `../js3-filter-tool-score/agent/` at commit `6cb67093` | Copied byte-identical into [agent/](agent/), then extended. It carries the JS2 transport, policy, budget, loop and state code inherited through JS3. |
| JS3 tests | `../js3-filter-tool-score/tests/` (6 test files, `conftest.py`, `support.py`, `fixtures/`) | Copied unchanged (204 tests); 3 files that read JS3 project data were not copied |
| JS3 board config | `../js3-filter-tool-score/config/js3-boards.json` | [config/boards.json](config/boards.json) is byte-identical |
| JS3 live run `run-20261122T042828Z-07c6f0` | `../js3-filter-tool-score/evidence/runs/live-text-1/` | Imported as memory v1; a copy with hashes is in [evidence/import/](evidence/import/) |
| JS3 filter v0.2 (G3) | `agent/filter.py` (unchanged) | G3 verdicts for the location check on the JS3 baseline |
| JS3 claims | `../js3-filter-tool-score/evidence/claims/claims-v1.jsonl` and `raw/` | Read by `checks/sponsorship_quotes.py` |
| JS1 persona | `../js1-contract-and-watch/persona/cole-palmer.example.json` | Read by the inherited filter (fictional persona Cole Palmer) |
| JS1/JS2 raw Stripe responses | `../js1-contract-and-watch/`, `../js2-loop-tools-diff/` | Read only during the plan review (R4 recount); not imported into JS4 memory |

## External sources

Public, unauthenticated job-board endpoints, accessed with GET only:

- **Greenhouse listing:** `https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true`
- **Greenhouse single-job route:** `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/{id}`,
  for 20 IDs on 2026-12-04
- **Ashby listings:** `https://api.ashbyhq.com/posting-api/job-board/notion` and `…/linear`

The saved responses are evidence for this coursework. The posting text belongs to the
employers, and this repository claims no license over it.

## License notes

- **Repository:** the course repository's [LICENSE](../../../LICENSE) is the MIT License
  ("Copyright (c) 2026 Rohit Ghumare"), and the repository has
  [ATTRIBUTION.md](../../../ATTRIBUTION.md). JS4 changes neither.
- **Runtime:** JS4 runtime code uses only the Python 3.12.10 standard library.
- **Pinned packages** ([requirements.txt](requirements.txt)): licenses as stated in each
  package's installed metadata (`License-Expression` or `License`) in `.venv`, read on
  2026-12-04.

| Package | Version | License |
|---|---|---|
| annotated-types | 0.8.0 | MIT |
| anthropic | 2.3.0 | Apache-2.0 |
| anyio | 4.16.0 | MIT |
| docstring_parser | 0.18.0 | MIT |
| h11 | 0.16.0 | MIT |
| httpcore2 | 2.16.2 | BSD-3-Clause |
| httpx2 | 2.16.2 | BSD-3-Clause |
| idna | 3.20 | BSD-3-Clause |
| iniconfig | 2.3.1 | MIT |
| jiter | 0.19.0 | MIT |
| opentelemetry-api | 1.45.2 | Apache-2.0 |
| packaging | 26.3 | Apache-2.0 OR BSD-2-Clause |
| pluggy | 1.7.0 | MIT |
| pydantic | 2.14.4 | MIT |
| pydantic_core | 2.50.5 | MIT |
| Pygments | 2.21.0 | BSD-2-Clause |
| pytest | 9.2.0 | MIT |
| sniffio | 1.3.1 | MIT OR Apache-2.0 |
| truststore | 0.10.5 | MIT |
| typing-inspection | 0.4.5 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |

## Co-Authored-By trailers

- **No trailer:** `20836137` (PLAN v0.1), `8ed5038e` (PLAN v0.2) and `99f768b7` (EXPECTED.md).
- **`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`:** `33f4c015`, `cd5ef85a`,
  `63eb7735`, `5341c1bb` and `40924ee6` (the write-up commit).
