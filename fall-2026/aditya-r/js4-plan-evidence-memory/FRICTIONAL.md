# FRICTIONAL — Job-Search Agent 4

Dated entries. **Claude Code's session notes** are labeled as Claude's. They record what happened in the session, with commits. **Aditya's entries** are his own words, added by him. Claude does not write his experience for him.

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
