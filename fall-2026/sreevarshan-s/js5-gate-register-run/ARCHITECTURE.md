# ARCHITECTURE.md — Job-Search Agent 5 (proposal)

- **Historical document.** This is the Phase 1 proposal, kept as written on 2026-12-07; it is PENDING review by the author. Its statements describe the state before implementation, and some planned file names differ from what was built: see `README.md` and `packet/artifact.md` for the current modules and tests. At the time: no gate, approval or supervised-run code existed.
- Drafted by Claude (Claude Code), 2026-12-07; revised the same day to match APPROVAL.md v0.2 (also PENDING).
- At the time, the controlled failure (changed-proposal fingerprint, chosen by the author) had **not been triggered**; it was triggered later (CONTROLLED_FAILURE.md Part 2). Its prediction and independent verification method are committed in `CONTROLLED_FAILURE.md` before the trigger runs (Phase 2, step 7).

## 1. Reuse from JS4 (copied into eng_job_5, not imported from eng_job_4)

JS5 must run from a clean extraction, as JS4 does since 2026-12-01, so nothing is imported from a sibling folder.

| From JS4 | Reused as | Why |
|---|---|---|
| `inputs/` + `MANIFEST.json` + `js4/bundle_inputs.py --check` | `js5/bundle_inputs.py`, `inputs/MANIFEST.json` | Standalone reproducibility with provenance |
| `js4/load_postings.py` (board/id join, string ids, https check) | logic copied into `js5/evidence.py` | Already tested on the same 47 postings |
| `output/liveness_results.json` (2026-11-30) | bundled read-only as `inputs/js4/liveness_results.json` | E1 evidence; stale, so it can only produce defer |
| `js4/liveness.py` | copied as `js5/refresh_liveness.py`, the only network module, run only on the author's yes | Refresh before the real supervised run (Q1) |
| `js4/memory.py` refuse-overwrite and lock patterns | `approvals/` (no overwrite) and `audit.jsonl` (append under lock) | Same guarantees |
| `js4/verify.py` "check without the generator's code" | `js5/check_skip_report.py`, `js5/check_fingerprint.py` | Independent checks |
| JS3 `my_label` claim labels | bundled subset `inputs/js3/claim_labels.json` (APPROVAL §12) | E3–E8 evidence (Q4) |

Not reused as evidence: JS3 score (ordering only), JS4 `entry_level_candidate` (the "Sr." defect), worker notes.

## 2. New modules (minimum)

| Module | Responsibility | Network |
|---|---|---|
| `js5/bundle_inputs.py` | Build/check `inputs/` from JS2–JS4 originals; manifest with original and bundled sha256 | No |
| `js5/evidence.py` | Load bundled inputs into one record per `(board, id)` | No |
| `js5/canonical.py` | Canonical serialization and fingerprint (APPROVAL §3) | No |
| `js5/gate.py` | Title rules, checks in APPROVAL §2.2 order, flags, outcomes, attention budget, proposal file, skip-rate report | No |
| `js5/approve.py` | Author-only approval CLI (TTY, typed fingerprint prefix and flags, clock time, no overwrite) | No |
| `js5/supervised_run.py` | Re-checks the 13 invalidity rules, executes only `shortlist_for_manual_review`, appends the audit log | No |
| `js5/check_skip_report.py` | Recomputes outcome counts from bundled files without importing `js5.gate` | No |
| `js5/check_fingerprint.py` | Recomputes a fingerprint with `hashlib`/`json` only, without importing `js5.canonical` | No |
| `js5/controlled_failure.py` | Triggers N19 in a temp folder with test approval records | No |
| `js5/refresh_liveness.py` | Copy of JS4 liveness with its host allow-list; writes a new evidence file | **Yes, on the author's yes only** |

## 3. Anticipated tests

- `test_inputs.py`: manifest hashes; code reads only `inputs/`; bundled labels equal the originals' values; no persona fields bundled.
- `test_canonical.py`: golden vector; key and posting order do not change the hash; title whitespace does not; one id change does; int id, float and non-`Z` times refused; `check_fingerprint` agrees with `canonical`.
- `test_title_rules.py`: T1–T15 (APPROVAL §7.2), including every real "Sr." and "Intern" title.
- `test_gate.py`: N1–N20, N10b, P1 (APPROVAL §7.1) with first reason and every failing check; counts sum to evaluated; score and `entry_level_candidate` never change an outcome; stale clock gives zero proposals on the real snapshot.
- `test_budget.py`: N21.
- `test_approval.py`: each of the 13 invalidity rules alone causes refusal (N22–N24); non-TTY refused; no `approved_at` argument; no overwrite; fixtures refused outside test mode.
- `test_supervised_run.py`: valid test approval writes exactly the proposed postings; any invalidity leaves `output/` byte-identical; missing record → defer; audit lines append only.
- `test_permissions.py`: no module except `refresh_liveness` imports `urllib`, `http`, `socket`, `smtplib` or `subprocess`; no `eval`/`exec`; writes only under `output/`, `approvals/` or a temp folder.
- `test_skip_report.py`: report equals `check_skip_report`; PASS/FAIL line; warning when nothing is proposed.
- `test_controlled_failure.py`: N19 as a regression test, added after the trigger's outcome is recorded.

## 4. Phase 2 implementation steps (proposed; each committed separately)

1. Bundle inputs (`bundle_inputs.py`, `inputs/`, manifest, `test_inputs.py`). Re-check JS2–JS4 are unchanged.
2. `canonical.py` and `check_fingerprint.py` with the golden vector and tests.
3. `evidence.py`, title rules and `gate.py`, with T1–T15 and N1–P1 tests written from APPROVAL §7 before the gate passes them.
4. Skip-rate report and `check_skip_report.py`; report the three runs in APPROVAL §8.3 that can run offline (evaluation set; real snapshot at the real clock). Compare with the predictions in §8.4 without changing either.
5. `approve.py` (built, tested with test records only; **not** run against any real proposal).
6. `supervised_run.py` and audit log, with N21–N24 tests.
7. Write and commit `CONTROLLED_FAILURE.md` (prediction, expected fingerprints, expected outcome, independent verification method). Then, in a separate step, run `controlled_failure.py`, verify with `check_fingerprint.py` and the before/after hashes, and append the outcome.
8. Stop for review. Then, only on the author's explicit yes: `refresh_liveness.py` (live network), a fresh proposal, the author's own approval in their terminal, and the supervised run.
