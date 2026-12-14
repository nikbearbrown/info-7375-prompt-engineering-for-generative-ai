# Job-Search Agent 5: the gate, the register and the supervised run

INFO7375 Job-Search Agent 5. Builds on JS1–JS4, whose outputs are bundled in `inputs/`; the earlier projects are not needed to run anything here. The candidate, Priya Nair, is **fictional**. The only action the system can take is to append a posting to a local file for manual review, `output/approved_shortlist.json`. It never applies, emails, logs in or submits.

**Status.** The bullets below were written on 2026-12-07 and updated on 2026-12-08. *Current-status note (2026-12-13): the current specification is APPROVAL.md v0.7, the decision is NARROW, and sign-off is WITHHELD.*

- **No real approval exists.** No live network request has been sent. Sign-off: **WITHHELD for production authorization, the author's confirmed final academic sign-off (Sreevarshan Sathiyamurthy, 2026-12-13)** (`SIGN_OFF.md`).
- **The real run proposes nothing.** Of the 47 postings, the real offline run gave 40 skip, 6 defer, 1 escalate and 0 propose. The bundled liveness evidence (2026-11-30) is more than 72 hours old, so nothing could be proposed.
- **The valid path is shown only in test mode.** It appears in the SEEDED/TEST demonstrations, which are **not a real human authorization**.
- **NARROW (the author's decision, 2026-12-08).** Production approval records fail closed. Rule 16 refuses every one, because the code cannot establish who wrote it. A fabricated record was refused with nothing written (`output/demo/fabricated_production_record_refused/`). This is a refusal, not human authentication.

## Sign-off — Job-Search Agent 5

The assignment asks for the sign-off in `README.md`. This is that sign-off; [SIGN_OFF.md](SIGN_OFF.md) has every named test and the full tables.

```text
Sign-off — Job-Search Agent 5
Checked:      the full suite, 446 tests (run by me, 2026-12-08, Terminal: 446 passed in 13.87 s);
              fingerprint: tests/test_canonical.py::test_golden_vector_digest,
                tests/test_canonical.py::test_changed_posting_id_with_identical_title_changes_fingerprint;
              approval and rule 16: tests/test_narrow_r1_r9_r10.py::test_fabricated_production_record_fails_only_rule_16;
              evaluation and recount: tests/test_evaluate.py::test_evaluation_set_counts_and_skip_rate,
                tests/test_evaluate.py::test_independent_check_agrees;
              controlled failure: tests/test_controlled_failure.py::test_controlled_failure_replay;
              graph and links: tests/test_evidence_graph.py::test_intentional_unsupported_example_is_removed_from_final_report,
                tests/test_check_links.py::test_repository_links_all_resolve.
              These are not "my own tests" in the authorship sense: Claude Code wrote all of them.
How:          I ran the suite once (2026-12-08). Claude Code wrote and ran the tests and the
              checks, built the ZIP twice (same SHA-256) and ran it from an empty folder.
              Recomputation: js5/check_fingerprint.py and js5/check_skip_report.py share no code
              with the gate. With Claude's help: code, tests, documents and the R1–R16 review.
              I classified R1–R16 from their summaries (2026-12-13), not from the code.
              No test was written by me before reading Claude's code.
Cleared by:   me: spec v0.2 for implementation only; NARROW; production approvals refused (rule 16);
              generic work-authorization wording stays unverified; no further Greenhouse requests.
              Not cleared: any real posting, any production approval, live refresh, publishing.
Not checked:  real human authentication of an approval; that any posting is live now;
              real employer sponsorship for the 33 Greenhouse postings; a successful real
              production approval; correctness beyond the tested cases; an independent
              review of all the code; a replay of the controlled failure by me (I reviewed
              its recovery summary on 2026-12-13 and judged the TEST-only recovery appropriate).
Not claiming: eligibility, live availability, authentication, independent review, or any
              production-use approval.
Signed or withheld: WITHHELD — Sreevarshan Sathiyamurthy — December 13, 2026
              (final academic sign-off; production authorization withheld; NARROW scope)
```

## Five different approvals

These are separate, and none implies another.

| Kind | What it would allow | Current status (2026-12-13) |
|---|---|---|
| 1. Approving the **specification** | Using a spec version as the implementation specification | v0.2 approved by the author on 2026-12-07, for implementation only. v0.3–v0.7 PENDING the author's review |
| 2. Approving a **job-search proposal** | Appending postings to `output/approved_shortlist.json` (G3) | None exists. Blocked under NARROW: rule 16 refuses every production record |
| 3. Approving **live requests** | A liveness refresh against the ATS hosts (G2) or a Greenhouse description fetch | Not given. The author decided no further Greenhouse requests now (D5) |
| 4. Permission to **publish** the assignment | Pushing to the course repository and uploading to Canvas (G5) | PENDING the author |
| 5. Final **academic sign-off** | Signing SIGN_OFF.md (G4) | **WITHHELD** for production authorization, by the author on 2026-12-13 |

For the final review, start with [FINAL_SUBMISSION_READINESS.md](FINAL_SUBMISSION_READINESS.md), which records the author's 2026-12-13 decisions and what is still open. Then read [FINAL_REVIEW.md](FINAL_REVIEW.md) and the rubric status in [RUBRIC_AUDIT.md](RUBRIC_AUDIT.md). Otherwise start with [packet/brief.md](packet/brief.md), then the specification [APPROVAL.md](APPROVAL.md), the register [REGISTER.md](REGISTER.md), the recommendation [DECISION.md](DECISION.md) (Narrow) and the sign-off sheet [SIGN_OFF.md](SIGN_OFF.md) (withheld).

## Requirements

- Python 3.13 (tested with 3.13.9); standard library only at run time.
- pytest 8.4 for the tests (tested with 8.4.2).

## Commands (all offline)

Run everything from the repository root. `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider` keep the tree free of caches.

All tests:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider
```

Input verification (hashes and privacy rules of `inputs/`, no sibling projects needed):

```bash
python3 -m js5.bundle_inputs --verify
```

Fingerprint validation (independent checker on the golden vector):

```bash
python3 -m js5.check_fingerprint tests/fixtures/golden_proposal.json --expect cca6567f6639c4252e8121619dc83967cd289e77440da9dda35a00e44208eafa
```

Negative evaluation (writes `output/eval/`, then recounts it independently):

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m js5.evaluate --out output/eval
```

```bash
python3 -m js5.check_skip_report output/eval
```

The actual offline run (real clock, production mode; writes `output/runs/<stamp>/` and appends to `output/audit.jsonl`):

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m js5.offline_run
```

Labelled SEEDED/TEST demonstrations (write `output/demo/` only):

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m js5.demo
```

Controlled-failure replay, into a scratch folder outside the repository:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m js5.controlled_failure --out /tmp/js5-cf-replay
```

Evidence graph and packet links:

```bash
python3 -m js5.evidence_graph --check
```

```bash
python3 -m js5.check_links
```

Build the submission ZIP and check it in an empty folder:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m js5.make_zip /tmp/js5-submission.zip
```

## Reproducing the demos

- **The real offline run.** Its result depends on the clock. Any run after 2026-12-03T16:59:42Z defers 6 postings as `stale_evidence`, escalates 1 (`location_unknown`) and skips the same 40.
- **The demos and the controlled failure.** These use fixed SEEDED clocks, so their outcomes are reproducible. Their fingerprints depend on the sha256 of `APPROVAL.md` (rule 2): if the spec changes, the fingerprints change, but the outcomes do not.
- **The stale demo.** It uses the real clock unless `--stale-now` is given.

## Rebuild from the ZIP

1. Extract the ZIP into an empty folder with no JS1–JS4 next to it.
2. Run the commands above from that folder.
3. Expect the tests that read `.git` to skip there, because the ZIP leaves it out; `TEST_RESULTS.md` names them and gives the count.

`python3 -m js5.bundle_inputs --verify` checks `inputs/` against the manifest without the sibling projects. Rebuilding the bundle itself (`python3 -m js5.bundle_inputs`) needs JS2–JS4 next to the repository, and is not needed to run anything.

## Only for the author (never run by Claude)

- **Live refresh.** `python3 -m js5.refresh_liveness --live` refreshes liveness, after the author's explicit yes (47 GETs to two hosts).
- **Rerun on fresh evidence.** `python3 -m js5.offline_run --liveness output/refresh/<stamp>/liveness_results.json` builds a real proposal from fresh evidence.
- **Record a decision.** `python3 -m js5.approve output/runs/<stamp>/proposal.json` records the author's decision in their own terminal. Under NARROW the record is kept but does not authorize any action (rule 16).
- **Act on it.** `python3 -m js5.supervised_run --proposal output/runs/<stamp>/proposal.json` acts on the decision.
- **Pause.** Create a file named `PAUSE` in the repository root, and the supervised run defers.

## Files

| Path | What |
|---|---|
| `APPROVAL.md` | Specification, current version v0.7 (version history at the end); decisions the author supplied are in section 13 |
| `REGISTER.md` | Data governance register |
| `CONTROLLED_FAILURE.md` | Prediction (committed first) and outcome |
| `EVIDENCE_GRAPH.md`, `evidence/` | Claim-to-evidence graph |
| `packet/` | The ten packet documents |
| `DECISION.md`, `SIGN_OFF.md` | Decision (NARROW), and sign-off sheet (WITHHELD, the author, 2026-12-13) |
| `RUBRIC_AUDIT.md` | Requirement-by-requirement status against the official grading breakdown (VERIFIED / PARTIALLY VERIFIED / PENDING HUMAN JUDGMENT / BLOCKED / NOT CHECKED); not a grade |
| `FINAL_SUBMISSION_READINESS.md` | Graded requirements with points, evidence and risk; the author's approval checklist; publishing and Canvas steps |
| `AUTHOR_REVIEW_DECISIONS.md` | Claude's proposed dispositions for findings R1–R15, with evidence and tests; author decisions PENDING |
| `CONTROLLED_FAILURE_REVIEW.md` | Technical review of the controlled failure against Git history; AUTHOR REVIEW: PENDING |
| `FINAL_REVIEW.md` | Review summary for the author: decisions D4/D5, approval policy, controlled failure, the 15 findings, files needing attention |
| `SOURCES.md`, `FRICTIONAL.md`, `TEST_RESULTS.md` | AI contributions, difficulties, test results |
| `js5/`, `tests/`, `eval/`, `inputs/`, `output/` | Code, tests, evaluation cases, bundled inputs, outputs |
