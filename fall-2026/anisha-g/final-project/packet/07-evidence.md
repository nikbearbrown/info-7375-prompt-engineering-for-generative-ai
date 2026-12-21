# 07 · Evidence: exact commands and observed results
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it. Times are IST on 2026-12-21. "Who ran it" comes from the session and the commit messages.*

## A. Live runs (real network, public endpoints, GET only)
| Command | Who ran it | Observed | Saved in |
|---|---|---|---|
| `python3 -m js4.run --run dec21 --no-claude` (06:20, first try) | Claude Code | **crashed at S3**: `logs/` missing in the new folder | [logs/BUG_logs_dir_dec21.txt](../logs/BUG_logs_dir_dec21.txt), which says: "Fresh-copy bug found" |
| same, after the fix (06:21) | Claude Code | 5/5 boards ok; 120 new, 1,599 still listed, 407 missing; 35 gone by HTTP 404; memory v4 → v5; then **crashed at S11** (memory versions not copied) | [out/dec21/digest.json](../out/dec21/digest.json), which says: "\"gone_confirmed\": 35"; [logs/BUG_logs_dir_dec21.txt](../logs/BUG_logs_dir_dec21.txt), which says: "Second fresh-copy bug" |
| `python3 tools/recount_files.py dec21` | Claude Code | recount from saved files: 0 mismatches; a planted digest (`new: 99`) caught | [out/dec21/digest_check_v13.json](../out/dec21/digest_check_v13.json), which says: "mismatches" |
| `python3 -m js5.approve --run dec21 --approver Anisha` | **Anisha** | 4 postings, all live; my approval → gate **REFUSE** | [out/dec21/gate_decision.json](../out/dec21/gate_decision.json), which says: "\"decision\": \"REFUSE\"" |
| `... --only greenhouse:stripe:8194291` (06:27 and 06:31 before the fixes; 06:43:08 and fresh 06:44:47 after, each confirmed by typing the shown fingerprint) | **Anisha** | gate **APPROVE** each time | [out/dec21/gate_decision_narrowed.json](../out/dec21/gate_decision_narrowed.json), which says: "\"decision\": \"APPROVE\"" |

| The demo, take 1 (08:02–08:04) and take 2 (08:10–08:12, the recording): `js5.approve`, `tools/final_trigger.py`, `tools/final_recover.py`, `js5.approve` | **Anisha** | take 1: I typed REFUSE, my 06:44:47 approval was revoked, recovery REFUSE, fresh approval not entered; take 2: APPROVE 08:10:15 → revoked → REFUSE → fresh APPROVE 08:11:35 | [../demo/DEMO.md](../demo/DEMO.md), which says: "take 2"; [state/revoked.jsonl](../state/revoked.jsonl), which says: "2026-12-21T08:10:15+05:30" |

## B. Fixture and saved-file output (no network)
| Command | Who ran it | Observed | Saved in |
|---|---|---|---|
| `python3 -m js5.evaluate --run dec13 --set dev` | Claude Code | dev set: agree 17/20; agent kept 2 I must skip | [out/eval/dev/result.md](../out/eval/dev/result.md), which says: "**Agreement:** 17/20" |
| `python3 -m js5.evaluate --run dec21 --set heldout` | **Anisha** | held-out set: agree 10/12; agent kept 1 I must skip, skipped 1 I would keep | [out/eval/heldout/result.md](../out/eval/heldout/result.md), which says: "**Agreement:** 10/12" |
| `python3 -m unittest discover -s tests -t .` and `python3 tools/run_wrong_versions.py` | Claude Code | 30 tests OK (14 gate, 4 claim check, 5 my failure cases, 7 for review fixes #1/#2, which failed 7/7 before the fix); 10/10 wrong gate versions caught, each named | [logs/final_tests_after_fixes.txt](../logs/final_tests_after_fixes.txt), which says: "Ran 30 tests" and "10 of 10 wrong versions caught" and "must-skip list ignored"; [logs/review_fixes_before.txt](../logs/review_fixes_before.txt), which says: "FAILED (errors=7)" |
| `python3 tools/final_trigger.py` (constructed; run at 06:28 before the fixes, and again at 06:43:17 after) | **Anisha** | checker: 1 CONTRADICTED; gate on the changed copy: REFUSE; my 06:43:08 approval revoked | [out/failure/claims/graph.md](../out/failure/claims/graph.md), which says: "CONTRADICTED"; [out/failure/gate_on_constructed.json](../out/failure/gate_on_constructed.json), which says: "\"decision\": \"REFUSE\"" |
| `python3 tools/final_recover.py` (06:29 before the fixes: the gate said APPROVE and only a printed line asked for a fresh yes, review finding #2; again after) | **Anisha** | checker: 1 SUPPORTED, 0 contradicted; gate **REFUSE**: approval revoked | [out/failure/recovered_claims/graph.md](../out/failure/recovered_claims/graph.md), which says: "SUPPORTED"; [out/failure/recovered_gate.json](../out/failure/recovered_gate.json), which says: "was revoked at" |

## C. Model output
- **No Claude call was made in any final-project agent run** (`--no-claude`). The only model output is the review (see the audit note).

## D. Code inspection (what the code says, not what it did)
- The policy refuses anything but GET on 2 hosts: [js4/policy.py](../js4/policy.py), which says: "only GET (read-only) is allowed".
- The claim checker imports nothing from the report writer: [js5/claimcheck.py](../js5/claimcheck.py), which says: "separate code from js5/report.py".

## D2. Clean clone (Anisha, about 07:03–07:04 IST)
- From a fresh sparse clone of GitHub: 30 tests OK, 10/10 wrong versions caught, held-out 10/12, recovery REFUSE (revoked): [logs/clean_clone_0703_IST.txt](../logs/clean_clone_0703_IST.txt), which says: "Ran 30 tests in 0.025s" and "GATE on the recovered shortlist: REFUSE".

## E. Human observation
- My blind labels: [eval/heldout/candidates.md](../eval/heldout/candidates.md), which says: "Customer Success Operations Analyst"; frozen in [eval/heldout/candidates.frozen.sha256](../eval/heldout/candidates.frozen.sha256), which says: "candidates.md".

## What this sample can and cannot show (facts)
- 20 dev + 12 held-out postings out of about 1,700 listed. Of the 12 held-out, 1 was a filter keep (the rule asked for up to 4; only 1 existed outside the dev set). The held-out set shows **where the filter fails**; it is too small to estimate an error rate.
