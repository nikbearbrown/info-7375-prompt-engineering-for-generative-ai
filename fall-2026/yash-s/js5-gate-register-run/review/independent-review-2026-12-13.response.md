# Audit of JS5 (`fall-2026/yash-s/js5-gate-register-run/`)

The core gate works the way APPROVAL.md describes. I read P1–P7, fingerprinting, create-only records and the pause in code, and matched them against the recorded live apply and the controlled-failure records. The claim graph, the links and the live-run records hold up. The biggest problems are elsewhere: three required deliverables are missing, the evaluation set can't really embarrass the proposal, and several "stop counting" rules in APPROVAL.md are never applied to the shortlist.

## 1. Findings

### F1. The decision, the transfer reflection and the sign-off are missing — **high**
- **Where:** `README.md:8-9` ("Not yet done: … my decision and transfer reflection, and my sign-off"); `packet/evidence.md:110` ("transfer-reflection (to come)"); `packet/plan.md:29` (G13 promises `transfer-reflection.md` and `SIGNOFF.md`); `SOURCES.md:80`.
- **Evidence:** neither file is in the folder, and `WITHHELD.md` doesn't list them. The packet therefore has nine of its ten documents, and the audit note was withheld from me.
- **Why it matters:** these cover brief Step 3.5 and Step 4, worth 12 of the 60 implementation points. Withholding the sign-off is a valid result under the brief. Leaving it out entirely is not.
- **To resolve:** add the decision (ship, narrow, defer or stop), `transfer-reflection.md` and `SIGNOFF.md` with real "Not checked" entries. Many candidates are already written down: C35–C38, and the names inside free text in `packet/data-boundary.md:36`.
- **Basis:** verified from the file list and the documents.

### F2. The evaluation set can't embarrass the proposal on the axis that mattered — **high**
- **Where:** `evaluation/expected.csv:20-29` (H19–H28, all labeled `propose`); `approvals/prop-js5-live-2026-12-12.1.json:5-16` (8 of those same 10 refused); `evaluation/HOW-TO-LABEL.md:20,53`; `evaluation_set.py:73-81`.
- **Evidence:**
  - In the set, "propose" is defined as "I would want this in my review queue". The student refused 8 of these 10 postings in the real review, yet all 10 agree in the set. The result is 53 of 53 agreement and 0 disagreements.
  - The weaknesses the review actually found never became cases (`packet/evidence.md:73-76`):
    - seniority wording in the description;
    - a customer-facing role titled "AI Engineer";
    - scores driven by the title.
  - Those weaknesses were known before the 19 LIVE labels were written on 2026-12-13 (C19).
  - Every authorization case is SYNTHETIC, and each sentence is phrased to hit `proposal.py:45-55` (for example "U.S. citizenship is required"). There are no paraphrases or negations.
  - The explicit-authorization skip path never fired on real data: `historical-dry-run.txt:6` shows "explicit-authorization skips: 0", and the live proposal has 0 such reasons.
  - The S04/S05 injection pair tests nothing, because the agent calls no model (`pre-mortem.md:19` says as much).
- **Why it matters:** the brief requires a set that *can* embarrass the proposal, plus a report of what turned up when the student tried to fool the agent. This one is built so it largely can't fail. The student discloses this (C23, C38, `evidence.md:69-76`), which helps the honesty marks but doesn't meet the requirement.
- **To resolve:**
  - Add labeled cases for the three weaknesses the review found.
  - Add paraphrased and negated authorization wording, such as "must be a U.S. citizen or permanent resident", "we do not sponsor H-1B" and "citizenship is not required".
  - Re-run and report the disagreements.
- **Basis:** verified in the records and the code.

### F3. 16 of the 33 "agent skipped" cases are decided by the evaluation script, not the agent — **medium**
- **Where:** `evaluation_set.py:221-224`; `README.md:68`; C20 ("the agent skipped 33").
- **Evidence:**
  - `outcome()` returns `skip` whenever the case's own `liveness.listed` is False, before any agent code runs. That flag is set by `build()` itself.
  - `proposal.py` only classifies postings that are listed, so no agent code ever sees these 16 cases.
  - Without them, 17 of 37 are skipped (45.9%), which is under the brief's 50%. The README's headline still says 62.3%. Calling these "decided on liveness alone" (C22) understates the issue: the agent made no decision at all.
- **Why it matters:** the reported skip rate is inflated by cases the agent never evaluated.
- **To resolve:**
  - Report the evaluation's skip rate excluding the dead cases.
  - Report the agent's real skip rate on the live run separately: 1,577 of 1,622 = 97.2%, from C10. That figure does meet the threshold.
- **Basis:** verified in the code.

### F4. The shortlist ignores several of APPROVAL.md's "stops counting" conditions — **medium**
- **Where:** `APPROVAL.md:67-73,84` against `gate.py:235-253`, `approve.py:115-127` and `gate.py:314-316`.
- **Evidence:**
  1. **A later refuse or defer doesn't remove an entry.** If I approve an item and it's added, then a later record refuses or defers it, the gate logs that decision but leaves the entry in `approved.json`. Only revocations remove entries (`gate.py:235-241`). APPROVAL's P5 rule is that the latest decision counts.
  2. **Shortlisted items are never re-checked for liveness.** Items already on the shortlist skip P7 entirely (`gate.py:247-249`). A posting confirmed removed later is never taken off, even though "confirmed removed (P7)" is listed as a stop condition.
  3. **Supersession isn't implemented.** "A newer proposal supersedes it" appears in no `.py` file (I grepped for it).
  4. **A revocation doesn't update the shortlist by itself.** `APPROVAL.md:84` says "a revocation creates a new version". In fact `revoke()` writes only the revocation record. The view changes only at the next `gate.py apply`, which `main` refuses to run without `--live`.
- **Tests:** none cover cases 1–3.
- **Why it matters:** the "current view" can list items that the policy says no longer count.
- **To resolve:**
  - Make `apply` rebuild the current view from the latest valid decision for every item.
  - Add an offline "reconcile" command for revocations.
  - Implement or drop the supersession rule.
  - Add tests and planted wrong versions for each case.
- **Basis:** verified in the code.

### F5. REGISTER's deferral case and APPROVAL §6 contradict what the code does — **medium**
- **Where:** `REGISTER.md:83-85`, `APPROVAL.md:140`, `review/IMPLEMENTATION-NOTES.md:20-22`, `APPROVAL.md:164-166`.
- **Evidence:**
  - REGISTER's one deferral case is JS4's three OpenAI export-control postings, with "the responsible output is to escalate".
  - The agent actually *skips* them as non-target roles (`results.json`, H13–H15: "JS3 v1.2 rejected: no matching role").
  - Note 1 in IMPLEMENTATION-NOTES proposes a dated §8 entry in APPROVAL.md to record this change. §8 has no entries.
- **Why it matters:** the brief requires the deferral case, and the register should describe the system that runs. A real escalation exists to use instead: L06 (`openai:4f2d9849…`).
- **To resolve:** add the §8 entry, and rewrite the deferral case around L06.
- **Basis:** verified in the documents and the records.

### F6. The record can't show the human approval was an independent decision — **medium**
- **Where:** `packet/evidence.md:50`, `SOURCES.md:52-53`.
- **Evidence:**
  - Before deciding, the student read a Claude review that "recommended the same 2 approvals". That review isn't saved.
  - The approval record holds no reasons; those are said to be in FRICTIONAL.md, which was withheld.
  - Timing: the proposal was created at `00:25:11Z` and approval 1 was recorded at `00:45:31Z`, about 20 minutes for 10 full postings plus the Claude review. That gap alone proves nothing; this point is inference.
- **Why it matters:** A1 ("Me only") is the system's central control. The brief's honesty rule asks that any Claude response relied on be shown, with its date. As it stands, the record can't tell an independent judgment from adopting the recommendation.
- **To resolve:** commit the batch-1 Claude review verbatim with its date, and record a short reason for each item.
- **Basis:** verified against the documents; the timing point is inference.

### F7. The "independent" PM1 checker is the same code as the gate's, and fits only this one scenario — **medium**
- **Where:**
  - `independent_check.py:30-31` against `fingerprint.py:11-12`: identical `json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)`.
  - `independent_check.py:67,80-83`: hard-codes approval `.1.json` and passes only if exactly one value differs, at `quoted_untrusted.location`.
  - `pre-mortem.md:130`: "two detectors that share no code".
- **Evidence:**
  - The checker only avoids *importing* the project's code. WV19 catches an import, not a copy.
  - The checker confirms that the demonstration was set up correctly. It would report FAIL, not "caught", on a real stale approval with many differences.
  - The failure triggered is the gate's own designed P2 refusal, the same mechanism as the fingerprint demo Step 1 requires. One artifact is being counted for two requirements.
- **Why it matters:** the claimed independence and coverage are overstated. The student partly discloses this ("same author", "same written canonical form").
- **To resolve:**
  - Reword "share no code".
  - Make the checker general: compare the recorded fingerprint with a recomputed one, for any approval.
  - Or derive the fingerprint a genuinely different way, for example `jq -S -c` or a different language.
- **Basis:** verified in the code.

### F8. P7 liveness keeps no raw evidence, and a packet claim about it is wrong — **medium**
- **Where:** `gate.py:145-200`, `shortlist/approved.v1.json` (`p7` field), `packet/action-surface-map.md:35`, the docstring of `checks/gate-apply-…/observe_and_run.py`.
- **Evidence:**
  - `check_liveness` throws away the listing response bodies and records no hash. The `p7` field on each shortlist entry is only a text string.
  - The observer wrapper records requests, not responses, and it isn't part of the normal `gate.py apply` path.
  - The action-surface map says P7's evidence is "every request in `trace.jsonl`". The gate writes no trace.
- **Why it matters:** C16 ("in the fresh listing") rests entirely on the gate's own word. JS4's convention was to keep the raw response and its hash.
- **To resolve:** save each P7 response (or its sha256 plus the matched JSON path) under `checks/` or `shortlist/`, and correct the map.
- **Basis:** verified in the code and the records.

### F9. The recovery leaves an unchanged approved item refused — **low**
- **Where:** `demo/controlled-failure/recovery.json:75-78`.
- **Evidence:** `openai:577e6673…` was approved and never changed, but it stays refused under P2 in the mutated copy. The recovery re-decided only the changed item.
- **Why it matters:** this meets the student's own recovery standard (`pre-mortem.md:88`). A real recovery would re-review the whole batch against the new fingerprint.
- **Basis:** verified in the records.

### F10. Resuming without a record isn't prevented — **low**
- **Where:** `gates.md:13`, `action-surface-map.md:29` and `REGISTER.md:41` ("only with my recorded authorization to resume"), against `pause.py:42-57`.
- **Evidence:** deleting `config/PAUSED` by hand resumes everything silently. Nothing checks `pause-log.jsonl`.
- **To resolve:** have `state()` require a matching `resume` log entry, or soften the wording in the three documents.
- **Basis:** verified in the code.

### F11. The orphan claim was planted on purpose — **low**
- **Where:** `claims/orphan-removed.md:3`.
- **Evidence:** it was "included on purpose, in a draft", and its wording is the brief's own example ("every shortlisted job is live").
- **Why it matters:** it meets the letter of the requirement, but it doesn't show the checker catching a real overclaim.
- **Basis:** verified in the document.

### F12. Gaps in tests and planted wrong versions — **low**
- **Where:** `wrong-versions-py3.13.txt`, `tests/test_gate.py:110-115,242-244`.
- **Evidence:**
  - APPROVAL §7 promises that planted wrong versions will be caught for each property. There is none for:
    - P3 (scope/date);
    - the item-fingerprint check;
    - a 404 treated as live;
    - going over the 14-request budget;
    - escalation overriding a later approve.
  - The allow-list test only checks that the URL constants start with an allowed host.
  - `test_p3` uses `any(...)` rather than `all(...)`.
  - `approve.py` doesn't enforce "one review batch" per approval record, so batches can be mixed.
- **Basis:** verified in the code and the check outputs.

### F13. The contest route is incomplete — **low**
- **Where:** `REGISTER.md:17,74,78`.
- **Evidence:** the route is stated honestly as "INCOMPLETE" and "UNRESOLVED". The brief asks how an affected person *could* contest a result, so this requirement is only partly met.
- **Basis:** verified in the document.

### F14. The personal-data scan has no record and doesn't cover the JS5 run — **low**
- **Where:** `REGISTER.md:33`, `data-boundary.md:33`.
- **Evidence:**
  - The scan covers JS4's Day 2 postings, not JS5's 1,622, and no output for it exists in `checks/`.
  - I searched `runs/js5-live-2026-12-12/` for email patterns and found 0, so the claim probably holds.
- **Basis:** verified in the documents; my own search.

## 2. Brief requirements checked and found met

- **Proposal bound to fingerprint, scope, date and expiry:**
  - `fingerprint.py` hashes the whole proposal plus each item.
  - `gate.py:84-127` implements P1–P5 and checks item fingerprints. P4 takes the earlier of the two expiries.
  - The live records agree: C11, C13.
- **Show what happens when one posting changes:** `test_one_changed_posting_voids_the_old_approval`, and `demo/controlled-failure/result.json`.
- **Refuse, defer and escalate all exist:**
  - `item_state` covers them.
  - P7 maps 404 to refuse and anything inconclusive to defer (`gate.py:177-199`), with tests in `test_liveness.py`.
  - Pre-review escalation is in `proposal.py:98-111`.
- **Attention budget:** 10 per batch (`proposal.py:37,139`; `gate.py:100`; `approve.py:95`). The 34 deferred items are counted, and their status is computed from the records.
- **Skip rate reported as measured,** escalations kept separate: `evaluation_set.py:277-283`.
- **Register:**
  - every data source with class, location, retention and deletion (`data-boundary.md` D1–D15);
  - owners and pause;
  - never-list;
  - people, including "simulated people are not consent";
  - a deferral case (but see F5).
- **Controlled failure:** predicted (`pre-mortem.md:29-92`), triggered once on copies, caught, and recovered with a fresh decision of the student's own. The 17 post-recovery checks pass and the genuine records were unchanged (C32).
- **Live run within limits:**
  - 12 allow-listed GETs in the run, 2 at the gate (C06, C15, `requests.jsonl`).
  - Every proposed item has a US location.
  - Both shortlisted items stay `review`, never labeled confirmed or eligible.
- **Claim graph:** unsupported claims are kept and marked (C35–C38). The link check found 303 links and 0 broken. I spot-checked JS4's KNOWN-ERRORS and it says what the links say.
- **Tests:** 86 tests pass on Python 3.9 and 3.13, and 29 of 29 planted wrong versions are caught (recorded outputs).
- **Privacy:** no real email, local paths or résumé found in the folder (grep). `SOURCES.md` names what Claude contributed.

## 3. What I could not check

- **Commit order** (C01, C02, C12, C19, C25): there's no `.git` in this copy. That includes whether the H19–H28 labels were committed before or after the batch-1 review.
- **Whether anything actually passes:** I couldn't run the tests, the planted wrong versions, `claim_graph_check.py` or `link_check.py`. I relied on their recorded outputs.
- **Withheld files:** `packet/audit-note.md` (the Gap Account and finding verdicts), `FRICTIONAL.md` (the batch-1 reasons and the honest log), `checks/eval-score-2026-12-13/summary.md` (the second record behind C22) and `review/run_review.py`.
- **What P7 actually saw:** the listing bodies at 00:50:48Z weren't saved (F8).
- **Who wrote the labels and ran `approve.py`:** whether the labels and `my_reason` text are the student's own, or who typed the approval command (C35).
- **The pinned JS3/JS4 code:** I didn't verify its behavior beyond spot checks of `watcher.live_get` and KNOWN-ERRORS.
- **Canvas:** whether the Canvas zip and commit hash match this folder.