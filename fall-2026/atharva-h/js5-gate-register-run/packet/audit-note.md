# 9. Audit note and Gap Account

**Status: predictions written; review not yet run (2026-12-13).** This document is Atharva's. Claude copied Atharva's words below unchanged.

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

## 3. The review *(not yet run)*

## 4. The findings, judged by Atharva *(not yet done)*

## 5. The Gap Account *(not yet written)*
- **Already known, for Atharva to consider:**
  - the forged-refusal gap: [FAILURE.md](../FAILURE.md) — says: "A forged refusal or deferral."
  - the claims supported only by Atharva's own account: [CLAIMS.md](../CLAIMS.md) — says: "The reading happened during sitting 1"
