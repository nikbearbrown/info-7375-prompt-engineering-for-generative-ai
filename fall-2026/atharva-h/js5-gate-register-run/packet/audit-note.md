# 9. Audit note and Gap Account

**Status: predictions written and committed (`f70af789`); review returned and judged by Atharva (2026-12-13); Gap Account written by Atharva (2026-12-13).** This document is Atharva's. Claude copied Atharva's words below unchanged.

## 1. The review setup (Atharva's decisions, verbatim)
> 1. Use a fresh Claude agent that has not seen our conversation as the reviewer. Record it as a model review, not a classmate or TA review.
> 2. Give the reviewer the JS5 folder at a recorded local commit and the JS5 brief. Include `FRICTIONAL.md`, but ask it to separate problems already disclosed there from new findings. Freeze the current changes before the review, tell me the commit hash, and do not push. Keep my ignored personal records out of the review copy.
> 3. Ask it to look for unsupported claims, gate bypasses, privacy leaks, weak tests, and overstatements. Each finding needs a file and line, why it matters, and a way to check it. I want possible false positives reported too.
> 4. It may run the offline tests, `check_claims.py`, `check_packet.py`, and the `crosscheck.py` tests. Do not let it run network commands or `gate.py review`. A clean-clone `crosscheck.py` result with zero private records does not verify my real decisions.

## 2. Atharva's predictions, written before the review (verbatim)
> 5. My prediction, before the review: about six findings—roughly four genuine issues or evidence limits and two false positives. That is a prediction, not a target.
>
> 6. My predictions by area: In the gate, I expect the already documented forged-refusal gap. In the evaluation, I expect a question about generalizing the selected set’s 11/22 refusal rate. In privacy, I expect the reviewer to note that local decision records cannot be verified from the committed folder; the disclosed recruiter tags may produce a false alarm. In the controlled failure, I expect it to note that matching local files cannot establish who made a decision. In the packet, I expect it to notice that `check_packet.py` checks quoted text but not whether a link supports the surrounding claim. In the write-up, I expect a stale statement—for example, the README file table says the labels are “not yet frozen” even though other sections say they were frozen and evaluated.
>
> 7. I most expect a finding about local-only decision evidence or the forged-refusal gap. I would be most surprised by a reproducible off-list request, unauthorized write, or changed proposal using an old approval, because those boundaries have tests.
>
> 8. My Gap Account prediction: A file-only reviewer cannot establish who typed my decisions, whether I read each full posting during a sitting, or whether private records match the redacted summary without seeing those records. An offline review cannot establish that a posting is still live or that an employer will sponsor Riley.
>
> 9. Save these predictions before starting the fresh review. Once it returns, show me every finding and its evidence so I can judge each one as genuine or a false positive before the audit note is finished.

- **How the order is shown:** these predictions are committed before the review starts. The commit hash is recorded in section 3.
- **One thing Claude did not do:** Prediction 6 names a stale README line. Claude left it unchanged, so the review sees the folder as it was when the predictions were made.

## 3. The review (2026-12-13)
- **Reviewer:** a fresh Claude agent that had not seen the working conversation. **A model review, not a classmate or TA review.**
- **What it was given:**
  - the folder at commit `f70af789` (the predictions commit), in a separate read-only checkout, with no personal records
  - the JS5 brief
- **What it wasn't given:** Atharva's predictions. In that copy only, this file was replaced by a stub. The committed file is unchanged.
- **The rules:**
  - offline only, with no `propose.py`, `gate.py review`, or git changes
  - it may run the tests, `check_claims.py`, `check_packet.py`, and the crosscheck tests
- **What it returned:** 19 findings and 7 possible false positives. The full report, unchanged, is in [review_report.md](review_report.md) — says: "Common refusal wording is read as"
- **What Claude re-checked before Atharva judged** (offline, read-only):
  - **Confirmed:** 1, 2, 3, 4, 6, 9, 10, and 13.
  - **Partly confirmed: 16(d).** The ResourceWarning is real, but it comes from line 619 (`eval/cases.json`), not line 566.
  - **Not re-run:** the rest.

## 4. The findings, judged by Atharva (2026-12-13, verbatim)
> G means the finding is real, even if it was already disclosed or has since been fixed. I count 16 G and 3 FP among the 19 findings
>
> | # | Verdict | My reason |
> |---|---|---|
> | 1 | G | Common no-sponsorship wording returns “unknown”; the live Abacus examples make this consequential. |
> | 2 | G | Rehashing an edited proposal can extend expiry because no check recomputes it from the original fetch time. |
> | 3 | G | My live approvals conflict with earlier role-fit refusal labels. Approval means “worth reading,” so I cannot call every choice a mistake, but the write-up needs to explain the difference rather than claim human review caught those misses. |
> | 4 | FP as stated | Eight minutes rules out three minutes per item, which I already said was not met. It does not prove that no reading happened during sitting 1. S5 remains unsupported, not contradicted by those times alone. |
> | 5 | G | Having the prefixes supplied separately weakens what retyping them demonstrates. It cannot establish that I read the displayed items. |
> | 6 | G | The code changed after the sittings, and the runs lack a code hash. A later first commit does not prove when the first draft was written, but “unchanged” and reproducibility claims need narrowing. |
> | 7 | G at the review snapshot | SOURCES.md was required and absent at f70af789. A draft made afterward does not make the reviewer’s finding false. |
> | 8 | G | The decision, reflection, and sign-off were unfinished in the reviewed snapshot, even though that was disclosed. |
> | 9 | G | The README and label-status lines are stale and disagree with completed work. |
> | 10 | G | Removing the unsupported seven-mutation claim from the README did not remove it from FRICTIONAL.md. |
> | 11 | G | A matching label hash establishes content consistency, not when I froze the labels. The undated freeze line and unconfirmed R06 note weaken the order claim. |
> | 12 | G, as a limit | The 404 refusal is demonstrated with a fixture; the live path does not check posting URLs. The fixture is labeled honestly, but the live capability should not be implied. |
> | 13 | G | “Nashville, TN” triggers visa-status escalation when TN is a location abbreviation. |
> | 14 | G, as wording | The 11/22 headline is for the combined pipeline on a selected set. The surrounding text gives the breakdown, but the headline should say that plainly and keep the gate-only and live rates separate. |
> | 15 | G | The saved Stripe-copy demonstration specified in APPROVAL.md is absent; the test uses a synthetic posting. |
> | 16 | G overall | The listed tests leave real gaps, especially the frozen-label branch, real refusal wording, and checking whether an item was shown. The warning’s cited line is inaccurate, but that does not erase the test weaknesses. |
> | 17 | G | The prediction came after the supervised sittings, and the triggered weakness was in read-only status(). The exercise is real, but its timing and effect are narrower than the brief’s requested run failure. |
> | 18 | FP as a rejection of F1 | Local timestamps are not independent proof, but commit history plus saved trigger records are reasonable evidence of the sequence. The possibility of rewriting them is a limit, not evidence that the order was false. |
> | 19 | FP | REGISTER.md says the redacted decision summary omits time of day. It does not promise to omit chronology from FAILURE.md. |
>
> For the reviewer’s seven possible false positives: I agree that the link-count difference, R13 interpretation, read-only status() scope, name normalization, and "interactive" source field are FP as objections to the stated design. The forged-refusal risk is G but already known. The possibility that my R07/R09 approvals were deliberate is not a separate finding; it limits what I can infer about my decisions but does not resolve finding 3’s unexplained mismatch.

### Predictions against the result (Claude's tally, from sections 2 and 4)

| | Predicted (section 2) | Result |
|---|---|---|
| Findings | about 6 | 19, plus 7 possible false positives |
| Genuine / false positive | about 4 / 2 | 16 / 3 |
| The forged-refusal gap | expected | listed by the reviewer only as a possible false positive (already disclosed); Atharva: G, but already known |
| Generalizing 11/22 | expected | finding 14 (G, as wording) |
| Local-only decision evidence; matching files can't show who decided | expected | not raised as findings. The nearest are 5 (the prefixes) and the possible false positive about self-attestation. |
| The packet checker checks words, not support | expected | not raised |
| A stale README line | expected | finding 9 (G) |
| Recruiter tags as a false alarm | expected | not raised |
| The "most surprised by" cases: an off-list request, an unauthorized write, or a changed proposal with an old approval | not expected | **finding 2**, an edited proposal extending expiry, is close to the third (G) |
| Not predicted at all | — | findings 1, 3, 5, 6, 11, 13, 15, 16, 17 among others |

### What was done about the genuine findings (2026-12-13)
Atharva decided to apply the wording and small fixes tonight and to record the rest as open. No gate logic was changed on the due date. Claude made the edits.

| # | Action |
|---|---|
| 3 | **Fixed (wording):** FINDINGS, REGISTER section 4, and the packet's artifact note now say the live approvals differed from the labels, and no longer imply that the human review caught the role-fit misses. |
| 6 | **Fixed (wording):** FINDINGS and FAILURE now say the decision rules didn't change, but the code did, and the runs recorded no `gate.py` hash. |
| 9 | **Fixed in README** (status date, REGISTER v1.1, APPROVAL v1.4, the labels' state). **Left in `eval/labels.md`** on purpose: its SHA-256 is the evidence the labels haven't changed since the evaluation, so its own stale status line is noted in README instead. |
| 10 | **Fixed:** the FRICTIONAL line about the seven breaks is now marked as the removed orphan claim. |
| 11 | **Fixed (wording):** CLAIMS G4 and FINDINGS now claim only that the labels are unchanged since the evaluation read them, not that the freeze came first. |
| 14 | **Fixed (wording):** FINDINGS now separates the combined 11/22, the gate's own 5/16, and the live 0/7. |
| 16(d) | **Fixed:** every file the tests open is now closed. 0 ResourceWarnings under `python3 -X dev -W error::ResourceWarning`. |
| 7, 8 | **Being completed tonight:** SOURCES.md is drafted; the decision, transfer reflection, and sign-off are Atharva's next steps. |
| 1, 2, 5, 12, 13, 15, 16(a, b, c, e), 17 | **Open, recorded as genuine:** the missed refusal wording, the editable expiry, the supplied prefixes, the live path's lack of a 404 check, the "TN" escalation, the missing real-posting fingerprint demonstration, the test gaps, and the narrower timing and effect of the controlled failure. |

**After the fixes:** 69 tests pass, `check_claims.py` exits 0, and `check_packet.py` reports no failing links.

## 5. The Gap Account (Atharva, 2026-12-13, verbatim)
What a file-only model reviewer of this kind could never reach.

> 1. The file-only reviewer could compare my saved decisions with my earlier labels, but could not determine why I made each decision or prove that I read each full posting. The supplied fingerprint prefixes weaken what retyping them shows. The record also cannot prove who typed a decision.
>
> 2. Because the review was offline, it could not establish whether a posting is live now, whether an employer would sponsor Riley, or whether the employer means what the sponsorship regex infers from its wording.
>
> 3. The reviewer did not receive my local decision records or our conversation. It could assess the committed evidence, but not independently verify my account of the sittings or the private records behind the redacted summary. It was also a model reviewer, so it could share blind spots with the model that helped build the system.
>
> 4. I don’t remember why I approved the Datadog and Axios postings after labeling them “refuse.” There is no recorded explanation that resolves the mismatch. Keep finding 3 genuine; do not invent a reason or say I deliberately changed my judgment.

- **Related gaps already recorded elsewhere:**
  - the forged-refusal gap: [FAILURE.md](../FAILURE.md) — says: "A forged refusal or deferral."
  - the claims supported only by Atharva's own account: [CLAIMS.md](../CLAIMS.md) — says: "The reading happened during sitting 1"
