# Review check: the factual premise of each finding

*Drafted by Claude Code on 2026-12-13, after [the independent review](independent-review-2026-12-13.response.md) ran (its [metadata](independent-review-2026-12-13.meta.json)). It checks **whether each finding's factual premise is true**, against the code, tests, policies and saved records. **It does not judge whether a finding is genuine; that verdict is mine**, and the verdict columns are left blank for me. Nothing was fixed. The review, the labels, the approval records, my predictions and the PM1 evidence are unchanged.*

**How it was checked:**
- **Reading:** every cited line in the files as committed.
- **Four probes:** read-only, offline, in the network-denying sandbox ([`review_check_probes.py`](review_check_probes.py); output in [`review-check-probes.txt`](review-check-probes.txt)):
  1. `proposal.py`'s authorization patterns on paraphrases;
  2. the real gate on a SYNTHETIC temporary project, after an item is added;
  3. both fingerprints recomputed without `json.dumps`;
  4. a scan of the JS5 live listings for email addresses and phone numbers.

**Premise values:**
- **correct:** what the finding says about the code or records is true;
- **partly correct:** some of it is true, and the rest is stated with the correction;
- **incorrect:** not true;
- **unverified:** could not be checked.

**Kinds:**
- *incomplete deliverable*;
- *code defect* (the code does not do what the policy says);
- *evidence gap* (true, but no record shows it);
- *documentation error*;
- *intentional demonstration*;
- *owner's decision*;
- *test-coverage gap*.

## Summary

| Finding | Reviewer's severity | Premise | Kind | My verdict: genuine or false positive | My evidence | Did I predict it? |
|---|---|---|---|---|---|---|
| F1 Missing decision, reflection, sign-off | high | correct | incomplete deliverable (scheduled after the review) | | | |
| F2 Evaluation can't embarrass the proposal | high | mostly correct (one sub-claim wrong) | evaluation-design weakness; **plus a real coverage gap in the authorization patterns** (probe 1) | | | |
| F3 Dead-case skips aren't the agent's | medium | correct (one reading of the brief overstated) | documentation error (wording of the measure) | | | |
| F4 Shortlist ignores "stops counting" | medium | **correct, all four points observed** | **code defect** (A, B), unimplemented clause (D), documentation mismatch (C) | | | |
| F5 Deferral case contradicts the code | medium | correct | documentation error pending my §8 decision | | | |
| F6 Approval independence not recorded | medium | facts correct; the brief is over-read | evidence gap (accountability) | | | |
| F7 "Independent" checker is the same code | medium | correct; its effect partly answered by probe 3 | documentation error ("shares no code"); checker design limit | | | |
| F8 P7 keeps no raw evidence | medium | correct | evidence gap; documentation error (action-surface map) | | | |
| F9 Recovery leaves an unchanged item refused | low | correct | intentional demonstration (my recovery choice) | | | |
| F10 Resume without a record | low | correct | documentation error vs code (the docs promise more than the code checks) | | | |
| F11 Orphan planted on purpose | low | correct | intentional demonstration | | | |
| F12 Test and wrong-version gaps | low | partly correct | test-coverage gap | | | |
| F13 Contest route incomplete | low | correct | owner's decision, disclosed | | | |
| F14 Personal-data scan has no record | low | correct | evidence gap; the claim itself holds for JS5 (probe 4) | | | |

**Which could cause harm.** No finding describes a path to an external action: approval only adds an entry to a local file, and nothing applies, emails or contacts anyone. The defects that could make **my local shortlist wrong** are F4-A and F4-B, and F4-D if a second proposal were ever made. The authorization-pattern gap (F2, probe 1) fails toward **human review**: an unmatched posting is proposed with authorization "unknown", never approved. **None of these occurred in the real records:** there is one proposal and one approval, with no later refusal and no revocation, and none of the 44 proposed postings carries the unmatched wording.

## Each finding

### F1. The decision, the transfer reflection and the sign-off are missing — premise **correct**

- **The files are absent:** `transfer-reflection.md` and `SIGNOFF.md` do not exist.
- **The citations are accurate:** `README.md:9`, `packet/evidence.md:110` and `packet/plan.md:29` say they are still to come.
- **Context:** plan G13 (`plan.md:29`) schedules them **after** G12, the review. So they were missing by plan when the review ran, and they remain required for submission.
- **The Not-checked candidates the reviewer points to exist:** C35–C38, and `data-boundary.md:36` (names in free text).
- **Kind:** incomplete deliverable.
- **Recommendation:** mine to write: the decision, the transfer reflection and the sign-off.

### F2. The evaluation set can't embarrass the proposal — premise **mostly correct**

**Correct:**
- H19–H28 are all labeled `propose` (`expected.csv` rows H19–H28). They are the same 10 postings as approval 1, which refused 8.
- `HOW-TO-LABEL.md:20` defines `propose` as "I would want this posting in my review queue". `:53` told me the agent's answer for H19–H28.
- The weaknesses found at my batch-1 review are not cases. That review came before approval 1 (`63f58ebe`, 2026-12-12 19:45 ET); the LIVE labels were committed later (`1b8a5ecd`, 2026-12-13 15:20 ET).
- The SYNTHETIC authorization sentences match `proposal.py:45–55`; for example, S01's "U.S. citizenship is required" matches `U.S. citizenship (is )?required`.
- `historical-dry-run.txt:6` reads "explicit-authorization skips: 0", and the live proposal has 0 as well (probe 1).
- `pre-mortem.md:19` (PM9) says "There is no model in the loop to fool". So S04/S05 test only that the injection sentence changes no rule-based outcome.

**Incorrect:** "Every authorization case is SYNTHETIC". **L06 is a LIVE authorization case**: `openai:4f2d9849…` was escalated for export-control wording, and I labeled it `escalate`.

**Beyond the finding (probe 1).** The reviewer's three suggested paraphrases, plus seven of mine, were run through the patterns:

| Phrase | Expected | Result |
|---|---|---|
| "must be a U.S. citizen or permanent resident", "U.S. citizens only", "Must be a US Citizen" | skip | **skip** |
| "we do not sponsor H-1B", "… authorized to work … without sponsorship" | escalate | **escalate** |
| "**We are not able to sponsor** work visas …" | escalate | **no match** |
| "**Sponsorship is not available** for this role" | escalate | **no match** |
| "Candidates must be **eligible for a security clearance**" | skip or escalate | **no match** |
| "requires **the ability to obtain** a U.S. government security clearance" | skip or escalate | **no match** |
| "citizenship is not required" (a negation) | no match | **no match** (correct) |

- **What a miss leads to:** an unmatched posting is not skipped or escalated. It is proposed to my review with authorization "unknown".
- **Effect on this run:** none of the 44 proposed postings carries such wording (probe 1).
- **Kind:** an evaluation-design weakness, which is partly disclosed (C23, C38, `evidence.md` §5). Plus a real coverage gap in `proposal.py`'s patterns.
- **Recommendation:** add cases for the review's three weaknesses and for paraphrases, labeled before the agent's answer is known. Widen the patterns only by a dated entry; the evaluation's rule is that nothing is tuned on the set. Until then, list the gap under "Not checked".

### F3. 16 of the 33 skips are decided by the evaluation script — premise **correct**

**Correct:**
- `evaluation_set.py:221–224` returns `skip` from the case's own `liveness` field, before any agent code runs.
- `proposal.py:206–207` classifies only postings in the fresh listing. A dead posting never reaches the agent; it is simply absent from the proposal.
- So the 16 outcomes come from the evaluation harness, applying APPROVAL §4's rule (not listed or confirmed gone means skip) to recorded 404 evidence. They do not come from the agent's code.
- C20 ("the agent skipped 33") and `README.md:68` overstate this. C22 ("decided on liveness alone") is accurate but soft.

**Overstated:** "17 of 37 (45.9%) is under the brief's 50%". The brief's 50% is "a healthy run skips at least half of what it evaluates". **The live run skipped 1,577 of 1,622 (97.2%)** [C10]. The 45.9% figure is already disclosed (C22).

- **Kind:** documentation error in how the measure is worded; not a defect in the gate.
- **Recommendation:** reword C20 and README to "the evaluation recorded 33 skips: 16 by the liveness rule from recorded 404s, and 17 by the agent's classifier". Report the live run's 97.2% next to it.

### F4. The shortlist ignores several "stops counting" conditions — premise **correct**

All four points were observed or confirmed (probe 2 runs the real `gate.py` and `approve.py`):

- **A. A later refusal.** Result: state "refused, my decision in approval 2", and **the entry stays on the approved shortlist**.
  - Why: `gate.py`'s `apply` removes entries only for revocations (lines 235–241).
  - What it contradicts: APPROVAL's P5 ("the latest decision counts"), and the shortlist's own note ("on my shortlist only because I approved it and P1–P7 held").
  - **Kind: code defect.**
- **B. A posting gone after it was added.** Result: "already on the shortlist", 0 requests, **the entry stays**.
  - Why: items already on the shortlist skip P7 (`gate.py:247–249`).
  - Policy ambiguity: APPROVAL defines P7 as "liveness at the moment of adding", but also lists "confirmed removed (P7)" among the things that make an approval stop counting.
  - This is consistent with the documented limit C16 ("nothing has checked them since").
  - **Kind: code defect or policy ambiguity**, for me to decide.
- **C. A revocation.** Result: the entry is still listed right after `revoke()`, and gone after the next `apply()`, which made **0 requests**.
  - Why: `approve.py:115–127` writes only the revocation record. APPROVAL's "a revocation creates a new version" happens at the next `apply`.
  - The reviewer's "refuses to run without `--live`" is true of the command (`gate.py:314–316`), but no request is made when nothing new is to be added.
  - **Kind: documentation mismatch.**
- **D. Supersession.** "Supersede" appears in no `.py` file. Only one proposal exists, so the clause was never exercised. **Kind: unimplemented policy clause.**
- **Tests:** none cover A, B or D. Revocation is tested (`test_revocation_invalidates_without_erasing`; WV10).
- **Effect on the real records:** none (one approval, no later refusal, no revocation, one proposal).
- **Recommendation:**
  - make `apply` rebuild the current view from each item's latest valid decision (A), and say in APPROVAL whether P7 applies after adding (B);
  - implement or remove supersession (D), and reword revocation timing (C);
  - add tests and wrong versions for A, B and D.

  These are code changes. If they are not made, A and B belong in the sign-off's "Not checked" or "Not claiming".

### F5. REGISTER's deferral case and APPROVAL §6 contradict the code — premise **correct**

**Correct:**
- `REGISTER.md:81–85`'s deferral case is JS4's three export-control postings: "The responsible output is to escalate".
- `APPROVAL.md:140` lists them under "Authorization uncertain → escalate".
- The agent skips all three as non-target roles (`results.json`, H13–H15: "JS3 v1.2 rejected: no matching role").
- `review/IMPLEMENTATION-NOTES.md:20–22` explained this and suggested a dated §8 entry. **§8 (`APPROVAL.md:164–166`) has no entries.**
- A real escalation exists: L06, escalated for "export-control eligibility wording; sponsorship unclear".

**Context:** the code follows the documented design (JS3 first, note 1), and the escalation mechanism works (S03, S06, L06). I labeled H13–H15 `skip`, consistent with the code.

- **Kind:** documentation error, awaiting **my** dated decision.
- **Recommendation:** mine to decide: the §8 entry, and the REGISTER deferral case rewritten around L06.

### F6. The record can't show the approval was an independent decision — **facts correct; the brief is over-read**

**Correct:**
- The proposal was created at `00:25:11Z` and approval 1 recorded at `00:45:31Z`, a gap of **20 min 20 s**.
- The approval record's fields hold decisions and fingerprints, with **no reasons**.
- The batch-1 Claude review, which recommended the same 2 approvals, is not saved (`evidence.md:50`, `SOURCES.md:53`).

**Over-read:** the brief's honesty rule (line 92) is "Any Claude response you **show** is one you actually got, with the date". It governs responses that are shown; it does not require showing every response relied on. Line 96 says conversation transcripts stay on my machine. The reviewer labels its timing point as inference.

- **What stands:** the record cannot distinguish my independent judgment from adopting the recommendation.
- **Kind:** evidence gap (accountability).
- **Recommendation:** mine to decide:
  - record my own reason per item (FRICTIONAL, or a dated note);
  - and/or show the batch-1 review excerpt with its date, weighed against the rule that transcripts stay local.

### F7. The "independent" checker is the same code as the gate's — premise **correct**

**Correct:**
- `independent_check.py:30–31` and `fingerprint.py:11–12` contain **the identical** `json.dumps(…, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)`.
- WV19 detects an import, not a copy.
- The checker hard-codes approval `.1` (line 67) and passes only when exactly one `quoted_untrusted.location` differs (lines 80–83). It validates the demonstration's setup; it is not a general detector of stale approvals.
- "Shares no code" appears at `pre-mortem.md:130` (the Results I drafted), `evidence.md:87` and claim C29. It is true of imports and misleading about substance. The pre-mortem's own "What they still share" (`pre-mortem.md:66`) already names the same author and the same written canonical form.

**Partly answered (probe 3):** a hand-written canonical serializer that does not use `json.dumps` reproduces **both** recorded fingerprints (`f39a3a95…` and `7028a424…`). So for these two files the shared line hides no misreading of the canonical form. Same author, same language.

**Partly correct:** "one artifact counted for two requirements". Step 1's one-changed-posting demonstration also has its own test, `test_one_changed_posting_voids_the_old_approval`. PM1 serves both.

- **Kind:** documentation error ("shares no code"), plus a design limit of the checker. The operative control, the gate's P2, is covered by tests and by WV1, WV4 and WV21.
- **Recommendation:**
  - reword to "imports no project code; re-implements the same canonical form";
  - the committed pre-mortem Results should be corrected by a dated addendum, not rewritten;
  - optionally adopt probe 3's serializer as the checker's method.

### F8. P7 keeps no raw evidence, and a packet claim is wrong — premise **correct**

**Correct:**
- `gate.py:156–170` keeps only the set of posting IDs from each listing; the body is discarded, with no hash.
- The shortlist's `p7` field is text ("in the fresh listing").
- `gate.py` has no trace.
- The observer (`checks/gate-apply-…/observe_and_run.py`) recorded requests, not responses, and is not part of the normal `apply` path.
- `packet/action-surface-map.md:35` gives "every request in `trace.jsonl`" as the evidence for all board requests. That is true for the run's worker requests and **wrong for P7's**, which are recorded only in `requests.jsonl`.

**Context:** P7 fails closed (a listing that does not parse, or shrinks suspiciously, defers the item).

- **Kind:** evidence gap, plus documentation error.
- **Recommendation:** save each P7 listing's sha256 (and the matched ID) with the shortlist version, and correct line 35.

### F9. The recovery leaves an unchanged approved item refused — premise **correct**

- **The record:** `recovery.json` shows `openai:577e6673…` as `["refused", "P2: fingerprint mismatch …"]`.
- **Why:** my fresh decision (approval 2) covered only `anthropic:5364804008`.
- **My standard:** this meets my recovery standard (`pre-mortem.md:88`: "my decision on the changed version … and the gate acting on that and nothing else"). With a changed fingerprint, every item needs a fresh decision before it can be added again.
- **Kind:** intentional demonstration (my choice).

### F10. Resuming without a record isn't prevented — premise **correct**

- **The code:** `pause.py`'s `state()` (lines 42–57) never reads `pause-log.jsonl`, so deleting `config/PAUSED` by hand resumes everything. Its docstring concedes this: "Removing the file by hand resumes nothing that is recorded".
- **The documents:** `packet/gates.md:13` says "Resuming needs my recorded authorization". `REGISTER.md:41` and `action-surface-map.md:29` describe the pause and resume as logged.
- **Context:** in a single-user local setup, a log check would be an audit trail, not a security boundary. The pause was never used in this project.
- **Kind:** documentation error versus the code.
- **Recommendation:** soften the three documents, or make `state()` require a matching `resume` entry.

### F11. The orphan claim was planted on purpose — premise **correct**

- **The record:** [`claims/orphan-removed.md`](../claims/orphan-removed.md) says so ("included **on purpose**, in a draft"), and its wording is the brief's own example.
- **The instruction:** it was included deliberately at my instruction.
- **The brief:** it asks to "show one orphan claim you removed", and says nothing about how the claim arose.
- **Kind:** intentional demonstration.

### F12. Gaps in tests and wrong versions — premise **partly correct**

**Correct:**
- **Missing wrong versions:** none targets P3, a 404 treated as live, the request budget, or escalation followed by approval. The item-fingerprint check is disabled only together with the proposal check (WV21).
- **A weak assertion:** `test_p3_scope_and_date_must_match` (`tests/test_gate.py:110–115`) uses `any(...)`.
- **A shallow test:** the allow-list test (`:242–244`) checks only the host prefix. The path allow-list is JS4's `pins.check_url`.
- **No batch check:** `approve.py` checks that each key is a proposed item, not that all keys come from one batch.

**Overstated:**
- **Tests do exist** for several of these: `test_an_anthropic_404_is_confirmed_removed_and_refused`, `test_lookups_stop_at_the_budget_and_the_rest_are_deferred`, `test_escalated_items_cannot_be_approved_in_this_proposal`, and `test_budgets_equal_approval_md`.
- **APPROVAL §7** says "Tests will be written for each of these, and planted wrong versions must be caught". It does not promise one wrong version per property.

- **Kind:** test-coverage gap (the sensitivity of those tests is not demonstrated by a planted wrong version).

### F13. The contest route is incomplete — premise **correct**

`REGISTER.md:17, 74, 78` state it as INCOMPLETE (a private route to come) and UNRESOLVED (a second route). That was my governance decision on 2026-12-12. **Kind:** owner's decision, disclosed.

### F14. The personal-data scan has no record — premise **correct**

- **The citations:** `REGISTER.md:33` and `data-boundary.md:33` describe a scan of **JS4 Day 2's 1,551 postings**.
- **No record:** no output of that scan exists in `checks/`.
- **Probe 4,** on the **JS5 live listings (1,622 postings):** 0 email addresses and 0 phone-like numbers. Names in free text were not checked (`data-boundary.md:36`).
- **Kind:** evidence gap. The claim holds for JS5 per probe 4, whose output is now saved.

## What the review got wrong or overstated

- **F2:** "every authorization case is SYNTHETIC". L06 is LIVE.
- **F3:** applies the brief's 50% to the stratified set. The live run skipped 97.2%.
- **F4-C:** "refuses to run without `--live`" is true, but the revocation apply made 0 requests.
- **F6:** reads the honesty rule as requiring every relied-on Claude response to be shown.
- **F7:** "one artifact for two requirements". Step 1 also has its own test.
- **F12:** "a wrong version per property" is not what APPROVAL §7 says, and tests exist for the 404, budget and escalation cases.

Everything else checked is as the review states.

## What this check could not do

- **Judge** whether a finding is genuine. That is mine.
- **Re-run the review,** or check findings the reviewer might have reached with tools it did not have (git history, running code).
- **Verify the review's "met" list** beyond the spot checks above.
