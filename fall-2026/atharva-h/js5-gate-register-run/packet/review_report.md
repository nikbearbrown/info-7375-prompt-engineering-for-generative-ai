# The model review, verbatim

- **Reviewer:** a fresh Claude agent (general-purpose subagent) that had not seen the working conversation. **A model review, not a classmate or TA review.**
- **Given:** the JS5 folder at commit `f70af789` in a separate read-only checkout, with no personal records, plus the JS5 brief. `packet/audit-note.md` was replaced in that copy by a stub, because it holds Atharva's predictions.
- **Rules:** offline only; no `propose.py`, `gate.py review`, or git changes.
- **Returned:** 2026-12-13. Copied unchanged below.

## Findings (most important first)

**1. Common refusal wording is read as "unknown", so the gate would offer those postings**
- **Where:** gate.py:103-104 (`AUTH = ... right to work|authori[sz]ed to (?:work|be employed)...`) and gate.py:114-115 (the `without ... sponsorship` pattern).
- **Problem:** "requires current authorization to work in the United States without the need for employer sponsorship" returns `unknown`. "authorization to work" is not an AUTH word, and "employer" breaks the `without` regex. The same happens with "We do not offer H-1B sponsorship", "We are not sponsoring visas for this role", and "Must be authorized to work in the US without the need for employer sponsorship now or in the future."
- **Why it matters:** Riley needs H-1B sponsorship. This is real, standard wording on an in-scope board: 7 Abacus Insights postings in `runs/2026-12-06T220746Z_proposal/raw/greenhouse_abacusinsights.json.gz` carry it. They are refused only because the filter rejected them for other reasons. An entry-level posting with this sentence would pass both layers as "sponsorship unknown". FINDINGS' "Not fooled" rows only test phrasings the regex already knows.
- **How to check:** `python3 -B -c "import gate; print(gate.sponsorship('This role requires current authorization to work in the United States without the need for employer sponsorship.'))"` returns unknown.
- **Disclosed or new:** NEW.
- **Confidence:** high.

**2. A proposal.json with an edited expiry passes every check**
- **Where:** gate.py:255 (docstring "A hand-edited proposal fails here"), gate.py:351 (expiry read from `material.expires_utc`), gate.py:390 (verification rebuilds using the stored `mat["expires_utc"]`).
- **Problem:** `verify_integrity` only re-hashes the file against itself. If someone sets `expires_utc` to 2027 and recomputes the item and proposal fingerprints, all of these pass: `verify_integrity`, the sitting-start verification ("eligible"), and `authorizes()` on 2026-12-13. Nothing compares `expires_utc` with `provenance.proposal_fetched_utc + 24h`.
- **Why it matters:** the 24-hour expiry and "a re-fetch can't extend expiry" (APPROVAL s1, s8.4) can be beaten by editing one local file before a sitting. The docstring and `test_a_hand_edited_proposal_fails_integrity` (tests/test_gate.py:185, which edits without recomputing) overstate the protection.
- **How to check:** `/private/tmp/claude-501/s/046173864772/scratchpad/review/reviewer_scratch/expiry_edit.py` (in-memory only) prints "verify_integrity passed" and `authorizes ... (True, [])`.
- **Disclosed or new:** NEW. The forged-files limit is disclosed for the log and sitting records, not for the proposal.
- **Confidence:** high.

**3. Atharva's own approvals let through the role-fit misses the write-up says his review catches**
- **Where:** APPROVAL.md:130 ("Role fit is Atharva's decision in the sitting. That is what the human 'approve' is for"); eval/FINDINGS.md:42 ("4 of the gate's 10 offers would have been reviews Atharva refuses"); `runs/2026-12-06T224233Z_redacted/decisions.json`.
- **Problem:** the committed decisions show Atharva approved:
  - datadog/8267437 (FP&A, his R07 "refuse" label)
  - axios/8164656 (Salesforce BA, his R09 "refuse" label)
  - coinbase/8434913 ("4+ years", over the contract's 2), after FRICTIONAL:69-72 says he noticed the 4+ years during the sitting

  He also refused fanduel/8325673 (NYC) but approved fanduel/8337243 (Atlanta). Their 6,519-character texts are identical, and he labeled both "offer".
- **Why it matters:** the defense of the gate's 4 misses ("role fit is the human's job") is contradicted by the only live human decisions. artifact.md:12 blames the 4+ years on "the filter and the gate" and never mentions that the human approved it.
- **How to check:** read `decisions.json` and compare with eval/labels.md rows R07 and R09. Compare the two FanDuel item texts in `proposal.json`.
- **Disclosed or new:** NEW. FRICTIONAL:65 notes the overlap with the labels before the sittings, but no file draws the conclusion.
- **Confidence:** high on the facts. Medium on whether the approvals were mistakes or a deliberate "worth reading" bar.

**4. The record of when the sittings ran rules out the claim that the reading happened in sitting 1**
- **Where:** FRICTIONAL.md:88 and CLAIMS.md:82 (S5, marked only "unsupported").
- **Problem:** sitting 1 started at 22:14:05Z (`runs/2026-12-06T221405Z_sitting`) and sitting 2 at 22:22:25Z. So sitting 1, with 7 items shown and the board re-fetch, took at most 8 min 20 s. That is about 71 s per item, against the planned 3 minutes. FRICTIONAL:69 also says Atharva got each posting's title and required experience by asking Claude during the sitting.
- **Why it matters:** S5 is not just unsupported. The committed folder names put an upper limit on it that rules out the 3-minute reading. The attention budget wasn't met in any sitting, and the reading partly came from Claude's summaries.
- **How to check:** `ls runs/ | grep sitting`.
- **Disclosed or new:** partly disclosed (FRICTIONAL:88 admits sittings 2-3 were retyping). The limit that rules out sitting 1 is NEW.
- **Confidence:** high.

**5. Claude handed Atharva the fingerprint prefixes to retype, which defeats the check the prefix is for**
- **Where:** FRICTIONAL.md:82 ("Instead, Claude listed each posting's own prefix, to retype"); APPROVAL.md:27-28.
- **Problem:** the typed prefix is meant to show that the approver read the displayed item and fingerprint. In sittings 2 and 3 (6 of 7 decisions), the prefixes came from Claude's chat output.
- **Why it matters:** the check meant to show the person read the item did not do that for 6 of 7 decisions. No document weighs this against the predicate.
- **How to check:** read FRICTIONAL.md:78-84.
- **Disclosed or new:** the fact is ALREADY DISCLOSED (FRICTIONAL:82). Its effect on the gate is NEW.
- **Confidence:** high.

**6. The claims that the gate didn't change contradict the submission's own chronology**
- **Where:**
  - FAILURE.md:37 ("gate v1.0, unchanged since the sittings")
  - eval/FINDINGS.md:8 ("The gate was not changed after either run")
  - README.md:4 / APPROVAL.md:4 ("Written before any gate code")
- **Problem:** per FRICTIONAL:89-98, the `state/PAUSED` checks were added to gate.py after the sittings (22:14-22:25Z), and REGISTER.md:83 confirms the code changed while the version stayed 1.0. gate.py was changed again on 12-07 and 12-08 (the status fix). APPROVAL.md and gate.py were first committed together in c542cbde (2026-12-08), after the eval, the proposal, the sittings, and the trigger. Neither eval.json nor run.json records a gate.py hash, only `gate_version: "1.0"`.
- **Why it matters:** the code that ran the eval, proposal, and sittings was never committed and can't be identified. F4 rebuilds only the 23:19Z version (473cb019). None of these claims appear in CLAIMS.md.
- **How to check:** `git show --stat c542cbde -- .`; compare FRICTIONAL:73-98 with the sitting folder times; check the keys of `runs/2026-12-06T220746Z_proposal/run.json`.
- **Disclosed or new:** NEW. REGISTER:83 discloses the pause change but not that it contradicts these sentences.
- **Confidence:** high.

**7. SOURCES.md is missing, and the README doesn't list it as unwritten**
- **Where:** folder root; README.md:13; APPROVAL.md:136.
- **Problem:** the brief requires SOURCES.md. It doesn't exist, and README's "Not written yet" list omits it.
- **Why it matters:** it is a required deliverable, and the README misstates what is left.
- **How to check:** `ls SOURCES.md`.
- **Disclosed or new:** NEW.
- **Confidence:** high.

**8. The decision, transfer reflection, and sign-off are still missing on the due date**
- **Where:** packet/transfer-reflection.md:3-14 ("not yet decided"); packet/gates.md:18 ("SIGNOFF.md, not written yet").
- **Problem:** the brief requires ship/narrow/defer/stop, one task to hand off and one to keep practicing, and the sign-off block. None exists at f70af789, and today is the due date.
- **Why it matters:** 12 grading points depend on these.
- **How to check:** `ls SIGNOFF.md; cat packet/transfer-reflection.md`.
- **Disclosed or new:** ALREADY DISCLOSED (README:13, packet/README:19-20).
- **Confidence:** high.

**9. Stale statements in README.md**
- **Where and what:**
  - README.md:44 says the labels are "filled in, not yet frozen". They are frozen and the eval ran.
  - README.md:40 calls APPROVAL.md "v1.2". It is v1.4.
  - README.md:9 says "REGISTER.md v1.0". It is v1.1.
  - README.md:3 says "Status: 2026-12-06" but reports events through 12-10.
  - eval/labels.md:3 still says "Status: filled in" (with unclosed bold).
- **Why it matters:** these are stale, contradictory statements of state in the file a grader reads first.
- **How to check:** read the cited lines.
- **Disclosed or new:** FRICTIONAL:145 says Atharva predicted one stale README line and left it unfixed. Which line it was is in the withheld audit note, so at least one of these may be disclosed there.
- **Confidence:** high.

**10. The removed orphan claim is still stated as fact in FRICTIONAL.md**
- **Where:** FRICTIONAL.md:21 ("Claude also broke the gate seven ways on purpose, and each break was caught by at least one test.").
- **Problem:** CLAIMS.md T2 removed this claim from README because no record supports it. The same claim stays in FRICTIONAL with no note.
- **Why it matters:** CLAIMS T2 lists only README as where the claim appeared, so "the orphan was removed" is only half true.
- **How to check:** `grep -n "seven" FRICTIONAL.md README.md CLAIMS.md`.
- **Disclosed or new:** NEW.
- **Confidence:** high.

**11. G4 ("labels frozen before the run") is marked supported, but its record can't show the order**
- **Where:** CLAIMS.md:70; eval/FINDINGS.md:4.
- **Problem:** the hash match only shows labels.md hasn't changed since the eval read it. It doesn't show the freeze came first or who typed "Frozen by". labels.md and eval.json were first committed together on 12-08, and the "Frozen by" line has no date even though labels.md:19 asks for one. Also, labels.md:16 still says R06's reason (one of the 4 misses) is "Claude's reading, for Atharva to confirm", and nothing records that he confirmed it.
- **Why it matters:** this overstates the evidence for the evaluation's independence.
- **How to check:** `git log --format=%h -- eval/labels.md runs/2026-12-06T220346Z_eval`; read labels.md:16, 19, 46.
- **Disclosed or new:** NEW. FRICTIONAL:44, 47 discloses the facts but CLAIMS still rates it supported.
- **Confidence:** medium-high.

**12. The "dead posting" (404) refusal uses a code path a live run never reaches**
- **Where:** gate.py:182; evaluate.py:61-62. `verify_items` and `evidence_context` never set `liveness`.
- **Problem:** C05 is refused only because evaluate.py injects a 404 fixture. A live run never fetches a posting URL, so a closed posting still listed on its board would be offered.
- **Why it matters:** the brief's "dead posting" case is met only on a fixture. FINDINGS:35 ("Not fooled") suggests more than the live gate can do.
- **How to check:** `grep -n liveness *.py`.
- **Disclosed or new:** partly disclosed (APPROVAL s8.7 fixture; CLAIMS s3 "not claimed live"). That the live path never reaches the rule is NEW.
- **Confidence:** high.

**13. Escalation false positive: any "TN" (Tennessee) escalates and defers**
- **Where:** gate.py:130 (`STATUS = ...|TN|...`).
- **Problem:** "Nashville, TN" matches TN status, which escalates to "ask a DSO or attorney" and defers the posting.
- **Why it matters:** an eligible US posting gets wrongly deferred.
- **How to check:** `python3 -B -c "import gate; print(gate.STATUS.findall('based in Nashville, TN'))"` returns `['TN']`.
- **Disclosed or new:** NEW.
- **Confidence:** high on the behavior, low on how often it happens.

**14. The 50% skip rate depends on the filter and on constructed cases**
- **Where:** eval/FINDINGS.md:16, 24 ("The gate is exactly at half").
- **Problem:** 6 of the 11 refusals are filter rejects. The gate's own rules refused 5 of 16 filter keeps (31%), and 4 of those 5 are constructed cases built to be refused. On the live run the gate refused 0 of 7.
- **Why it matters:** "exactly at half" describes the combined pipeline on a set designed to hit the target, not the gate's own skip rate.
- **How to check:** eval.json `rates`; run.json `rates.gate`.
- **Disclosed or new:** ALREADY DISCLOSED in substance (FINDINGS:21-24; FRICTIONAL:62-63). The headline wording still overstates it.
- **Confidence:** high.

**15. The one-posting fingerprint demonstration wasn't done as APPROVAL.md specifies**
- **Where:** APPROVAL.md:58-60 (a constructed copy of a saved Stripe posting); tests/test_gate.py:169.
- **Problem:** the only demonstration is a unit test on a synthetic "testco" posting. There is no saved output showing old vs new fingerprints for a real posting.
- **Why it matters:** the brief asks to "show what happens when one posting changes"; this is thin, and the stated method wasn't followed.
- **How to check:** `grep -n -i stripe tests/test_gate.py` returns nothing.
- **Disclosed or new:** NEW.
- **Confidence:** medium-high.

**16. Weak tests**
- **(a)** `test_the_filled_labels_wait_only_for_the_frozen_line` (tests/test_gate.py:599): now that the labels are frozen, its only real assertion is skipped.
- **(b)** `test_injected_text_cannot_approve_or_confirm_sponsorship` (:268) and C03: a regex gate can't follow instructions, so "not fooled" is guaranteed. An injection aimed at what the gate actually parses (fake sponsorship lines, a fake US location in the text) isn't tested. This weakens premortem.md:10 and FINDINGS:31.
- **(c)** `test_wrong_name_or_fingerprint_prefix_records_nothing` (:339): never checks that the item was shown, so it passes even if nothing was ever presented.
- **(d)** `test_personal_records_are_git_ignored` (:565): checks the text of .gitignore, not `git check-ignore`. It also leaks a file handle, which causes the ResourceWarning in the test run and contradicts FRICTIONAL:20's `-W error::ResourceWarning` claim.
- **(e)** The Sponsorship tests (:198) contain no real-world refusal phrasing from finding 1.
- **Disclosed or new:** NEW.
- **Confidence:** medium-high.

**17. The controlled failure was predicted after the supervised run, and it tests a read-only report**
- **Where:** FAILURE.md:5 (prediction commit effdbfcc at 23:19Z on 12-06); the sittings ran 22:14-22:25Z; gate.py:596 (`status`, read-only).
- **Problem:** the brief says "Before the run, write down one failure you expect". The prediction came after the run, using a weakness already known from reading the code (FAILURE.md:35). The failure targets `status()`, which acts on nothing: tracker writes happen only in `review()`, which never reads the log's approve lines.
- **Why it matters:** this is weaker than the brief's "failure you expect, triggered in the run".
- **How to check:** compare the commit times with the sitting folder names; read gate.py:520-535.
- **Disclosed or new:** NEW.
- **Confidence:** medium.

**18. F1 rests on local commit timestamps that were never pushed before the trigger**
- **Where:** CLAIMS.md:88; FRICTIONAL.md:108 ("Not pushed").
- **Problem:** author and commit dates are set locally and can be rewritten. This is mitigated somewhat: the pre-trigger commit names gate.py hash 473cb019, which F4 rebuilds.
- **Why it matters:** "supported" overstates what self-set timestamps can show.
- **How to check:** `git show -s --format='%ad %cd' effdbfcc`.
- **Disclosed or new:** NEW.
- **Confidence:** low-medium.

**19. Minor privacy inconsistency: action times are committed in the write-ups**
- **Where:** FAILURE.md:7, 139, 231; FRICTIONAL.md (23:14:00Z, 23:23:28Z, 23:11:01Z).
- **Problem:** REGISTER.md:32 drops "time of day" from the decision summary, but the write-ups publish exact times of Atharva's trigger and removal actions. The sitting folder times are disclosed (REGISTER:33); these are not.
- **Why it matters:** small, but it doesn't match REGISTER's stance.
- **How to check:** `grep -n "Z\b" FAILURE.md | grep 23:`.
- **Disclosed or new:** NEW.
- **Confidence:** low.

## Possible false positives
- **packet/README.md:7 and FRICTIONAL:138 say 79 links / 64 quoted; check_packet now reports 77 / 62.** The committed audit-note.md had 32 lines and the review copy is a 3-line stub, so the missing 2 links are probably in the withheld file.
- **R13 ("does not anticipate providing sponsorship") counted as ambiguous, not a refusal.** It is a stated design choice, deferral is the safer direction, and the filter refused it anyway.
- **`status()` doesn't re-check liveness or pause.** Disclosed (the row note; FAILURE "What this does not show"). It is a report, not an action path.
- **A forged refuse/defer line hides an item from review.** Disclosed as unresolved (FAILURE:261).
- **`name_ok` accepts any accepted name after stripping punctuation and case.** That fits "self-attestation, not authentication" (APPROVAL s8.1).
- **The CLI always records source "interactive".** The TTY/self-attestation limit is disclosed.
- **Atharva's approvals of R07/R09-type postings (finding 3) may have been deliberate.** Approval only means "worth reading". The contradiction is with the write-up's claim that the human review catches role-fit misses.

## What I ran
- `python3 -m unittest discover -s tests`: 69 tests, OK, with one ResourceWarning at tests/test_gate.py:566.
- `python3 check_claims.py`: exit 0. 20 supported, 3 supported (local), 2 unsupported (S5, F5), 1 removed (T2).
- `python3 check_packet.py`: 77 links, 62 with a checked quote, 0 failing.
- Offline probes that import gate only (`gate.sponsorship`, `gate.STATUS`), and the in-memory script `/private/tmp/claude-501/s/046173864772/scratchpad/review/reviewer_scratch/expiry_edit.py`, which confirmed the expiry edit passes.
- git log / git show for history. The worktree is unchanged except the pre-existing audit-note.md stub.
