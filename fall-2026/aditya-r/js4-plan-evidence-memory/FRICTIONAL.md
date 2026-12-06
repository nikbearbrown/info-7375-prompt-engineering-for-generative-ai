# FRICTIONAL — Job-Search Agent 4

Dated entries in two parts.

- **Aditya Raj's personal retrospective** (first): in his own words. He ran the personal checks and made the decisions it describes. He wrote the entries and supplied them on 2026-12-06. At his request, Claude Code placed them here and added only the file/commit references, after checking that each one exists. The decisions they describe carry their original dates.
- **Claude Code's session notes** (entries 1–13): labeled as Claude's. They record what happened in the session, with commits. Claude did not write Aditya's experience for him.

No terminal screenshots or chat transcripts are included.

---

## Aditya Raj — personal retrospective, December 6, 2026

_Retrospective: written after the runs, on December 6, 2026, about decisions made earlier that day. The plan-review decisions were committed in `fc1f5681`, before any JS4 code; the final review is in [`review/VERDICT.md`](review/VERDICT.md)._

During plan review, I checked three Databricks IDs myself. That led me to narrow the claim to what the two dated captures showed. For the worker experiment, I wanted to see the final state, because a rejection message alone would not tell me whether both updates survived.
*Evidence:* [`review/VERDICT.md`](review/VERDICT.md) (my check and decisions); [`evidence/premortem/forced/result.json`](evidence/premortem/forced/result.json) (the forced run).

**A. Why I changed the meaning of "relisted"** _(decision at plan review, committed in `fc1f5681`)_

During plan review, I ran the read-only command in §5 of the critique against the October 30 and November 10 Databricks captures.
- **The counts:** the October response contained 902 jobs and reported 902. The November response contained 920 and reported 920.
- **The three IDs:** I checked the Amsterdam, Berlin and Aarhus new-grad IDs individually. All three were absent on October 30 and present on November 10.
- **The dates:** the employer's `first_published` dates went back to 2023 or 2025, even though all three records showed a November 2, 2026 update.

The decision was what I could fairly tell Priya from those two observations. I could say when this watch first saw each ID. I could not reconstruct whether the employer had closed a role, reopened it, or changed an existing posting.
- I modified Claude's proposal so that "relisted on the board" requires a prior positive observation, then an absence from a verified-complete board, then a later positive observation.
- I also accepted narrower wording for Ashby: "not observed in this response" when completeness is unknown.

My terminal check covered three IDs. The broader 15-ID analysis belongs to Claude.
*Evidence:* [`review/VERDICT.md`](review/VERDICT.md); the adopted plan at `fc1f5681` ([`PLAN.md`](PLAN.md) §6, §9).

**B. What I would actually tell Priya about the Notion posting** _(final check)_

I ran `sh scripts/personal_checks.sh` and compared its raw S50 output with F035 and F037 in the digest. The Notion record gave San Francisco as the location, set `isRemote` to true, set `workplaceType` to Hybrid, and included "#LI-Onsite" in the description. Looking only at the remote flag would have produced a confident answer to the wrong question: can Priya do this job from Boston? My decision was to keep "conflicting" and leave Boston eligibility unresolved.

I checked the pay claim separately. The posting gives $130,000–$150,000 and explicitly ties that estimate to San Francisco and New York. I would keep the location clause whenever I repeat that range.

This is why I count K6 as an independent check on the generator's reading of workplace information: it goes back to the fields and text that produced the claim. It still depends on the employer's own description, which contains the conflict.
*Evidence:* [`scripts/personal_checks.sh`](scripts/personal_checks.sh) (check 1); F035 and F037 in [`out/runs/20261206T205828Z_digest/digest.md`](out/runs/20261206T205828Z_digest/digest.md).

**C. What convinced me the pay verifier could catch an error** _(digest choice at plan review, `fc1f5681`; experiment checked at final verification)_

I chose a fixed-template digest with zero Claude digest calls because I wanted to change one salary figure and see exactly how the checker responded. I ran the same verification command on the clean digest and on the labeled planted copy.
- **Clean run:** 158 facts, zero failures, three items flagged for human review.
- **Planted run:** failed on F037 alone. The altered claim said $130,000–$190,000, while the source quote still said $130,000–$150,000.

That comparison is why I count K8 as an independent check on salary transcription. It caught a $40,000 overstatement even though the surrounding sentence still looked plausible. Claude wrote the generator and the verifier, and both use the same employer source. My conclusion is limited to the discrepancy I saw the checker catch.

ChatGPT also spotted a separate traceability issue: the demonstration write-up named the November capture, while F037 cited December. I asked for that reference to be checked and corrected. The salary experiment and the documentation correction have different authors and different evidence.
*Evidence:* [`evidence/planted/PLANTED.md`](evidence/planted/PLANTED.md); [`evidence/planted/planted/REPORT.md`](evidence/planted/planted/REPORT.md) (withheld); the correction is recorded in [`review/VERDICT.md`](review/VERDICT.md) under *Final review*.

**D. How I judged the two-watcher experiment** _(prediction adopted before implementation, `fc1f5681`; result checked at final verification)_

Before implementation, I adopted P1 from Claude's premortem. My prediction was that if both watchers read v1, Greenhouse wrote first, and Ashby then tried to save its work from v1, Ashby's stale write should be rejected. I wanted to inspect the final state, because a rejection message alone would leave one practical question unanswered: did both watchers' work survive?

In my terminal, the forced-run evidence showed:
- the rejection `('W-AB', 1, 2)`;
- a v2 hash prefix of `d21ff8bdd25eb5ad` both before and after the rejected attempt;
- Ashby then writing v3, based on v2;
- S50 present in v3, with the 75 Greenhouse absence observations still there.

I also inspected the unprotected control, which reported `final_contains_gh_update: false`. Seeing the protected and unprotected outcomes side by side gave me a reason to accept the result. I inspected the saved experiment using Claude's script. The overlap was deliberately forced in a sandbox; the live watchers did not naturally collide.
*Evidence:* [`PREMORTEM.md`](PREMORTEM.md) (*Aditya's changes*, *Observations*); [`evidence/premortem/control_last_writer_wins/result.json`](evidence/premortem/control_last_writer_wins/result.json).

**E. Why I accept amendment A1 after the run** _(final check)_

I reviewed PLAN.md §12 during my final terminal check.
- **What happened:** Claude's first live run selected Databricks ID 6865698002 as its "currently listed" calibration example, because it had appeared on November 10. Its endpoint returned 404 on December 6, and the plan correctly skipped R5.
- **What it exposed:** a dependency in the original plan. At the point where the plan needed a current example, it had only an older observation.

I accept A1 because it moves calibration after the current board capture, which gives the check a source for its premise. Keep the failed first run visible, and record that Claude proposed and applied A1 and that I accepted it afterwards. I reviewed the run record; Claude made the live requests. The run checked 30 of 211 Databricks absence candidates at their endpoints. I would report the results for those 30 and leave the other 181 unresolved.
*Evidence:* [`PLAN.md`](PLAN.md) §12; [`out/runs/20261206T205449Z_live/report.json`](out/runs/20261206T205449Z_live/report.json) (failed E8) and [`out/runs/20261206T205652Z_live/report.json`](out/runs/20261206T205652Z_live/report.json) (A1: 30 checked, 181 not).

**F. Why I kept F124 visible despite the overall PASS** _(final check)_

My clean verification run returned PASS and also printed NEEDS_HUMAN_READ for F124, F149 and F157. F124 matters for a job-search agent. The generator reported that its scan found no work-authorization statement for posting 8760167002, while the verifier's broader scan flagged citizenship and clearance language. A user reading only the overall verdict could easily miss the qualification.

My decision is to preserve F124 as a documented generator miss and retain the human-review flag in the report.
- **What I personally verified:** that the verifier raised the flag.
- **Not my finding:** the identification of the employer's wording belongs to the saved source and Claude's analysis.
- **What I will not do:** make an eligibility recommendation from the generator's silence.
- **If I change the rule later:** I would test it on both a genuine requirement and on unrelated uses of "authorization" or "citizenship" before trusting the change.

*Evidence:* [`out/runs/20261206T205828Z_digest/REPORT.md`](out/runs/20261206T205828Z_digest/REPORT.md) (PASS plus 3 flags); [`README.md`](README.md), limitation 1.

---

---

## 2026-12-06 — Claude Code session notes (planning stage)

**1. Where my work actually was**
- *Expected:* a course checkout in the JS4 folder.
- *What happened:* the JS4 folder held only the four assignment PDFs. The up-to-date checkout was the JS3 one (`Job Search Agent 3/course-repo`). It was clean, `main` included the JS3 merge `75d89d06`, and the local branch `aditya-r/js3-filter-tool-score` was at `a87097d`.
- *What I did:*
  - fetched `origin`, which had moved to `10292a07`;
  - confirmed that the JS2 and JS3 folder trees are identical at `a87097d` and at `10292a07`;
  - created a worktree of the same repository at `Job Search Agent 4/course-repo` on `aditya-r/js4-plan-evidence-memory`. The JS3 checkout was left as it was.
- *Checked:* all five capture body hashes and four inherited-file hashes recomputed equal to their manifests.

**2. The data contradicted two easy assumptions**
- **"New" means new.** Databricks `6866549002` (Amsterdam) is absent from the complete Oct 30 capture and present on Nov 10, but its `first_published` is 2023-09-01. So PLAN v1 splits "new to the watch" from "published by the employer".
- **"Sponsor" means sponsorship.** Every top hit was "executive sponsors" or "C-suite-sponsored". A narrower scan found no work-authorization statement in any of the 15 shortlisted postings. That says nothing about postings the scan's patterns miss.
- **S50 is remote.** The Ashby record says `isRemote: true` and `workplaceType: "Hybrid"`, and the text says "#LI-Onsite". The inherited parser drops both fields, so JS3 never saw the conflict.

**3. PLAN v1 committed alone (`f5a8711d`)**
- Committed before any other JS4 file, so that the plan's precedence is visible in history.
- Corrected before that commit: E8 and the §5 walk disagreed about which id the reconnaissance would use. Both now say an id listed on Oct 30 and absent on Nov 10.

**4. A validator I could not run**
- `AGENTS.md` asks for `scripts/validate_course.py` before handoff. It needs the whole course tree (`course.json` and 15 week folders), and this checkout is sparse.
- I applied the rules that concern this folder by hand instead: no non-Python implementation files, `.py` files parse, markdown links resolve. The full validator was **not** run.

**5. The review found the plan claiming more than its evidence (review committed with this entry)**
- *Expected:* the fresh reviewer to find gaps in the edge conditions.
- *What happened:* its strongest finding came from data I had already looked at. I used Amsterdam `6866549002` in v1 as an example of "new to the watch, not newly posted". The reviewer showed that 15 ids were absent from the complete Oct 30 capture and back on Nov 10, all updated after Oct 30. So v1's "not newly posted" and its "closed" state both say more than one observation can.
- *What I did:*
  - re-ran each observed claim with my own script; all held;
  - marked where the reviewer overstated: v1 is silent about `closed_confirmed`, it does not call it terminal; "very likely reopened" is an inference;
  - drafted Δ1 as a separate file and diff, leaving `PLAN.md` at v1;
  - Δ2 is proposed but not drafted.
- *Learned:* I picked the counterexample out of the captures myself, and still wrote the conclusion it contradicts. Having the data was not enough. The rule had to be phrased as an observation.
- *Open:* whether the Greenhouse per-job endpoint returns 404 for a temporarily absent posting. Untested: the network is not allowed before Aditya's verdict.

**6. Aditya's verdict changed my proposal, not just approved it (plan v2 committed with this entry)**
- *What happened:* Aditya modified Δ1.
  - **"First observed by this watch"** replaces my vaguer "new to the watch".
  - **"Relisted"** applies only to an evidenced present → verified-absent → present sequence.
  - **A per-job 404** is only an observation of that endpoint at T.
- *Also:* he accepted Δ2 with a qualification ("not observed in this response"), chose a deterministic digest with zero Claude calls, and adopted P1 as his own prediction.
- *His check:* he ran §5's command himself. His output matched the prediction (902 = 902, 920 = 920, and the three ids absent on Oct 30). VERDICT.md attributes to him only what that output shows. The 15-id claim stays mine. PLAN §11 adds an exhaustive check as code.
- *What his wording fixes in my Δ1 draft:* the draft fired `relisted` after "any absence or 404 observation". That includes an Ashby response whose completeness cannot be verified, and a 404 from a different endpoint. Neither is board evidence of an absence. His rule names the board observations it needs. (I first wrote here that Δ1 would have called his three ids `relisted`. That was wrong: memory records absences only for ids it has seen, so they would have been `new_to_watch`. Corrected before commit.)

**7. Building it: tests that were wrong, and one that found a real bug (`67fd5709`)**
- *Real bug:* I keyed captures by body sha256. A synthetic test with the same jobs on two days collapsed two observations into one ("already ingested"). A real board that does not change between runs would do the same. Captures are now keyed by `capture_id` = sha256(file, observed time, body hash).
- *My tests were wrong twice:*
  - the seeded run must exit 3, not 0, because the deliberate 404 board is unavailable (PLAN §7);
  - a test selected the board-baseline line instead of the Oct 30 → Nov 10 line.
  Both are corrected and listed in the commit message. The tests-first commit `49d69519` is unchanged in history.
- *Checked:* 57 tests passed; the mutation check caught M1–M9.

**8. First live run (`20261206T205449Z_live`): my plan read old memory as current**
- **E8 failed.** The "listed" calibration id `6865698002`, taken from the Nov 10 capture, returned **404**. The live Databricks board made seconds later (845 = 845) does not contain it.
- **The absent id `7011263002` returned 200** and is back on today's board: a real present → absent → present sequence.
- *What I did:* followed the plan (R5 skipped) and logged amendment A1 in PLAN §12 before using it.
- *Unexpected help from the verifier:* a digest built from seeded-only memory now **fails** verification against the folder, because the verifier finds the newer capture on disk. The tests now use a seeded-only root, and a new test keeps that rejection as a property.

**9. Amendment A1 in use (`20261206T205652Z_live`)**
- **Calibration:** `8091041002`, present in today's capture, returned 200 with the same id, so E8 passed.
- **R5:** 211 Databricks candidates, watchlist first. 30 checked, **all 30 returned 404**; 181 not checked (budget).
- **"Fresh is not true" is authentic:** `6865698002` was "observed present" in memory v0005 (Nov 10), and its endpoint returned 404 today.
- **Not exercised:** I had expected some candidates to return 200 ("reachable but unlisted"). None of the 30 did. The two-recon-id case `7011263002` (200) is a relisted posting, not an unlisted one.

**10. The checker caught what the producer missed**
- The verifier's broader authorization scan flagged `8760167002` (U.S. Public Sector FDE): "citizenship and eligibility for a U.S. government secret clearance are required". My narrow generator scan said "no statement found by this scan".
- For a persona whose visa status is unstated, this is the most consequential miss in the run. It is visible only because K7 uses a different vocabulary.
- **Not fixed.** Changing the generator now would be a new rule with no new evidence to judge it. Recorded as limitation 1 in the README.
- The other two flags are false friends of the broader scan: EEO boilerplate ("regardless of … citizenship") and "authentication, authorization" in a software-security sentence.

**11. Reproducibility gap found by my own check**
- `offline` first verified a seeded-only digest against the whole folder. After the live run, that correctly failed, because newer evidence exists on disk.
- `offline` now replays in a seeded-only temporary root and re-verifies the committed results against the real folder.
- Result: `ALL_OK: true`. v1–v3 reproduced after removing time fields; the committed digest re-verified PASS and regenerated identically below its timestamp line.

**12. `validate_course.py`: exit 1, none of it mine**
- Ran in a temporary full worktree of this branch. All 15 lessons and the integration suite passed.
- The 84 failure lines are course glossary links and three other students' folders. 0 lines name `aditya-r`.
- My first attempt silently checked out nothing, because I had hidden the output of `git sparse-checkout set`. Seen and redone. Output saved in `evidence/validate_course/`.

**13. Final packaging (after Aditya's final review)**
- **The source reference:** at Aditya's request, I checked the F037 source reference that ChatGPT had flagged.
  - The verifier opens the file the fact line cites, the Dec 6 live Notion capture. `PLANTED.md` named the Nov 10 capture, because I had hard-coded that path in `js4/run.py`.
  - Fixed by parsing the cited file with the verifier's own pattern. After regenerating, `git diff` showed only that one line of `PLANTED.md` changed: no digest, verdict or report changed, so Aditya's checked results stand.
- **Recorded:** his decisions (A1 accepted after the fact, F124 kept as a documented miss, K6/K8 counted within scope) and his signed sign-off.
- **Correction to entry 12:** the validator run at `0ab81956` was not a full-tree run. Its non-cone sparse patterns left the student folders partly checked out, so the "84 lines" covered part of the tree only.
  - **Full run:** I re-ran at `39a19c97` with sparse checkout disabled (every student folder present): exit 1, 15/15 lessons and the integration suite OK, 184 failure lines, **0** in `fall-2026/aditya-r`.
  - **Corrected:** the README and `evidence/validate_course/` now show the full run.
