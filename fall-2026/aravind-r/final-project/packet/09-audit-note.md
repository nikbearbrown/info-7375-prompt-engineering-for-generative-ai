# 09 · Audit note

I have not run an independent review for this packet. I will record the reviewer's dated findings, my judgment of each and any change with evidence.

I would ask the reviewer to start with the four LIVE SEEDED misses. C1, C3 and C4 never split; C5 flipped on regrade. The C4 variant increased agreement from 3/4 to 4/4, counter to the plant's aim. [Live dev ledger](../out/dev-live-1/ledger.jsonl) · [Planted results](../out/planted-dev/result.json).

## My predictions before the independent review

Written Dec 20, 2026, 10:36 EST, before running the review.

1. **The results support a narrow use case, but they do not show that Readback reliably detects ambiguity or that the approved rewrite improves agreement.** I expect the reviewer to cite the 1/5 planted hits and 0/5 false flags in `out/planted-dev/result.json`, and the drop from 6/6 to 4/6 agreement in `out/heldout-eval/result.json`. Five clean controls are too few to establish a reliable false-flag rate. **Severity: high. Likelihood: 95%.** I’ll count this as a hit if the reviewer questions the scope of a claim or recommends narrowing it based on these results. Repeating the numbers alone won’t count.

2. **The gate verifies the card and its digest, but it cannot establish that I read and understood the wording.** I expect the reviewer to note that `r0-C2-2` and `r0-C2-3` accepted unfilled template text as rewrites, although neither was approved. The final approval used a digest extracted from the card file. The gate can check the bytes and the edit boundary, but it cannot judge whether the replacement is meaningful or whether I read it. **Severity: medium. Likelihood: 90%.** I’ll count this as a hit if the reviewer flags either the accepted template text or the gap between hash matching and human review.

3. **The held-out stop label contradicts the saved scores.** I expect the reviewer to flag `all_clauses_agree` at seq 76 of `out/heldout-eval/ledger.jsonl`. v1 had 4/6 agreement, below the 0.80 threshold, with splits on ES2011b and ES2013d. The report explains that the label means scoring completed, but the ledger and CLI wording can still mislead. **Severity: medium. Likelihood: 95%.** I’ll count this as a hit if the reviewer identifies the contradiction or recommends a distinct completion label. A comment about falling agreement alone won’t count.

4. **I predict the reviewer will flag the small sample but miss that I designed the plants using the same four dev meetings I scored them on.** That design is appropriate for a development test, but the planted score does not independently estimate detection on unseen outputs or rubrics. I documented this in `CONTRACT-NOTES.md` and `EVAL-PLAN.md`. **Severity if overlooked: medium. Likelihood the reviewer misses it: 50%.** I’ll count this prediction as wrong if the reviewer explicitly connects the dev-informed plant design to the limited interpretation of the score. A comment about sample size alone won’t count.

## Gap Account

- A green suite can miss an intent mismatch. The older gate could write reading A even after a B answer. I required a provenance check after reviewing that behavior. [Gate tests](../tests/unit/test_step8.py).
- The CLI verifies the bytes and digest, but it cannot tell whether I read the card. A script that extracts a digest and submits approval can skip the meaningful human review. I use that shortcut only in the fixture quick start.
- A grounded citation only proves presence. The FIXTURE card cites a greeting and cannot substantiate either reading. On Dec 20, 2026, at 10:26 EST, I compared the scripted retry with the ES2007a transcript. “Could you s take it off?.” occurs at 00:00:44, but the opening remark does not support C2. I rejected the recovered pass and left the pair incomplete for review. The fixture ledger still records the automatic pass. The P1 distinction matters: the deterministic check rejected fabrication, but only the relevance review rejected the scripted retry. [Sign-off](../SIGN-OFF.md) · [Injected sequence map](../evidence/controlled-failure/seqs.json).
- I can verify internal ledger consistency. A chain alone cannot prove provider liveness or detect truncation against an unknown endpoint. I can compare against the separately saved event counts and whole-file digests in the [manifest](../evidence/manifest.json).
- I cannot infer usefulness to a PM from a code review. The small sample, one regrade, two judges from the same family and reuse of cached events limit what the result can establish. The lock prevents an accidental second run within the same output state but is removable. The system also cannot find requirements the rubric omits, such as the 250-word PRD limit. [PRD](../data/ami/constructed/recap-prd.md) · [Held-out code](../readback/heldout.py).

[← Previous: Artifact](08-artifact.md) | [Next: Transfer reflection →](10-transfer-reflection.md)
