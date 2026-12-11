> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# FRICTIONAL-FACTS.md: dated facts for writing FRICTIONAL.md

These are facts only, taken from commits and files. There are no feelings or reflections here: those are Tushar's to write. Times are given in EST, with UTC in brackets. The build-through-recovery commits fall on 2026-12-08 EST (2026-12-09 UTC). The two 2026-12-09 EST commits are named in the git log.

## 2026-12-08 (EST)

| Time EST [UTC] | Fact | Commit / record |
|---|---|---|
| 22:24 [12-09 03:24Z] | APPROVAL.md committed before any JS5 code. It includes the prediction that unchanged G5 may miss ≥ 1 of 7 Notion restrictions | `ee1a32ae` |
| 22:40 [03:40Z] | Sponsorship evidence sheet committed (Claude Code co-authored, read-only extract) | `3f16e448` |
| 22:40 [03:40Z] | REGISTER.md and the frozen sponsorship labels committed, before any code | `b3da3ac6` |
| [04:10:48Z] | Phase B suite: 55 passed | `evidence/test-runs/js5-phase-b-suite.txt` |
| 23:12 [04:12Z] | Gate build committed (Claude Code co-authored). BUILD-NOTES records CONFLICT-1: APPROVAL.md said the 20 gone postings all failed G1 or G2, but 6717520 and 7913700 first fail G3 | `ba68c179` |
| 23:12 [04:12Z] | Evaluation manifest frozen and committed alone | `256b8755` |
| 23:13 [04:13Z] | First attempt committed. Decisions 8/9/5/2; skip 16/24; target 15/16 as scored (C21 scorer defect); no unsafe allows. G5 missed 7/7 (prediction right); the check caught 7/7. The check falsely escalated the valid-sponsorship control (a split after "U.S.") and Stripe 8177513 (BIN/Visa). The 20-gone group was not run | `7983e94b` |
| 23:36 [04:36Z] | APPROVAL-AMENDMENT-1 committed before any fix. It fixes G5 and the check, fixes the C21 scorer, runs two natural gone cases, rejects the BUILD-NOTES item 3 location exception, and names five live picks (drops 8243617 and 85947779) | `a95cb2c1` |
| [04:42:24Z] | Recovery run `rec20261209T044224Z`. The first attempt's ignored outputs were moved to `out/archive/` | `evidence/recovery/RECOVERY.md` |
| [04:43:35Z] | Recovery suite: 85 passed, build `e1b5834d` | `evidence/test-runs/js5-recovery-suite.txt` |
| 23:43 [04:43Z] | Recovery committed. G5 and the check match labels 10/10 and 50/50. The C21 rerun is correct. Both natural gone cases reach `status_gone` but also fail eligibility. 7292520 escalates. The optional 24-case rerun had 3 runner ID-collision errors (C09, C10, C21), recorded and not re-attempted | `0973fc26` |
| 23:55 [04:55Z] | RECOVERY-REVIEW committed: R1–R4 accepted with limits; "Not checked" list; the 3 rerun errors accepted as recorded | `280514f9` |

## 2026-12-09 (EST)

| Time EST [UTC] | Fact | Record |
|---|---|---|
| 12:43:06 [17:43:06.54Z] | Live packet `js5-live-amend1` r1 prepared at commit `280514f9`, build `e1b5834d`. Fingerprint `da676ddd…`; machine decision `allow`; all five postings sponsorship-silent with the label | `evidence/live-run/packets/js5-live-amend1-r1.json` |
| 12:43:06 [17:43:06.74Z] | Packet shown at the terminal prompt, session `review-2026-12-09` | `evidence/live-run/review-sessions/review-2026-12-09.json` |
| 12:50:53 [17:50:53.15Z] | Entered `APPROVE f724adeb…`. That is the sha256 of the JS4 day-2 Stripe raw listing, not the fingerprint. Recorded as `later`, not executable; 466.4 s of review. No approval, no execute, no file written | `evidence/live-run/decisions/…bc2bf8.json` |
| [18:17:22Z] | Claude Code copied the three live records to `evidence/live-run/` (byte-identical; 0 home-path redactions) | `evidence/live-run/MANIFEST.json` |
| afternoon | Claude Code reran the suite (85 passed) and `build-hash` (`e1b5834d…`, 62 files), and recomputed the fingerprint (matches) | CLAIM-EVIDENCE.md rows 20, 22 |
| afternoon | Claude Code found 28 tracked JS2/JS3/JS4 files with the home-folder path (14/6/8) and 0 in JS5. REGISTER.md lists only JS2 plus a JS3 `out/` summary, and its "recon flagged 10" has no record | REGISTER-REVIEW.md G3; CLAIM-EVIDENCE.md orphan |
| afternoon | Claude Code found that the deferral case 7981587 was never run through the gate (0 occurrences in the manifest and results) | REGISTER-REVIEW.md G8 |
| afternoon | Claude Code found that `_block_network` covers only `python -m agent.gate`, and that a new `--session` ID resets the attention budget | AUDIT-NOTE.md P1, P4 |
| afternoon | Drafts written for Tushar's review | SOURCES.md |
| afternoon | Tushar's decisions: apply all eight register additions (labels are Tushar's own classification; the 28 tracked files stay unedited because JS2–JS4 are already submitted; commit `evidence/live-run/`); make no second live attempt; remove the combined target-block figure and the JS3 background count; correct the BUILD-NOTES network wording; the audit reviewer is a fresh Claude Code session | REGISTER.md Changelog; SOURCES.md |
| 14:54:59 [19:54:59Z] | Stripe 7981587 run through the gate as a post-freeze synthetic-test case, build `e1b5834d` before and after. Machine decision refuse (G1, G3 eligibility), with `sponsorship_ambiguous` (escalate) recorded; nothing written | `evidence/register-deferral/` |
| 14:59:41 / 14:59:51 [19:59Z] | Two commits: the audit predictions alone (`90f7d1f2`), then everything else (`5259c166`) | git log |
| after 15:00 | A fresh Claude Code session reviewed the folder read-only and wrote [REVIEW-2026-12-09](evidence/review/REVIEW-2026-12-09.md): 17 findings (2 high, 9 medium, 6 low). It had seen prediction topics P1, P3, P4, P5 and P8 through other documents before reading the predictions | REVIEW-2026-12-09.md, "Contamination" |
| after the review | Tushar's verdicts (proposed by Claude chat, reviewed and confirmed by Tushar): F02 false positive (timing), F12 partly false positive, F11 partly genuine, all others genuine. Decision: Narrow (draft; confirmed 2026-12-10) | AUDIT-NOTE.md "My verdicts"; DECISION.md |
| 15:49:45 [20:49:45Z] | Post-freeze F01: 8243617 `allow` (the gate was fooled by a keyword-only posting); 8089353 refused for score below threshold | `evidence/post-review/f01-keyword-only/` |
| 15:50–15:51 [20:50–20:51Z] | Post-freeze F10: 955 live day-2 postings assessed, 14/935/5/1, skip 941/955; 940 of 941 skips carry a JS3 filter reason | `evidence/post-review/f10-day2-sweep/` |
| afternoon | Post-freeze F05: 12 new tests (`packet_tampered`, `approval_mismatch`, `url_out_of_scope`, execute-path expiry), all pass; no code changed | `tests/test_claude_post_review.py` |
| 15:52:43 [20:52:43Z] | Post-freeze F11: 24 cases rerun in a fresh workspace, 24 executed, 0 errors, 16/16 with the amended scorer. A first attempt of the script lacked `labels/` and is kept | `evidence/post-review/f11-rerun-24/` |
| 16:03:27 [21:03:27Z] | The review, the verdicts, the post-freeze runs and the fixes committed | `bf8ea78d` |

## Open items Tushar may want to write about (facts, not conclusions)

- The live review did not produce an approval. Tushar decided on no second attempt in JS5 (2026-12-09). The draft decision is Narrow.
- `evidence/live-run/` was committed on 2026-12-09 by Tushar's choice; after review F08, REGISTER.md classes it as personal.
- What Tushar accepted, modified or rejected from Claude Code. The record shows these:
  - rejection of BUILD-NOTES item 3's location choice (`a95cb2c1` §4);
  - the correction of the "G1 or G2" claim after Claude Code's CONFLICT-1;
  - acceptance of R1–R4 with limits (`280514f9`);
  - the eight register additions accepted with three changes (`5259c166`);
  - the combined target-block figure and the JS3 background count removed (`5259c166`);
  - the review verdicts above.
