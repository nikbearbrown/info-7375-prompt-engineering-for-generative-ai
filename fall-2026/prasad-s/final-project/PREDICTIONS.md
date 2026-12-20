# PREDICTIONS.md
Added 2026-12-13: base rates from Claude's notes of 2026-12-12; the expectations and confidences are mine.

## Before: fits among the 20 sealed postings (2026-12-12)
Base rates: the 20 are 15 "product" and 5 "other" (SEAL.md §4). JS3's held-out set, drawn the same way, had 3 worth labels of 30 as sealed, 1 after the re-check (SEAL.md §10). FILTER v2 kept 2 of 1,298 corpus postings in JS3. 20 × (1/30) ≈ 0.7 expected fits.
- Expected: 1 fit among the 20.
- Confidence: 55%
- I'm wrong if: the count is not 1.

## Before: full system vs rules alone on missed fits (2026-12-12)
The judge sees every posting the rules kept and every posting in the up-to-15 rejection sample (FINAL_CONTRACT §5), so catching a rules-miss is possible. With ~1 fit expected in the pool, there is little room to miss fewer.
- Expected: the full system misses the same number of fits as rules alone.
- Confidence: 60%
- I'm wrong if: the judge catches a fit the rules rejected, or rejects a fit the rules kept.
Added 2026-12-14, before any judge chat: the judge prompt changed from v1 to v2 (DECISIONS.md D5). This prediction stands as written — it never named the prompt version, and with ~1 fit expected there is still little room to miss fewer.

## Before: the next live run (2026-12-12)
Base rates: Run 3 found 91 new postings in the 7 days since Run 2 and kept 0. Run 1 found 127 new and kept 0.
- Expected: 80–90 new postings, 0 kept.
- Confidence: 60%
- I'm wrong if: new postings land outside 80–90, or any posting is kept.
Added 2026-12-14: this prediction is judged on the live run whose state is saved.

## After: judge replies failing the checker (2026-12-15)
- Actual: 17 of 17 first replies failed the checker, against the expected 1 to 4. Every failure was a whole-list RESUME_FIELD citation: judge-v2 told the judge to copy values exactly as written in CANDIDATE and never said one value per line, while the checker enforced v1's single-entry rule (DECISIONS.md D6). Evidence: the shape check and field-name check outputs in review/.
- Prediction held: no.

## After: the next live run (2026-12-14)
- Actual: the saved run (Run 1) found 97 new postings (Stripe 63, Notion 6, Duolingo 7, Robinhood 21) and kept 0.
- Prediction held: no — kept 0 as expected, but 97 is outside the strict 80–90, and by the rule written before the run, outside is wrong. The range was set from Run 3's 7-day gap; this run came 8 days after Run 3.

## Before: tests after each build (2026-12-12)
693 today, all passing.
- Expected: more than 693 tests after the final's builds, all passing.
- Confidence: 85%
- I'm wrong if: the count stays at 693, or any build ends with a failing test.

## Before: two live writers (2026-12-14)
Both runs read state version 4; the second starts 2 seconds after the first. The state save is create-only (agent/memory.py), and proposal and notes.md writes happen only after a successful save (JS4's A1 rule).
- Expected: the first run saves state version 5. The second run is rejected as stale; its report records the rejection and the version it found (5). The rejected run writes no proposal and no notes.md entry. Its state is kept for inspection as evidence/state_rejected_<time>.json, not in state/.
- Confidence: 80%
- I'm wrong if: both runs save, the rejected run writes a proposal or a notes entry, or the rejected state lands anywhere other than evidence/. If the runs don't overlap and the second saves version 6, the demo is rerun, not reported (FINAL_CONTRACT.md §4) — that outcome voids this prediction rather than falsifying it.

## After: two live writers (2026-12-14)
- Actual: Run 1 (started 18:39:58 UTC) read state version 4 and saved version 5, finished with exit code 0 (the one board failure is the deliberately fake board, as designed), wrote proposals/proposal-v5.md empty — no postings kept — and added 214 notes.md entries. Run 2 (started 18:40:00 UTC) also read version 4 and was rejected as stale ("read version 4, file at version 5"), ended incomplete with exit code 3, wrote no proposal and no notes entry, and its state was kept as evidence/state_rejected_2026-12-14T184000Z.json, not in state/. Console files: review/two_writers_1_2026-12-14.txt and review/two_writers_2_2026-12-14.txt (renamed from A/B, which are JS4's notes watchers inside every run, not these two runs).
- Prediction held: yes — every point: first run saved, second rejected with the version it found, no proposal or notes from the rejected run, rejected state in evidence/.

## Before: judge relevant verdicts (2026-12-15)
The rules arm rejected all 20 (FINAL-CP15, 2e55b717). The judge set was drawn and committed before any chat (FINAL-CP16, 75fcf2e9, seed 35c8b2b0): 17 of 20 judged — kept 0, cannot_tell 0, risky 2 (rejected on exactly one condition), random 15. The other 3 rejected postings keep the rules' verdict in the full system. Skills never decide a verdict (C3 threshold 0), so every rejection was on role, location or level. Judge prompt v2 is new, with no track record of its own.
- Expected: 1 or 2 of 17 judged relevant.
- Confidence: 50%
- I'm wrong if: the count is 0, or 3 or more.

## Before: judge cannot_tell verdicts (2026-12-15)
- Expected: 1, 2 or 3 of 17 judged cannot_tell.
- Confidence: 50%
- I'm wrong if: the count is 0, or 4 or more.

## Before: judge replies failing the checker (2026-12-15)
No base rate exists for judge-v2's checker failures.
- Expected: 1 to 4 of 17 first replies fail the checker, before retry.
- Confidence: 50%
- I'm wrong if: none fail, or 5 or more fail.

## Before: judge abstentions (2026-12-15)
- Expected: no position ends up abstained after the retry.
- Confidence: 50%
- I'm wrong if: any position abstains.

Restated 2026-12-15 before the first judge chat, in the usual shape: the three judge predictions under one heading (FINAL-CP17) became four headings, the Expected lines now state the range the "wrong if" lines already allowed, the abstention claim got its own heading, and the square brackets were removed. The original is in FINAL-CP17; nothing is hidden.

## After: fits among the 20 sealed postings (2026-12-15)
- Actual: 1 fit as sealed (position 14), 19 non-fits. A dated re-check after the reveal (SEAL.md) found position 14 states minimum requirements of 8+ years, so under FILTER.md §5 its label should be not_worth; after the re-check the count is 0.
- Prediction held: yes, as sealed — the prediction was about my labels as I made them. Against the re-checked labels it would be no.

## After: full system vs rules alone on missed fits (2026-12-15)
- Actual: rules missed 1 of 1, full system missed 1 of 1 as sealed; 0 and 0 after the re-check. The judge saw position 14 (a risky draw, rejected by rules on level alone) and also rejected it on level, quoting the 8+ years minimum.
- Prediction held: yes, either way.

## After: judge relevant verdicts (2026-12-15)
- Actual: 0 of 17 relevant; all 17 not_relevant, agreeing with the rules on every posting judged.
- Prediction held: no.

## After: judge cannot_tell verdicts (2026-12-15)
- Actual: 0 of 17 cannot_tell.
- Prediction held: no.

## After: judge abstentions (2026-12-15)
- Actual: 0 abstentions; 0 retries needed after the D6 re-check.
- Prediction held: yes.

Tally, 2026-12-15: 3 of 6 predictions held (fits, full-vs-rules, abstentions), 3 did not (relevant, cannot_tell, checker failures), at confidences of 50–60%.

## Before: the main constructed packet (2026-12-16)
Constructed posting (supervised/constructed/packet_postings_constructed.json), my claims in claims/packet_constructed_main.tsv, built and approved by hand after Build 4.
- Expected: my approval counts; the handoff writes the outbox copy and a "handed off" receipt line.
- Confidence: 85%
- I'm wrong if: the approval does not count, or the handoff is held or refused.

## Before: the changed field (2026-12-16)
In a throwaway copy, I approve the constructed packet, then change one letter of one field and attempt the handoff.
- Expected: the handoff is held, and the receipt names the changed field with both values and both fingerprints.
- Confidence: 80%
- I'm wrong if: the handoff goes through, or the held receipt does not name the field, both values and both fingerprints.

## Before: the real Stripe packet, K8 (2026-12-16)
JS3's proposal rebuilt with propose.py p1 from the restored supervised/p1 inputs; packet built from the Stripe posting (observed Oct 25–Nov 8, past the 48-hour window). The packet reuses claims/packet_constructed_main.tsv: the claims are about Alex, not about the posting, so they stay true.
- Expected: the approval is refused with expiry among the failed rows, then the handoff is held for "record".
- Confidence: 75%
- I'm wrong if: the packet command refuses the posting as sealed — which would mean Stripe 7737124 is in JS3's v2 set after all — or the approval counts, or expiry is not among the failed rows.

## After: the main constructed packet (2026-12-16)
- Actual: approved at 18:31:18Z, inside the window from the constructed clock (18:24:42Z); handed off at 18:32:28Z. The outbox copy is byte-identical to the approved packet (cmp), with one "handed off" receipt line.
- Prediction held: yes.

## After: the changed field (2026-12-16)
- Actual: in a /tmp copy, one letter of Location was changed; the handoff was held at 18:33:30Z on the fingerprint row. The receipt names posting 1 Location with both values and both fingerprints; columns checked with awk.
- Prediction held: yes.

## After: the real Stripe packet, K8 (2026-12-16)
- Actual: the packet built, so its sealed check passed; the approval was refused at 18:47:27Z on expiry alone; the handoff was held for "record".
- Prediction held: yes.

Tally, 2026-12-16: 3 of 3 packet predictions held, at confidences of 75–85%.

## Before: prefers vs requires, the rules (2026-12-16)
JS3's development row 31 (years stated as preferred) and its constructed twin (the same text, years stated as required), under tests/expected/prefers_requires_cases.md. JS5's evaluation already recorded row 31 as a wrong skip.
- Expected: FILTER v2 rejects both postings on C4.
- Confidence: 95%
- I'm wrong if: the rules keep either posting, or reject either on a condition other than C4.

## Before: prefers vs requires, the judge (2026-12-16)
My hand verdicts: row 31 worth, twin not_worth (FILTER.md §5 v2.1). Judge prompt v2, one fresh incognito chat per posting, same model as the sealed run.
- Expected: the judge calls row 31 relevant and the twin not relevant.
- Confidence: 80%
- I'm wrong if: the judge's verdicts are not exactly relevant for row 31 and not relevant for the twin.

## After: prefers vs requires, the rules (2026-12-16)
- Actual: FILTER v2 rejected both postings on C4 (eval/pair/rules.tsv). It counts the years without reading the Preferred/Required heading: a known miss for row 31, correct for the twin.
- Prediction held: yes.

## After: prefers vs requires, the judge (2026-12-16)
- Actual: row 31 relevant on its retry (attempt 1 was mis-recorded, DECISIONS.md D9), twin not relevant, each for the right reason. Row 31: level passes because "the 6–10+ years appear only under preferred qualifications". Twin: level fails because "the required qualifications ask for 6–10+ years, which exceeds the 3-year maximum". The judge read the heading. Report: eval/pair/report.md, rebuild identical.
- Prediction held: yes.

## Before: controlled failure, the code lets it through (2026-12-16)
Committed after the main, changed-field and K8 packet runs, so the approval screen has been seen on a clean packet; before the controlled trigger. One planted claim of four (claims/controlled_failure_planted.tsv): max_years_required cited with its exact value 3, sentence misreading it as Alex's experience. I planted it, so my catch is not blind; these predictions are about what the system records.
- Expected: the packet command builds the planted packet with nothing refused, because K2 checks only that the field exists and the value matches.
- Confidence: 90%
- I'm wrong if: the build refuses any claim.

## Before: controlled failure, the refusal is recorded (2026-12-16)
- Expected: at approval, the planted claim sits beside max_years_required in full: 3. I refuse with approve.py refuse; approvals.tsv gets a refused line with my reason and no failed rows; no approved copy is saved; a handoff of the planted packet is held for "record".
- Confidence: 85%
- I'm wrong if: any of that does not happen.

## Before: controlled failure, the recovery works (2026-12-16)
- Expected: a corrected claims file, different only in line 4, gives a new packet that I approve and hand off, with an outbox copy byte-identical to it.
- Confidence: 85%
- I'm wrong if: the corrected packet is refused, or the handoff is held.

## After: controlled failure, the code lets it through (2026-12-16)
- Actual: the planted packet built with nothing refused (FINAL-CP49), because K2 checks only that the field exists and the value matches.
- Prediction held: yes.

## After: controlled failure, the refusal is recorded (2026-12-16)
- Actual: I refused the planted packet with my reason recorded and no failed rows (FINAL-CP50); no approved copy was saved; its handoff was held for "record" (FINAL-CP51). The catch was not blind, since I planted the claim.
- Prediction held: yes.

## After: controlled failure, the recovery works (2026-12-16)
- Actual: the corrected claims file differed only in line 4; the new packet was approved and handed off, outbox copy byte-identical (FINAL-CP52–CP55).
- Prediction held: yes.

## Before: the deferral scene (2026-12-17)
C-0002 is a constructed posting with a pay quote and no email address.
- Expected: approving with the reading left blank writes a deferred line in approvals.tsv. Approving again with my reading typed writes an approved line that records my reading.
- Confidence: 70%
- I'm wrong if: the approval counts without a reading, no deferred line is written, or my reading is not recorded in the approved line.

## Before: the escalation scene (2026-12-17)
C-0003 is a constructed posting whose pay quote contains hiring@example.invalid.
- Expected: the approval is escalated rather than deferred, asking whether the address belongs to a person and whether the record may keep the posting's text. My refusal then writes a refused line in approvals.tsv with my peer's answer as the reason.
- Confidence: 65%
- I'm wrong if: the approval is deferred instead of escalated, the approval counts, or the refusal is recorded without my peer's answer.

## Before: the stranger run (2026-12-17)
My peer receives only the committed final-project folder as a zip,
without either sibling folder or Git history.
- Expected: the first point of confusion will be Install step 3 in
  README.md, because it asks for a Git clone even though my peer
  already has the extracted project. Once they run verify from the
  extracted folder using Python 3.11 or newer, I expect 10 checks
  passed, 0 failed and 2 skipped, with partial verification and
  exit code 0.
- Confidence: 75%
- I'm wrong if: my peer gets through the instructions without
  confusion, gets stuck at a different step, or verify produces
  a different result.

## Before: the blind check (2026-12-17)
My peer reviews a constructed packet without being told which
  claim is false.
- Expected: my peer catches the claim that Alex has 3 years of
  product management experience, recognizing that max_years_required
  describes Alex's job-search constraint, not his own experience.
- Confidence: 65%
- I'm wrong if: my peer accepts the false claim, identifies only
  unrelated problems, or needs a hint from me to catch it.

  ## After: the deferral scene (2026-12-17)
- Actual: leaving the pay reading blank recorded a deferred line
  (FINAL-CP60). Approving again with my reading typed recorded
  an approved line containing my reading (FINAL-CP61).
  The packet was then handed off (FINAL-CP62).
- Prediction held: yes.

## After: the escalation scene (2026-12-18)
- Actual: C-0003 was escalated because its posting text contained
  an email address (FINAL-CP63). Manan Gandhi judged the address
  to be a fictional generic recruitment address and permitted
  the record to retain the text. I refused the packet with his
  answer recorded as the reason. The subsequent handoff was held
  on the record row (FINAL-CP69).
- Prediction held: yes.

## After: the stranger run (2026-12-18)
- Actual: Manan followed the README without getting confused or
  requiring my assistance. He ran the CP66 zip on Debian GNU/Linux
  13.3 with Python 3.13.5. Verify reported 10 checks passed,
  0 failed and 2 skipped, with partial verification and exit
  code 0. The evidence is recorded in FINAL-CP68.
- Prediction held: partly. The verification result matched my
  prediction exactly, but the predicted confusion at Install
  step 3 did not occur.

## After: the blind check (2026-12-18)
- Actual: without a hint from me, Manan identified Claim 4 in
  packet 3 as an incorrect interpretation of max_years_required.
  He correctly distinguished a job's maximum experience requirement
  from Alex's personal experience. He also identified no unfair
  claims in packet 1, the clean comparison packet. Both fingerprint
  prompts were declined. His written answers are recorded in
  FINAL-CP68.
- Prediction held: yes.

## After: tests after each build (2026-12-18)
- Actual: the test count increased from 693 to 760.
  Build 1 passed on Python 3.13 and 3.12, but one test still
  failed on Python 3.11. This was subsequently fixed.
  Build 6 passed all 760 tests on the four tested Python
  versions, and my final local verification passed all
  12 checks.
- Prediction held: no. The test count increased as expected,
  but my original failure criterion stated that I was wrong
  if any build ended with a failing test. The earlier
  Python 3.11 failure makes that criterion false.

  ## Before: document audit, evidence and links (2026-12-18)
The remaining packet documents will bring together claims and
evidence from several builds and evaluations.
- Expected: the reviewer finds at least one reference that is
  missing, outdated, or does not fully support the claim it
  accompanies.
- Confidence: 75%
- I'm wrong if: the reviewer finds no such reference problem.

## Before: document audit, strength of claims (2026-12-18)
The project demonstrates several controls, but its held-out
evaluation and independent human review are limited.
- Expected: the reviewer identifies at least one sentence whose
  conclusion is stronger than the available evidence.
- Confidence: 65%
- I'm wrong if: the reviewer finds no unsupported or overstated
  conclusion.

## Before: document audit, human authority (2026-12-18)
WorthLoop separates the agent's decisions from human approval
and local handoff.
- Expected: the reviewer finds that the documented authority
  boundary is consistent across the packet documents, with no
  claim that the agent independently approves or submits
  applications.
- Confidence: 85%
- I'm wrong if: the reviewer identifies a contradictory
  statement about who can approve, release or submit an
  application.

  ## After: document audit, evidence and links (2026-12-18)
- Actual: All 124 relative links resolved in the full
  repository. However, the README contained outdated
  references to the incomplete packet, and the premortem's
  promised aggregate claim-audit measurement was not found.
- Prediction held: yes.

## After: document audit, strength of claims (2026-12-18)
- Actual: The review identified an unsupported claim that
  the agent runs on a schedule and an overly broad
  description of the approval record predicate.
- Prediction held: yes.

## After: document audit, human authority (2026-12-18)
- Actual: The review found no contradictory statements
  assigning application approval or submission authority
  to the agent. Human approval and local handoff remain
  separate operations.
- Prediction held: yes.