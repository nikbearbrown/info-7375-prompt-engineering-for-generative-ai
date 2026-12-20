# R2 remediation record, 2026-12-20

Written by Claude (Opus 5.5) in the development session. The critique itself is
[R2-CRITIQUE.txt](R2-CRITIQUE.txt) (exact) and [R2-CRITIQUE.md](R2-CRITIQUE.md) (readable copy); neither was
changed after it was filed.

- **Aditya's instruction (2026-12-20):** "Proceed with the R2 remediation phase." He judged all 14
  findings genuine and authorized the corrections. His judgments, in his words, are in
  [packet/audit-note.md](../../../packet/audit-note.md) 9.2.
- **Restrictions he set:** no retraining; no change to the frozen model, evaluation, thresholds or
  predictions; no held-out rerun; no new agent architecture or memory mechanism; his personal
  Frictional entries, the sign-off and Memo B left to him; nothing pushed or uploaded.
- **Status words:** **resolved**; **partially resolved** (corrected, but a stated part remains);
  **acknowledged limitation** (the gap is real and is now disclosed, not closed).

| Finding | Status | What changed | Evidence | Commit |
|---|---|---|---|---|
| R2-01 dates | resolved | 39 dates corrected from the records; correction note with the commit sequence; EST and UTC labelled | gates.md "Date correction"; EVIDENCE.md line 4 | `d50035f6` |
| R2-02 loop and tool claims | partially resolved | map, plan and README describe the fixed pipeline, its single retry, the enforced permissions and the paths that bypass the loop | action-surface-map R2-02 rows; plan "As built"; README table | `fcebf4e5` |
| R2-03 Day 2 memory criterion | acknowledged limitation | stated as not built and unmet; ARCHITECTURE's scenario list corrected | evidence C14; brief 3a; README "Not built" | `fcebf4e5` |
| R2-04 controlled failure not in the audit note | resolved | casebook entry in Chapter 15's eight items; cross-references | audit-note 9.3a; pre-mortem; artifact; transfer reflection | `0b96f7f7` |
| R2-05 PM outcomes, PM-5 and PM-6 | partially resolved | PM-1..PM-10 table; PM-5 and PM-6 run as supplementary checks after R2 | audit-note 9.3b; [results.json](../../supplementary/pm5-pm6-20261220/results.json); `tests/supplementary/` | `3a4bdca1`, `0b96f7f7` |
| R2-06 data boundary | partially resolved | D6, D7, D12 reconciled with B5; D15 (stranger-run evidence) and D16 (Drive folder) added; consent confirmation recorded | data-boundary.md | `480d845e` |
| R2-07 FRICTIONAL authorship | partially resolved | authorship header: every entry so far is Claude's, and "I" there means Claude | FRICTIONAL.md header | `480d845e` |
| R2-08 "independent" check | resolved | narrowed to "independent of the summary text"; same model and rules; fixed string | brief 3; evidence C7; README status; artifact | `fcebf4e5` |
| R2-09 deliberate failure cases | resolved | CH-1..CH-5 table with keyword, untrained, model-only and workflow outcomes | README "Deliberate failure cases"; evidence challenges row | `fcebf4e5` |
| R2-10 stranger-run note | resolved | facts sourced to Aditya, 2026-12-20; note narrowed at his instruction | STRANGER-RUN.md | `480d845e` |
| R2-11 attribution | resolved | his judgments moved into a dated entry of his; "approved the cap Claude proposed" | CONTRIBUTIONS.md | `480d845e` |
| R2-12 stale statuses, banner | resolved | statuses updated; banner names option A and Reload checker; `web/dist` rebuilt | Overview.tsx; `web/dist/assets/index-DJm_AQup.js`; V-18 | `480d845e` |
| R2-13 sizes and private dependency | resolved | bytes / MB / MiB stated; dry-run's private dependency stated; overwrite warning | README; artifact; FRICTIONAL-RESPONSES | `fcebf4e5`, `480d845e` |
| R2-14 license scope and notices | partially resolved | README matches LICENSE; THIRD-PARTY-NOTICES.md generated from the packages actually bundled | [THIRD-PARTY-NOTICES.md](../../../THIRD-PARTY-NOTICES.md); scripts/third_party_notices.py | `fcebf4e5` |

## What remains (each is stated where it applies)

- **R2-02, implementation gap:** the loop never chooses a tool and has no runtime allowlist or
  memory step. The documents now say so; the code was not changed (Aditya's restriction).
- **R2-03:** Aditya's B2 criterion, Day 2 retrieval of a Day 1 observation, is unmet.
- **R2-05:** PM-5's hand comparison of the two interpretations is Aditya's. PM-10 has no prediction.
- **R2-06:** the retention period for the Drive folder is a proposal ("until grading is final")
  awaiting Aditya. The first date of Kshitij's consent is not recorded; Aditya confirmed the consent
  on 2026-12-20.
- **R2-07:** Aditya's two personal FRICTIONAL entries (his Step 5).
- **R2-14:** the dashboard's TypeScript source has no license grant. Whether to give it one is
  Aditya's decision.

## Found during remediation (not R2 findings)

- `start.sh`'s no-checker warning looked only at the default model folder and ignored
  `DAYTHREAD_CHECKER`. Fixed in `480d845e`.
- My first check of the frozen files compared the base model's snapshot `README.md` key against
  the project README and reported it as changed. Re-read: the key is
  `/base_model_files/README.md`. All 24 project files listed in `eval/FREEZE.json` match.

Verification: [VERIFICATION.md](../../../VERIFICATION.md) V-18.
