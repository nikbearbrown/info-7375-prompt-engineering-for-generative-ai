# Audit findings: final-project evidence packet (nishant-u)

I based every finding on the 17 files you pasted. I could not see code, tests, git history or the run folders. Where a finding depends on git or code, I say what command would settle it.

---

## A. Claims the evidence contradicts or does not support

**A1. Claude Code did approve and apply, but the packet says it didn't.**
- **Where:** `packet/action-surface-map.md`, Final project update, last bullet ("It did not approve, apply or push"). Also the JS5 row "Claude Code's shell", which says standing instructions forbid approving and applying.
- **What's wrong:**
  - In the dry run (`CONTROLLED-FAILURE-FINAL.md` § What the dry run showed), Claude Code typed an approval and ran `apply` twice.
  - Claude Code ran the SIMULATED `apply` at 04:49:30Z (§ Results, step 3).
  - `packet/evidence.md` credits the SIMULATED recovery, including its apply at 04:59:51Z, to Claude Code.
  - DELIBERATE-FAILURES F10 records a fixture approval "under the approver name the gate requires".
- **Why it matters:** The statement is false unless it is limited to the real `approved/` root, and it doesn't say that. It also shows the typed-name control already being used by something other than Nishant U, in sanctioned fixtures.

**A2. The "genuine fits" table lists postings that Nishant U refused as not fit on the same day.**
- **Where:** `EVALUATION-FINAL.md`, "Genuine fits — development and known cases".
- **What's wrong:**
  - The table lists `faire:8396231002`, `instacart:7778693` and `faire:8660923002` as fits that the agent keeps.
  - At 04:38:56Z on 2026-12-18, Nishant U refused all three as "Requires more than 3 years" (`CONTROLLED-FAILURE-FINAL.md`, batch table).
  - Almost every row is a "Senior" or "Staff" role. Under `RUBRIC.md` ("more than 3 years … not fit"), most of them are probably not fit at all.
  - The source column is JS3's `my_relevant=yes`, which is a different and older standard than the rubric.
- **Why it matters:** The section is offered as the only evidence of how the agent handles fits. Under the current rubric these rows are mostly wrong keeps, which is evidence against the agent. Only F4 is a fit by the rubric.

**A3. Two postings with the same title: one refused as too senior, the other approved twice.**
- **Where:** `CONTROLLED-FAILURE-FINAL.md`, batch table, and § Results step 7.
- **What's wrong:**
  - `faire:8660923002` and `faire:8618124002` are both "Senior Applied ML/AI Scientist - Search". `packet/artifact.md` already flags them as possibly the same opening.
  - 8660923002 was refused for requiring more than 3 years.
  - 8618124002 was approved in `d-2026-12-17-01` and again in `d-2026-12-18-01-SIMULATED`.
  - Both decision records have empty `opened_keys` and `views`.
  - 8618124002 also carries the known contradicted sponsorship claim (artifact.md: every faire row on d-02).
- **Why it matters:** Either the review page showed different years text for two identical titles, or the approval broke the rubric. Nothing records what the page displayed for these keys; only `page_fingerprint` is kept. This repeats JS5 finding A1 (approving without reading), and no new acknowledgment records it.

**A4. CONTRACT-FINAL was not "before any new code".**
- **Where:** `CONTRACT-FINAL.md` header; `README.md` ("committed before any new code").
- **What's wrong:** In README's own commit list, `0b41e182` (the contract) comes after these code commits: `43e1f3f4` (capture code), `9b3c8ce0` and `5f13f61d` (kit code), and `51db9ed4` (changes to `hand_labels.py` and `make_split.py`).
- **Why it matters:** A dated claim about order, given as gate evidence, is false as written. At most it is true of features A to E.

**A5. The live re-check can be satisfied without any live request.**
- **Where:** `README.md` What it is ("only if every posting in it is still live and unchanged at that moment"); `packet/plan.md` final update; `packet/gates.md`.
- **What's wrong:**
  - The real `apply` command accepts `--recheck-replay <manifest>`.
  - `agent5.replay_fallback --nothing-gone` builds a manifest that reports every posting as unchanged.
  - That combination passed on 04:59:51Z.
  - No document says that replay mode is refused outside a snapshot root.
- **Why it matters:** As far as the packet shows, the effect can happen in the real root with no live check. The "live at that moment" claim needs a code guard, a test for it, or a narrower wording.

**A6. The claim that the live text matched rests on the absence of a field.**
- **Where:** `CONTROLLED-FAILURE-FINAL.md` § Results ("no `note`, so the title, location and text were compared"), step 5.
- **What's wrong:** "Text was compared" is inferred from `note` being absent. No test or code excerpt shows that `same` requires a successful text comparison, as opposed to skipping text when `content` is missing or empty.
- **Why it matters:** This is the only evidence against the "every Greenhouse posting shows `changed: text`" risk. The inference needs a test that fails when text is absent.

**A7. "The endpoint does return 404 for closed postings" goes further than the evidence.**
- **Where:** `CONTROLLED-FAILURE-FINAL.md` step 8, SIMULATED column.
- **What's wrong:** The r7 404s show only that the endpoint returns 404. JS5's own Gap Account lists "whether a 404 means 'closed' or just 'moved'" as unresolved.
- **Why it matters:** The final packet quietly reverses an acknowledged structural gap.

**A8. "Labelled blind" is overstated.**
- **Where:** `README.md` item E; `packet/plan.md` H4.
- **What's wrong:**
  - The kit showed company names (`EVALUATION-FINAL.md` Limits).
  - Group C came from development memory.
  - Claude Code had written and scanned the 35-posting kit, which includes the 20.
  - No transcript backs RUBRIC.md's "claude.ai … added no rules".
- **Why it matters:** The labels were blind to ids and agent output, not to source. Say exactly what was hidden.

**A9. The JS5 transfer reflection credits the wrong mechanism, and it is still uncorrected.**
- **Where:** `packet/transfer-reflection.md`, The decision: "the per-job 404 check caught a closed posting I had approved".
- **What's wrong:** `packet/gates.md` says the refusal came from a fingerprint mismatch "over-determined by `last_seen`" and "did not prove that a posting had left". The 404 came from the run's checks, not from anything at apply.
- **Why it matters:** The ship/narrow decision of record leans on this claim. The final packet re-presents that page without a correction note, unlike the brief, plan and gates pages.

---

## B. Contradictions between documents (stale text)

**B1. The controlled failure is called "not yet run" after it ran.**
- **Where:** `README.md`, "Where each required artifact is" table; `packet/transfer-reflection.md`, final Records line.
- **Contradicted by:** README § What ran; `CONTROLLED-FAILURE-FINAL.md` status line.

**B2. The artifact page says no shortlist has been approved in the final project.**
- **Where:** `packet/artifact.md` final update: "No shortlist has been approved in the final project yet."
- **What's wrong:** `approved/d-2026-12-17-01.md` was written at 04:46:21Z (commit `bc15696e`).
- **Why it matters:** The artifact page names the wrong usable output.

**B3. Gates says nobody has confirmed the per-job text, then reports that it matched.**
- **Where:** `packet/gates.md` final update, first bullet, contradicted by its own last bullet and by CONTROLLED-FAILURE-FINAL § Results.
- **Also:** README's sign-off facts say "never been checked against a saved per-job body". That is literally true, but it omits that 2 live bodies were compared against the list text.

**B4. Review-page records are said not to exist, and to stay on the laptop.**
- **Where:** `packet/data-boundary.md` final table: "none exists yet" and Access "laptop".
- **What's wrong:**
  - Three page decisions exist: the refusal of 6, `d-2026-12-17-01`, and `d-2026-12-18-01-SIMULATED`.
  - The real ones are committed (`35ef599d`, `78008ab6`), so they go to the fork when pushed.

**B5. The audit note says both that predictions exist and that they don't.**
- **Where:** `packet/audit-note.md`.
- **What's wrong:**
  - "Final project audit (2026-12-18)" gives Nishant U's P1 to P3 as "committed alone before any review".
  - The next section says "Predictions before critique: **TO BE WRITTEN BY NISHANT**".
  - README lists the predictions as not done.
  - No commit hash is given for the predictions.

**B6. The README puts the SIMULATED records in the wrong place.**
- **Where:** `README.md` § What ran: "the git-ignored snapshot (`runs/2026-12-18-controlled-failure-SIMULATED/`)".
- **What's wrong:** The git-ignored snapshot is `runs/scratch-cf-fallback/`. The `-SIMULATED` folder is committed (`0ad02e11`, `7d5f4304`, `737884e7`), and the link check counts its LABEL.md.

**B7. "For how long" is dropped from the review-page description.**
- **Where:** `README.md` item C ("records which postings were opened").
- **What's wrong:** CONTRACT-FINAL item 3 and data-boundary both say open durations are recorded. No record shows duration capture working, because every `views` field is empty.

**B8. The request ceiling for the re-check doesn't match across documents.**
- **Where:** `packet/action-surface-map.md` final: "at most 7 for an 8-entry batch of 6 Greenhouse + 2 Ashby".
- **What's wrong:** CONTROLLED-FAILURE-FINAL counts the retry ("2 … at most 3 with the one retry"), so the ceiling is 8.

**B9. The evaluation command line differs.**
- **What's wrong:** `packet/evidence.md` gives `--guess 2 --labels-commit 37d9ce5c`. README step 3 and plan H5 give `--guess 2`.

**B10. The check order contradicts the stated pipeline.**
- **Where:** `EVALUATION-FINAL.md` breakdown table; DELIBERATE-FAILURES F1 and F2.
- **What's wrong:** The judge is described as "FILTER v2, then the skip checks". Yet 6 held-out rows report `location` as "the first check that skipped it" while FILTER also rejected them, and F1 reports liveness first with "filter also applied".
- **Why it matters:** Either the order or the attribution is wrong. The F1/F2 counts depend on which.

---

## C. Gaps in the gate

**C1. A typical 8-entry batch can't be re-checked live, including the one this packet proposed.**
- **Where:** `packet/plan.md` final ("more than 6 Greenhouse postings … refused as `unverified`"); `CONTROLLED-FAILURE-FINAL.md` § The recovery decision.
- **What's wrong:**
  - The default recovery batch the packet offered has 8 entries, all Greenhouse (faire and instacart). It would always be refused as `unverified`.
  - With one Ashby board feeding the round-robin, any batch where Poshmark runs short goes over W-GH's budget of 6.
  - Neither the plan nor the pre-mortem lists this as a failure mode.
- **Why it matters:** At the default attention budget, the gate refuses for budget reasons, not for anything about the postings. The real runs only passed because Nishant U chose budget 2 and then budget 1.

**C2. Entries outside the chosen budget are not deferred, a repeat of JS5 B3.**
- **What's wrong:** `d-2026-12-17-01` covered 2 of 16 entries, and the SIMULATED recovery covered 1 of 15. No defer is recorded for the rest.
- **Why it matters:** JS5 added `defer --entries` for exactly this.

**C3. The 48-hour expiry measures proposal age, not data age.**
- **What's wrong:** Proposal `9c1be03e` was built at 04:39Z on 12-18 from data fetched on 12-12. The approval was valid for 48 hours on 6-day-old data, and only the new re-check covers that.
- **Why it matters:** The packet still describes expiry (plan, gates) as if it bounded staleness.

**C4. Purpose and capture limits are conventions, not controls.**
- **What's wrong:**
  - `purpose="heldout-transfer"` is a string that any caller can pass to unlock Stitch Fix and Rent the Runway.
  - RULES.md's "One capture only" names no code guard.
  - README still lists `heldout.capture --live` as runnable.
- **Why it matters:** README's "permission policy enforced in code" row overstates this part of it.

**C5. No PAUSE coverage is stated for the new paths.**
- **What's wrong:** No document says whether PAUSE stops `apply --live`'s re-check, `review-page`, or `heldout.capture --live`.
- **Why it matters:** JS5 B7 already found PAUSE tested only for run and apply.

**C6. The authorization skip at propose is shown on one wording only.**
- **Where:** README item B; DELIBERATE F5.
- **What's wrong:** It is tested on the contract's exact phrase. README presents it as handling "postings that require US work authorization without sponsorship" in general.

---

## D. Gaps in the record (register and evidence)

**D1. The redaction claim depends on unshown git ancestry.**
- **Where:** `REDACTION.md` ("this branch never holds the address").
- **What's wrong:** README cites `58329bed` (JS5) as holding the JS5 README and sign-off. STRANGER-RUN says the whole course repository is cloned.
- **To settle it:** If `git merge-base --is-ancestor 58329bed nishant-u-final` succeeds, or the branch tree contains `js5-gate-register-run/`, the address is in this branch. This is an unacceptable result under the brief.

**D2. The open items from JS5 are listed incompletely.**
- **Where:** README sign-off facts, "Still open from the JS5 list".
- **What's wrong:** It omits (6) the 57 unconfirmed r7 postings and (9) E7 and E9 still eligible. E7 and E9 are in the default recovery batch the packet proposed. It also doesn't update (2): 2 of the 8 d-02 postings now have a live per-job check.

**D3. The clean-clone test doesn't cover the README as it stands now.**
- **Where:** README ("Tested from a clean clone"); `STRANGER-RUN.md`.
- **What's wrong:**
  - The test ran at `824aaa5a`: 594 tests, 175 links, 1 broken.
  - It came before the controlled-failure commits, the `--nothing-gone` tests and code, and the README results sections.
  - It saw "22 entries". After the 12-18 refusals, step 6 now gives 16.

**D4. The 600-test run and the 183-link check have no commit hash.**
- **Where:** `packet/evidence.md` final table.
- **Why it matters:** This repeats JS5 B5, which was acknowledged and not fixed.

**D5. The dry run's evidence was deleted.**
- **What's wrong:** "Temporary copy … deleted afterwards". The whitespace bug and the pre-fix false `changed: title` rest only on Claude Code's account, plus tests written afterwards.
- **Why it matters:** `packet/evidence.md` lists it as a command with observed results and doesn't classify it as relayed.

**D6. The held-out verdicts can't be re-derived by a reviewer.**
- **What's wrong:** The sealed mapping is git-ignored and "delete[d] with the local clone", and `evaluate_final` refuses a second run. RULES.md says anyone can repeat the draw, but STRANGER-RUN never tried it.

**D7. The prediction doesn't match the batch that was tested.**
- **Where:** `CONTROLLED-FAILURE-FINAL.md` § Prediction.
- **What's wrong:**
  - The prediction was written at 04:18Z and refers to "the 8 approved jobs", but nothing was approved then. It probably means d-02's 8 jobs.
  - The trigger then tested 2 postings that Nishant U chose after the prediction. Only `8618124002` overlaps with d-02.
  - The note dated "before the trigger" describes the 04:38 and 04:42 decisions. Yet README orders `f867afb3` before the refusal and decision commits (`35ef599d`, `78008ab6`).
- **Why it matters:** The narrowing from 8 postings to 2 cut the test's chance of failing. It is noted, but never counted as a change to the test.

**D8. The "Memory holds 100 and 18" claim counts are unsupported.**
- **Where:** README pitch table.
- **What's wrong:** No command or record in the packet produces these numbers.

**D9. There is no final-project report for brief Success 2.**
- **Where:** `packet/brief.md`.
- **What's wrong:** "Every claim in the final report has a record" points to the JS5 FINAL-REPORT, which no final-project update revises. Success 1's text was not rewritten for the re-check either; it is only noted below.

---

## E. Overstated or weak conclusions about the evaluation

**E1. The design meant the held-out set could never hit the predicted disagreements.**
- **What's wrong:**
  - Group A was drawn from all Stitch Fix and Rent the Runway jobs with no data-title filter, unlike group C. All 10 were F1 title rejects.
  - In total, 16 of 20 were F1 title rejects.
  - The guess in CONTRACT-FINAL item 4 ("borderline AI/ML roles") could not be tested by this sample.
- **Why it matters:** The "transfer test" checked only the title filter on two new boards. The transfer-reflection fact line gets this right, but README item E and `packet/brief.md` report only "20 of 20 agree".

**E2. Wrong keeps were measured where wrong keeps are least likely.**
- **What's wrong:** The rubric's main reasons to reject a data/ML title are seniority and people management. DELIBERATE-FAILURES F6, F8 and F9 showed the agent can't detect either. No held-out posting tested them: zero keeps, all F1 to F3 rejects.
- **Why it matters:** "20 of 20" says nothing about the error mode the agent is known to have.

**E3. The agent never defers, and the packet doesn't address it.**
- **What's wrong:** The defer row is 0 in the evaluation, and RUBRIC's "unknown" was never used. JS5 B10 (defer cannot happen for accepted postings) is carried forward silently.

**E4. The pre-mortem lists predictions but not the new failure modes found.**
- **Where:** `packet/pre-mortem.md` final.
- **What's wrong:** Missing: the replay bypass (A5), budget overflow on Greenhouse-heavy batches (C1), and approving a title that duplicates a refused one (A3). The page is still "an index of predictions made earlier", which is true, but none of these are recorded as "not predicted" either.

---

## F. Leftover and placeholder text that misleads

- `CONTROLLED-FAILURE-FINAL.md` step 5 still asks "**TO BE WRITTEN BY NISHANT**: whether you take this path". That path only applied after a real refusal, which never happened, so it should say "not applicable".
- The README sign-off says "Every final-project feature had its tests committed before its code", but `51db9ed4` changed test and code in one commit.
- The README's "No live run since 2026-12-12" is ambiguous. Live GETs were sent on 12-17 (capture) and 12-18 (re-check). The re-check results were not written to memory, so `last_seen` still says 12-12 for postings confirmed live on 12-18.

---

### Most important to fix first

1. **A1:** Claude Code approving and applying, against what the action map says.
2. **A5:** the replay bypass of the live re-check.
3. **A2 and A3:** "genuine fits" and approvals that the rubric and same-day refusals contradict.
4. **C1:** default batches can't pass the re-check budget.
5. **A4:** the false "before any new code" claim.
6. **D1:** whether the redacted address is in this branch's history.