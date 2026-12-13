# TEST_RESULTS.md — Job-Search Agent 5

Actual results, as run. Each entry names the commit that was tested. All runs below were made by Claude Code, except the first section, which records the author's own run as the author reported it.

## After the author's final decisions, 2026-12-13

*Later the same day, the sign-off block was added to README.md (commit "O: …"). The checks were re-run: 446 passed, links 26 files and 602 links with 0 problems. The clean-ZIP results for that commit are reported outside the ZIP.*

Run by Claude on the working tree of the commit "N: author-confirmed…", which follows c8f8dd8. Only documentation changed; no code or test was changed.

| Check | Result |
|---|---|
| Full suite, repository | **446 passed**, 0 failed, 0 skipped |
| `bundle_inputs --verify` | exit 0 |
| `tests/test_canonical.py` | 61 passed |
| `check_fingerprint` | original: `MATCH`; changed: `MISMATCH` |
| `evaluate`, `check_skip_report` | evaluation set 22/22, 17 skip (77.3%); mechanism cases 10/10; real snapshot 0/40/6/1 (85.1%); the independent check agrees |
| `controlled_failure` | `[1, 8, 9, 12]`; outside unchanged |
| `evidence_graph --check` | 0 problems |
| `check_links` | 26 files, 594 links, 0 problems |
| privacy grep | no hits |
| JS1–JS4 | clean; HEADs unchanged |
| `approvals/` | absent |

## Rubric correction pass, 2026-12-13

Run by Claude on the working tree that became the commit titled "M: FINAL_SUBMISSION_READINESS…", which is the commit after c0101ab. Python 3.13.9, pytest 8.4.2, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`. Scratch outputs were written outside the repository.

| Check | Result |
|---|---|
| Full suite, repository | **446 passed**, 0 failed, 0 skipped. Before FINAL_SUBMISSION_READINESS.md existed, `tests/test_check_links.py::test_repository_links_all_resolve` failed, because README linked to the file; it passed once the file was written |
| `js5.bundle_inputs --verify` | exit 0 |
| Golden fingerprint tests | 4 passed |
| `check_fingerprint` | original: `MATCH`; changed: `MISMATCH`, recomputed `859aa7ea…` |
| `js5.evaluate`, `check_skip_report` | evaluation set 22/22 (17 skip, 2 propose, 1 defer, 2 escalate; 77.3%); mechanism cases 10/10; real snapshot 0/40/6/1 (85.1%); the independent check agrees |
| `js5.controlled_failure` | `[1, 8, 9, 12]`; outside unchanged |
| `js5.evidence_graph --check` | 0 problems |
| `js5.check_links` | 26 files, 580 links, 0 problems |
| privacy grep | no hits |
| JS1–JS4 | `git status` clean; HEADs cbce903, 35ebf9a, f571e7f, 60a5007 |

The ZIP was built afterwards from the final commit. Its isolated results were reported to the author with the ZIP hash. They cannot be written into a file inside that same ZIP.

## The author's own run of the full suite, 2026-12-08

The author reports running the complete suite on their own Mac, in Terminal, on 2026-12-08: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider`, result **446 passed in 13.87 seconds**, 0 failed, 0 skipped. This is the author's statement, recorded as given. Claude did not observe the run. The author did not name a commit; the repository HEAD when it was recorded was be534f4. Claude Code wrote the tests; the author executed them.

| Who | Where | Command | Result |
|---|---|---|---|
| the author (their statement) | the author's Mac, Terminal, repository | `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider` | **446 passed** in 13.87 s, 0 failed, 0 skipped |

This agrees with Claude's count at be534f4 (446 passed). The author did not report running the validators or the ZIP check.

## Standalone ZIP reproducibility: commit af8b936, run 2026-12-08 (UTC)

Run by Claude. Scratch output was written outside the repository.

| Check | Result |
|---|---|
| `js5.make_zip`, run twice | 132 files. Both builds have the same sha256, `647de8e7…deb09ae2`, so the ZIP is byte-reproducible |
| Contents | no `.git`, `__pycache__`, `.pyc` or `.DS_Store` |
| Full suite, run in an empty folder from the extraction | **443 passed, 3 skipped**. The skips need `.git` (see the D5 section below) |
| `bundle_inputs --verify` | exit 0 |
| `evaluate` and `check_skip_report` | mechanism cases 10/10. Real snapshot: 0 propose, 40 skip, 6 defer, 1 escalate (85.1%). The independent check agrees |
| `controlled_failure` | `refused_by_gate`, rules `[1, 8, 9, 12]` |
| `check_links` | 23 files, 462 links, 0 problems |

Only TEST_RESULTS.md changes after af8b936, so a ZIP built from a later commit differs from this one in that file only.

## Final checks after the author's policy decisions D5: commit 5c92de5, run 2026-12-08 (UTC)

Run by Claude. Python 3.13.9, pytest 8.4.2, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`. Scratch outputs were written outside the repository.

| Where | Command | Result |
|---|---|---|
| repository | full suite | **446 passed**, 0 failed, 0 skipped |
| repository | 86cb7f1 (tests first, D5.2) | 12 of the new tests failing, by design |
| repository | 1eab2b4 (fix, D5.2) | 446 passed |
| repository | `js5.bundle_inputs --verify` | exit 0, bundle matches its manifest, schema and privacy rules |
| repository | `tests/test_canonical.py` (golden fingerprint, independent checker) | 61 passed |
| repository | `js5.evaluate --out` scratch | evaluation set 22/22, mechanism cases 10/10. Real snapshot: 0 propose, 40 skip, 6 defer, 1 escalate (85.1%); no proposal written. The independent recount agrees |
| repository | `js5.controlled_failure --out` scratch | `refused_by_gate`, failed rules `[1, 8, 9, 12]`; outside unchanged |
| repository | `js5.evidence_graph --check` | 0 problems |
| repository | `js5.check_links` | 22 files, 414 links, 0 problems |
| repository | privacy grep (institution and the author's address, excluding `.git`) | no file matched |
| `js5.make_zip` to scratch | | 131 files, sha256 `1bcf1531…92fb53` |
| empty folder, ZIP extracted, no `.git` | full suite | **443 passed, 3 skipped**. The three skipped tests need Git data (see below) |
| same | `bundle_inputs --verify`, `evaluate`, `check_links` | same results as in the repository |

**The three skips in the ZIP.** The ZIP has no `.git`. Each skipped test needs Git data:

- `tests/test_evidence_graph.py::test_committed_report_is_current`. Claim C08, that the prediction was committed before the trigger, is a git_commit link. Without `.git` it is inconclusive, so a regenerated report would differ from the committed one.
- `tests/test_evidence_graph.py::test_git_reader_sees_the_prediction_commit_before_the_trigger` reads commit aa6a603's tree from `.git` objects.
- `tests/test_make_zip.py::test_index_reader_matches_the_working_tree_listing` reads `.git/index`.

All three pass in the repository.

JS1–JS4 have a clean `git status`. No `approvals/` folder exists. No network request was made.

## Final checks after the NARROW decision: commit 96a3199, run 2026-12-08 (UTC)

**Every run below was made by Claude Code; the author has not run them.** No network request was made, and no real approval record was created.

**Tests-first evidence.** 71af384 committed `tests/test_narrow_r1_r9_r10.py` with 35 of its 37 tests failing. cdb8c2f made the fixes, and the full suite passed (423).

| # | Check | Result |
|---|---|---|
| 1 | All tests (repository) | **423 passed, 0 failed, 0 skipped** (13.9 s) |
| 2 | `bundle_inputs --verify` | exit 0 |
| 3 | Golden fingerprint, independent checker | `MATCH` |
| 4 | Negative evaluation and independent recount | 22/22 cases, 2/17/1/2, **77.3% PASS**. Mechanism cases 10/10; N22e (fabricated production record) refused by rule 16 only. Real clock: 0/40/6/1, 85.1%. Recount agrees |
| 5 | Controlled-failure replay | refused [1, 8, 9, 12], nothing written; checker 0/1; recovery defer/defer/approve; outside unchanged |
| 6 | Evidence graph | 17 supported, 1 inconclusive, 1 intentionally unsupported (removed); 0 problems |
| 7 | Links, packet and backticked paths | 21 files, 376 references, 0 problems |
| 8 | Privacy scan | no hits for the author's address or institution; the ZIP scan passed |
| R1 demonstration | `output/demo/fabricated_production_record_refused/` | production mode: `refused_by_gate`, failed rules [16] only, nothing written, no shortlist, the fabricated record not kept |

**Isolated extraction.** `python3 -m js5.make_zip` built 125 tracked files (sha256 `fbf02a47…57e3`) into an empty folder with no JS1–JS4:

| Check | Result |
|---|---|
| All tests | **420 passed, 0 failed, 3 skipped.** The skips are the Git-dependent tests, because the archive excludes `.git`: `tests/test_evidence_graph.py::test_committed_report_is_current`, `tests/test_evidence_graph.py::test_git_reader_sees_the_prediction_commit_before_the_trigger`, `tests/test_make_zip.py::test_index_reader_matches_the_working_tree_listing` |
| `--verify`, fingerprint, evaluation, recount | pass, as above |
| `offline_run` (real clock) | 0 propose / 40 skip / 6 defer / 1 escalate; `defer` |
| `demo` | approve, then replay [14]; defer; stale [3, 8, 13]; fabricated production record [16], nothing written |
| `controlled_failure` | [1, 8, 9, 12]; checker 0/1; outside unchanged |
| Evidence graph | 16 supported, 2 inconclusive (C14, and C08 because there is no `.git`), 1 unsupported; 0 problems |
| Links | 0 problems |
| Refresh dry run | 47 listed, none sent |
| Caches, `.git`, `approvals/*.json`, transcripts, résumé | none |

The TEST, SEEDED and fabricated-record demonstrations are **not a real human authorization**.

## Final checks: commit e7a163a, run 2026-12-08 (UTC)

Python 3.13.9 and pytest 8.4.2, with `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider`. **Every run below was made by Claude Code; the author has not run them.** No network request was made. The scratch outputs went to the session scratchpad, not to the repository.

### In the repository

| # | Check | Command | Result |
|---|---|---|---|
| 1 | All tests | `python3 -m pytest -q -p no:cacheprovider` | **385 passed, 0 failed, 0 skipped** (8.2 s) |
| 2 | Input verification | `python3 -m js5.bundle_inputs --verify` | exit 0, "bundle matches its manifest, schema and privacy rules" |
| 3 | Fingerprint validation | `python3 -m js5.check_fingerprint tests/fixtures/golden_proposal.json --expect cca6567f…eafa` | `MATCH`, exit 0 |
| 4 | Negative evaluation | `python3 -m js5.evaluate --out <scratch>`, then `python3 -m js5.check_skip_report <scratch>` | evaluation set: 22 cases, 2 propose / 17 skip / 1 defer / 2 escalate, **77.3% PASS**, 22/22 matched. Mechanism cases: 10/10 matched (including N22e, the known forgery gap R1, expected `approve`). Real snapshot at the real clock: 0 / 40 / 6 / 1, 85.1%. Independent recount agrees |
| 5 | Controlled-failure replay | `python3 -m js5.controlled_failure --out <scratch>` | changed proposal `refused_by_gate`, rules [1, 8, 9, 12], nothing written; checker exit 0 for the original and 1 for the changed proposal; recovery defer / defer / approve; nothing outside changed |
| 6 | Evidence graph | `python3 -m js5.evidence_graph --check` | 15 supported, 1 inconclusive, 1 unsupported (U1, the intentional example, removed from the report); 0 problems |
| 7 | Packet links | `python3 -m js5.check_links` | 21 files, 338 links and backticked paths, 0 problems |
| 8 | Privacy scan | `grep` for the author's address and institution over the tree except `.git`; the ZIP builder's scan | no hits. The ZIP scan allows only the reserved fictional 555-0100–0199 phone range used by test fixtures |

### Isolated extraction (checks 9–12)

`python3 -m js5.make_zip` built 116 files (sha256 `e3ac94ce…5613a`, at commit e7a163a). The ZIP was extracted into an empty folder whose parent holds nothing else (no JS1–JS4).

| Check | Result |
|---|---|
| All tests | **382 passed, 0 failed, 3 skipped**. The three skips are explained: each needs `.git`, which the ZIP leaves out. They are `tests/test_evidence_graph.py::test_committed_report_is_current` (without `.git`, C08 is inconclusive, so the committed report differs), `tests/test_evidence_graph.py::test_git_reader_sees_the_prediction_commit_before_the_trigger`, and `tests/test_make_zip.py::test_index_reader_matches_the_working_tree_listing` |
| `bundle_inputs --verify` | exit 0 |
| `bundle_inputs --check` | `MISSING missing input: …/eng_job_3/output/filter_results.json`. This is expected: `--check` re-derives from the originals, which are not there |
| Fingerprint | `MATCH` |
| Evaluation and recount | 10/10 mechanism cases; independent check agrees |
| `offline_run` (real clock) | 47 evaluated: 0 propose, 40 skip, 6 defer, 1 escalate; supervised run `defer` |
| `demo` | approve, then replay refused [14]; no record: defer; stale: refused [3, 8, 13] |
| `controlled_failure` | refused [1, 8, 9, 12]; checker 0/1; outside unchanged |
| `evidence_graph --check` | 14 supported, 2 inconclusive (C14, and C08 because there is no `.git`), 1 unsupported (U1); 0 problems |
| `check_links` | 0 problems |
| `refresh_liveness` (dry run, no `--live`) | 47 requests listed, none sent |
| Dependencies | standard library only; no missing module. No `__pycache__` or `.pytest_cache` was created |
| ZIP contents | no `.git/`, caches, `.pyc`, `approvals/*.json`, transcripts, résumé or credentials. It does contain the four labelled TEST fixture records under `output/demo/*/approvals/` and `output/controlled_failure/**/approvals/` (fixture: true, reviewer TEST-FIXTURE-NOT-A-HUMAN) |

### Dated observations vs. seeded and synthetic runs

- **Real observations:**
  - `output/runs/20261207T210137Z/` (v0.4) and `output/runs/20261208T000046Z/` (v0.5): two production-mode runs at the real clock on the bundled data, both proposing nothing;
  - `output/audit.jsonl`: their two audit lines;
  - the real-clock part of `output/eval/`.
- **SEEDED or synthetic:**
  - `output/demo/`;
  - `output/controlled_failure/`, recorded under v0.4, spec sha256 `ac583ea7…`;
  - the seeded and synthetic parts of `output/eval/`;
  - every unit test.

### Earlier counts

| Commit | Tests |
|---|---|
| 5536da1 (bundle) | 76 |
| 7e49b37 (A1) | 61 fingerprint tests |
| 8ddd3ca | 224 |
| 1dfd5eb | 284 |
| e6fb8e1 | 294 |
| 06f589e | 339 |
| c540b48 | 341 |
| 75ed39b | 352 |
| 91daacc | 357 |
| 32c4833 | 383 passed, **1 failed** (`test_repository_links_all_resolve`: DECISION.md and SIGN_OFF.md not yet written; fixed in the next commit) |
| ba5e436 | 384 |
| e7a163a | 385 |
| 71af384 | tests first: 35 of 37 new tests failing (by design) |
| cdb8c2f / 96a3199 | 423 |

At each commit the count above is the full suite. All passed except at 32c4833 (above) and the deliberate tests-first commits (433e51e, 5897453, 698476a, 363fc63 and the review-fix tests, 17 of which failed by design before the fixes).

## Phase 2 step 1: input bundle (commit 5536da1), 2026-12-07

Python 3.13.9, pytest 8.4.2. `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`.

| Where | Command | Result |
|---|---|---|
| eng_job_5 | `python3 -m pytest` | **76 passed**, 0 failed, 0 skipped (0.85 s) |
| eng_job_5 | `python3 -m js5.bundle_inputs --check` | exit 0: "all bundled inputs match their originals" (re-derived from eng_job_3, "eng_job 2" and eng_job_4) |
| eng_job_5 | `python3 -m js5.bundle_inputs --verify` | exit 0: "bundle matches its manifest, schema and privacy rules" |
| Isolated extraction (`git archive 5536da1` into an empty temp folder, no sibling projects) | `python3 -m pytest` | **76 passed**, 0 failed, 0 skipped |
| Isolated extraction | `python3 -m js5.bundle_inputs --verify` | exit 0 |
| Isolated extraction | `python3 -m js5.bundle_inputs --check` | exit 2: `MISSING missing input: …/eng_job_3/output/filter_results.json`. Expected: `--check` needs the originals; nothing else does |

Tests by file: test_bundle_integrity 10, test_bundle_schema 10 (+13 parametrized cases), test_bundle_privacy 8 (+9 parametrized cases), test_bundle_build_check 14 (+8 parametrized cases), test_standalone 5.

Cross-checks made at the same time:

- The five files JS5 shares with JS4's bundle (filter rows, scorer, three raw subsets) are byte-identical to `eng_job_4/inputs/`; the liveness file is byte-identical to `eng_job_4/output/liveness_results.json`.
- JS1–JS4 had a clean `git status` and unchanged HEADs (cbce903, 35ebf9a, f571e7f, 60a5007) after every run, and no file in eng_job_3, "eng_job 2" or eng_job_4 was newer than this session's first commit.
- No network request was made. No approval record exists.
