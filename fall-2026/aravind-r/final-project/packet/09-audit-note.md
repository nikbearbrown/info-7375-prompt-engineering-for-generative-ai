# 09 · Audit note

The [independent review](../evidence/audit/review-2026-12-20.md) ran Dec 20, 2026, about 10:50–10:56 EST against `822afae8`. Predictions were committed first at `ffd3ac858` (10:41:08 EST). The review copy excluded this note and the builder instructions.

## My predictions before the independent review

Written Dec 20, 2026, 10:36 EST, before running the review.

1. **The results support a narrow use case, but they do not show that Readback reliably detects ambiguity or that the approved rewrite improves agreement.** I expect the reviewer to cite the 1/5 planted hits and 0/5 false flags in `out/planted-dev/result.json`, and the drop from 6/6 to 4/6 agreement in `out/heldout-eval/result.json`. Five clean controls are too few to establish a reliable false-flag rate. **Severity: high. Likelihood: 95%.** I’ll count this as a hit if the reviewer questions the scope of a claim or recommends narrowing it based on these results. Repeating the numbers alone won’t count.

2. **The gate verifies the card and its digest, but it cannot establish that I read and understood the wording.** I expect the reviewer to note that `r0-C2-2` and `r0-C2-3` accepted unfilled template text as rewrites, although neither was approved. The final approval used a digest extracted from the card file. The gate can check the bytes and the edit boundary, but it cannot judge whether the replacement is meaningful or whether I read it. **Severity: medium. Likelihood: 90%.** I’ll count this as a hit if the reviewer flags either the accepted template text or the gap between hash matching and human review.

3. **The held-out stop label contradicts the saved scores.** I expect the reviewer to flag `all_clauses_agree` at seq 76 of `out/heldout-eval/ledger.jsonl`. v1 had 4/6 agreement, below the 0.80 threshold, with splits on ES2011b and ES2013d. The report explains that the label means scoring completed, but the ledger and CLI wording can still mislead. **Severity: medium. Likelihood: 95%.** I’ll count this as a hit if the reviewer identifies the contradiction or recommends a distinct completion label. A comment about falling agreement alone won’t count.

4. **I predict the reviewer will flag the small sample but miss that I designed the plants using the same four dev meetings I scored them on.** That design is appropriate for a development test, but the planted score does not independently estimate detection on unseen outputs or rubrics. I documented this in `CONTRACT-NOTES.md` and `EVAL-PLAN.md`. **Severity if overlooked: medium. Likelihood the reviewer misses it: 50%.** I’ll count this prediction as wrong if the reviewer explicitly connects the dev-informed plant design to the limited interpretation of the score. A comment about sample size alone won’t count.

## Comparison with the predictions

| Prediction | What the review reported |
|---|---|
| 1. Narrow evaluation claims | Partial match (#9). The review questioned the missing SEEDED-base label and small held-out sample. It treated the 1/5 result as honestly reported. |
| 2. Gate binds bytes but cannot show reading | Match (#4). It also found the refused placeholder-digest approval at seq 87. |
| 3. Held-out stop contradicts scores | Match (#8). It traced the label to the evaluator and noted the disclosure. |
| 4. Reviewer may miss dev-informed plant design | Match under the stated criterion. The review flagged sample size and the seeded held-out base but did not connect dev-informed plant construction to the limits of the planted score. |

I did not predict five of the review's findings: the duplicate irrelevant citation and the missing human-rejection event (#5), the inconsistent contribution record (#6), the limits of retrospective timestamps (#7), checks resting on uncommitted scratch files (#10) and the missing map of the five agentic requirements (#12).

## Findings and fixes

The table gives my assessment of each finding and what I changed.

| Audit finding | Assessment and response |
|---|---|
| 1. Recording and submission identifiers | Genuine. Resolved: the recording, filename and SHA-256 are in the [README](../README.md#submission-details), along with the GitHub folder. The final commit belongs in the Canvas submission. |
| 2. Stranger and clean clone | Genuine. The test at `cf8b158ab` used the workflow before the README was committed. The reviewer independently ran it in a clean copy of `822afae8`. My GitHub clone check passed (checkout folder created at 11:51:52 EST). The stranger run completed at about 17:00–17:20 EST with one intervention. [Stranger run](../STRANGER-RUN.md). |
| 3. Sign or withhold | Genuine. Resolved: I [signed on Dec 20, 2026](../SIGN-OFF.md#signed-or-withheld), subject to the stated limits. |
| 4. Approval trail | Genuine. Full timestamps give 6.75 seconds. The terminal obtained the digest from the card file, and seq 87 records refusal of the placeholder digest. [Gate record](05-gates.md) · [Sign-off](../SIGN-OFF.md). |
| 5. Recovery limits | Genuine. B's retry remained counted in the fixture. My own check of seq 33–34 against ES2007a confirmed that A's scripted pass also cited the 00:00:44 opening remark. It exists in the transcript but does not support C2, just like the quote in B's retry. [Controlled-failure ledger](../evidence/controlled-failure/injected/ledger.jsonl) · [Transcript](../data/ami/meetings/ES2007a/transcript.txt). [Premortem](06-premortem.md) records the scope of the review. |
| 6. Attribution | Genuine. Resolved: SOURCES, DRIVERS-SEAT, SIGN-OFF, FRICTIONAL and the PREMORTEM note now attribute drafting, editing and each check consistently. [Sources](../SOURCES.md) · [Driver's seat](../DRIVERS-SEAT.md). |
| 7. Document history | Genuine. Retrospective prose cannot be independently timed from its first commit. See the Gap Account below. |
| 8. Held-out stop label | Genuine, disclosed. The saved ledger is unchanged. The [result](../out/heldout-eval/result.json) contains two splits despite the completion label. |
| 9. Held-out scope | Genuine. The README headline now says LIVE, SEEDED-base. The result covers six items on one clause. Five v0 pairs were agreeing fails. |
| 10. Scratch evidence | Genuine. My scratch ledgers stayed local and are not committed. The committed failure cases reproduce the same behaviours, and the sign-off names which checks rest on scratch files. The 06:40:52 loader check is now attributed to Codex in the sign-off. |
| 11. Test counts | Genuine as a presentation issue. [Evidence](07-evidence.md) now separates the 59-, 62- and 65-unit-test snapshots. |
| 12. Agentic map and resume | Genuine as a documentation gap. [Artifact](08-artifact.md) now maps all five elements. The budget-stop resume is unit-tested, while abrupt interruption remains untested. |
| 13. Missing audit note | False positive by design. I removed this note from the review copy so the reviewer could not see my predictions; the links resolve in the project. |
| 14. Private path in a saved ledger | Genuine, disclosed. The original ledger still contains the recorded account name and folder layout. [Data boundary](02-data-boundary.md). |
| 15. Small text defects | The sources link and brief tense are corrected. [Contract notes](../CONTRACT-NOTES.md) describes the later held-out base choice, and the artifact discloses the unbuilt `serve` command. |
| 16. Supported claims | The freeze order, failed planted bar, budget arithmetic and saved deliberate failures remain reported with their evidence. |

## Frictional audit

[Run 1](../evidence/audit/frictional-run1/report.md) (Claude Code, 11:43 EST) asked for dated log entries, a project licence and an Install section. I converted [FRICTIONAL.md](../FRICTIONAL.md) to dated template entries, added [LICENSE](../LICENSE) and added the README sections. [Run 2](../evidence/audit/frictional-run2/report.md) (Codex, 11:53 EST, working tree) cleared those three steps and listed blank optional log fields. Both runs flagged `PREDICTIONS.md` as having no filled prediction. I judge that a false positive caused by the tool's expected format: the frozen forecast contains expected results and confidence ratings, and I did not edit it after commit `2cf3b5f3a`.

[Run 3](../evidence/audit/frictional-run3/README.md) (Claude Code, Dec 21 02:42 UTC, audited `5ed184b45`) left only optional blank-field steps in the Frictional log.

## Second review

A [second independent review](../evidence/audit/review-2-2026-12-20.md) of `0c5a1155` found prior findings 1, 2, 3, 4, 9, 11 and 13 closed, finding 16 still holding, findings 5, 6, 12 and 15 partly closed, and findings 7, 8, 10 and 14 open but disclosed.

| New finding | My judgment | What I changed |
|---|---|---|
| 1. Contribution record rewritten without explanation | Genuine | Added a dated correction note to [Sources](../SOURCES.md) explaining the earlier record and how I corrected it; restored the "drafts not used" statement. |
| 2. Frictional log said attribution was still open | Genuine | Updated the Frictional log. |
| 3. Codex's 08:22:38 check not named beside my 10:26 review | Genuine | Named it wherever the 10:26 review appears, with one label, "relevance check". |
| 4. Handoff file, contract header and no-trailer rule | Genuine | Sources now attributes `HANDOFF.md` and discloses the no-trailers instruction. |
| 5. Stale demo row | Genuine | Fixed in the [data boundary](02-data-boundary.md). |
| 6. Frictional run 3 runner | Genuine | Named Claude Code in Sources and above. |
| 7. Unlinked "Sign-off." | Genuine | Linked in [Evidence](07-evidence.md). |
| 8. Stranger commit inferred; reconstructed `open` line | Genuine | Noted both in the [stranger run](../STRANGER-RUN.md). |
| 9. Four minutes between contract and step 2 | Genuine question | The ordering claim rests on commit order; not changed. |
| 10. Pre-submission check undated; review-file voice | Genuine | Dated the check in Sources; neutral footers on both review files. |
| 11. Test paragraph in the README hard to follow | Genuine, minor | Not changed; code is unchanged since `822afae8` and both suites pass at the final commit. |

## Gap Account

- A green suite can miss an intent mismatch. The older gate could write reading A even after a B answer. I required a provenance check after reviewing that behavior. [Gate tests](../tests/unit/test_step8.py).
- The CLI verifies the bytes and digest, but it cannot tell whether I read the card. A script that extracts a digest and submits approval can skip the meaningful human review. The fixture quick start uses this shortcut for convenience. My live C2 approval also read the digest from the file. The ledger proves a matching approval, but cannot show what I read.
- A grounded citation only proves presence. The FIXTURE card cites a greeting and cannot substantiate either reading. On Dec 20, 2026, at 10:26 EST, I compared the scripted retry with the ES2007a transcript. “Could you s take it off?.” occurs at 00:00:44, but the opening remark does not support C2. I rejected the recovered pass and left the pair incomplete for review. This was separate from Codex's earlier relevance check of the same retry at 08:22:38 EST. The fixture ledger still records the automatic pass. The P1 distinction matters: the deterministic check rejected fabrication, but only the relevance review rejected the scripted retry. [Sign-off](../SIGN-OFF.md) · [Injected sequence map](../evidence/controlled-failure/seqs.json).
- The controlled-failure ledger has no event for a person rejecting a verdict. B’s scripted retry still counts in the saved fixture, and A's pass at seq 33–34 cites the same unrelated line. The relevance judgment is in the sign-off, and no score was recomputed. [Controlled-failure ledger](../evidence/controlled-failure/injected/ledger.jsonl).
- The packet and device files first appear together in `552abec4`. Git establishes the order of committed snapshots. A timestamp in a retrospective note is not independently established by Git. The ledger can establish event order and recorded event times.
- A stop label computed in code contradicted the saved scores: the held-out ledger records `all_clauses_agree` while v1 has 4/6 agreement. Only reading the label and the scores side by side caught it. [Held-out ledger, seq 76](../out/heldout-eval/ledger.jsonl).
- I can verify internal ledger consistency. A chain alone cannot prove provider liveness or detect truncation against an unknown endpoint. I can compare against the separately saved event counts and whole-file digests in the [manifest](../evidence/manifest.json).
- I cannot infer usefulness to a PM from a code review. The small sample, one regrade, two judges from the same family and reuse of cached events limit what the result can establish. The lock prevents an accidental second run within the same output state but is removable. The system also cannot find requirements the rubric omits, such as the 250-word PRD limit. [PRD](../data/ami/constructed/recap-prd.md) · [Held-out code](../readback/heldout.py).

[← Previous: Artifact](08-artifact.md) | [Next: Transfer reflection →](10-transfer-reflection.md)
