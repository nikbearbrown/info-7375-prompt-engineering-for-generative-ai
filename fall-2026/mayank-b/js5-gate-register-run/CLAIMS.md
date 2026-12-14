# CLAIMS.md: the claim-to-evidence graph

Ch15 L211-240. Each claim in the final report ([claims/REPORT.md](claims/REPORT.md)) is traced to the record that supports it and to the check that can disagree with it.

- **Drafting:** Claude Code drafted every row on 2026-12-10.
- **Edges:** whether each edge is real ("this evidence bears on this claim") is Mayank's call, in the last column.
- **Recomputation:** every number is recomputed by [scripts/recompute_claims.py](scripts/recompute_claims.py). That script reads the JSON records and counts. It imports none of the agent's code. Output: [claims/recompute.txt](claims/recompute.txt), with row keys R1–R9.

| # | Claim | Producing mechanism | Evidence (record) | Check that can disagree | Decision owner | Residual gap | Edge real? (Mayank) |
|---|---|---|---|---|---|---|---|
| 1 | The gate refused the stale approval and showed every changed field; all 63 listed postings differed | `js5.py execute` → `fresh.py` + `gate.predicate` | [runs/…f1-execute-stale/execute.json](runs/2026-12-10T09-41-32Z-f1-execute-stale/execute.json) | recompute R4 | Mayank (approved the trigger) | the builder and the check share `html_to_text`/`norm` for the text hash | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 2 | 9 of those 63 returned HTTP 404 today | `fresh.fetch_fields` | same file, `changes[].field == "status"` | recompute R4; Mayank's browser check of 5161402008 | — | 404 is the board's word; Mayank's browser check of 1 of 9: "this link is no longer active" ([notes/browser-check-mayank-2026-12-13.txt](notes/browser-check-mayank-2026-12-13.txt)) | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 3 | Every approved posting answered 200 with unchanged content at 10:03:49Z | `execute` at the effect boundary | [runs/…recovery-execute/execute.json](runs/2026-12-10T10-03-49Z-recovery-execute/execute.json) (62 requests, 0 changes) | recompute R5 | Mayank (approved) | true at that instant only; no later check | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 4 | The live run evaluated 909 and skipped 837 (92.1%); 1 escalated, 71 kept (10 approved, 61 queued) | `js5.py propose --mode live` | [runs/…recovery-live-2/evaluated.jsonl](runs/2026-12-10T09-48-26Z-recovery-live-2/evaluated.jsonl), [proposal](proposals/P-20261210T094826Z-2.json) | recompute R1, R3 | — | the rules' correctness is checked only on the 10-posting evaluation set and the unit tests | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 5 | JS5's own rules took 18 of JS4's 89 filter keeps off the list: 17 skipped (rules 3 and 4), 1 escalated (rule 6) (revised after review finding 13) | `rules.decide` rules 3, 4, 6 | same `evaluated.jsonl` | recompute R2 | — | no hand-check of the 71 keeps beyond the 10 Mayank reviewed | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 6 | The evaluation set matched 9/10 before and after the fixes; K2 failed as predicted; gate 11/11 | `js5.py eval` | [eval-locked](runs/2026-12-10T09-20-40Z-eval-locked/eval-report.md), post-fix run, [EVAL_SET.json](eval/EVAL_SET.json) (locked at CP1) | recompute R7 | Mayank (chose the set, G8) | 10 postings is too few for a rate; rule 5 never fired on a real posting (E3/E4 were skipped earlier) | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 7 | The planted lie (SEEDED) was held, not shortlisted | rule 5, "sponsors" → defer | eval E8 rows | recompute R7; `tests/test_rules.py::test_sponsorship` | Mayank (§11 interpretation 2) | one planted sentence; other phrasings untested | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 8 | Each Ch13 wrong version makes a gate test fail | `scripts/wrong_versions.py` | [claims/wrong-versions.txt](claims/wrong-versions.txt) | rerun the script | — | only the three named mutants were tried | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 9 | A real approval was refused on second use; 8 racing processes → 1 consumption | `gate.consume` (O_EXCL) | [runs/…replay-attempt/execute.json](runs/2026-12-10T10-04-07Z-replay-attempt/execute.json); `test_second_use_refused_and_race_writes_once` | recompute R6; WV3 is caught | — | single use holds per repository copy (the marker is committed); not across copies edited separately | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 10 | Both approvals name Mayank and say they were typed in his terminal | `js5.py decide`, run by Mayank | [decisions/](decisions/), [notes/f1-chat-2026-12-10.txt](notes/f1-chat-2026-12-10.txt) | recompute R8 | Mayank | `recorded_by` is a string anyone could type; who typed it is attested by Mayank, not verified by code (Ch13 L127) | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 11 | No code path applies, emails, messages or logs in; requests are allow-listed GETs | code inspection; `policy.check_url` | [src/js5/policy.py](src/js5/policy.py), [src/jsa/net.py](src/jsa/net.py); `tests/test_rules.py::PolicyTests` | `grep` for smtp/POST/requests in src/ (Mayank can rerun) | Mayank | inspection is not proof; `claude -p` is not part of this agent | not judged (Mayank judged the reviewer's findings instead, audit-note) |
| 12 | No email address in the 1,818 posting records JS5 saved | regex scan | recompute R9 | rerun | — | person names were not scanned | not judged (Mayank judged the reviewer's findings instead, audit-note) |

## Orphans

- **Removed: v0 claim 13, "The 10 approved postings are good fits for Priya."**
  - No record supports it. Mayank's approval says "write this list for me to read" (APPROVAL.md §1). It is not a judgment of fit, and nothing else in the run judges fit.
  - Keeping the sentence would have turned the gate's narrow yes into a broad claim.
  - See [claims/REPORT-v0-draft.md](claims/REPORT-v0-draft.md) line 13.
- **Narrowed: v0 claim 2, "had closed".** It became "returned HTTP 404" (row 2).
- **Narrowed: v0 claim 10, "he typed both himself".** It became "the records say so" (row 10).
- **Narrowed: v0 claim 14, "spent about 15 minutes reviewing".** Removed: the timestamps are 15 minutes apart, but review time was not measured. The fact appears only in [CONTROLLED-FAILURE.md §9](CONTROLLED-FAILURE.md), labelled as inferred.

## Evidence that supports no claim

- `runs/2026-12-10T09-44-09Z-recovery-live/` and `proposals/P-20261210T094409Z-live*`: the live build from before APPROVAL.md §12 change 2. Superseded and never decided. It is kept as a record, and no claim rests on it.

## Contradiction pass

1. **APPROVAL.md §1 vs the proposal file.**
   - APPROVAL.md §1 says each posting carries "the board's `updated_at`". After §12 change 2 it does not.
   - **Authoritative:** §12, the later logged change. §1 is left unedited by rule.
2. **REGISTER.md §2 vs the repository.**
   - REGISTER.md §2 did not list `state/consumed/`, which is committed since JS5-CP7b.
   - **Fixed at this pass:** a "Gate records" row was added to REGISTER.md §2.
3. **The F1 prediction vs the result.**
   - F1-PREDICTION says the builder "would report every item as live". The proposal shows `status: live` for all 63 ✓.
