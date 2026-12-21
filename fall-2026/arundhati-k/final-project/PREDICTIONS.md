# Predictions

Arundhati K · INFO 7375 · Final Project. Format: the course Frictional tool's template. Written before the run; the
"After the run" part is appended later, never rewriting the part above it.

> The `Question:` lines of Predictions 2 and 3 were drafted by Claude Code on 2026-12-13 as placeholders. I replace or reword each one
> before I answer it (JS4 lost points when Claude wrote the premortem questions).

## Prediction 1 — before the holdout run
*My text, pasted verbatim by Claude Code; sent 2026-12-19 14:35 EST. The holdout was frozen at commit f7e979c2; nothing had been run on it. My message was headed "Prediction 1 — Example"; this is my real prediction.*

Date: 2026-12-19 14:45
Question: How will the current November sponsor matcher perform on my five frozen holdout companies without any code changes?
Expected result: H1 Apple — sent to a person because the name may match multiple entities. H2 Apple Hospitality — right automatically if the exact company name is recognized. H3 Facebook — unknown because the matcher may not recognize the former name Meta Platforms. H4 Microsoft — right automatically because it is an exact, well-established company name. H5 Akamai — sent to a person because of potential ambiguity between the two EDGAR records. Overall: 2 right automatically, 2 sent to a person, 1 unknown, and 0 wrong automatic matches.
Confidence and reason: 60%. The November AND CO and brand-name fixes improved ambiguity handling, so I expect the matcher to avoid incorrect automatic matches. However, I'm less confident about former names and companies with multiple legal records.
## After the run — append, do not rewrite above
*My text, pasted verbatim by Claude Code; sent 2026-12-19 16:27 EST, after the holdout runs. Claude Code gave a format
sample for an invented library-renewal agent and a list of facts from the committed evaluation files.*

Date: 2026-12-19
Run: `evidence/eval/sponsor-eval-2026-12-19-scored.md` (commit `31db7cab`)
Recovery run: commit `99085d7d`
Predicted: 2 right automatically, 2 sent to a person, 1 unknown, and 0 wrong automatic matches.
Observed: 1 right automatically, 1 sent to a person, 3 unknown, and 0 wrong automatic matches.
Rows that matched my prediction: H1, H3 and H4 (3 out of 5).
Rows that surprised me:

* H2 Apple Hospitality: I expected a correct automatic match, but the result was `unknown` because the employer wasn't present in the 80 Days dataset.
* H5 Akamai: I expected human review, but the result was `unknown` because there was no Akamai record in the dataset.
* H1 Apple: It went to human review as I expected, but the candidate records were unrelated smaller companies rather than Apple Inc.

Why I was wrong: I assumed that the employers I selected would have matching records in the sponsorship dataset. I also expected the Apple name to lead to the actual Apple Inc. record, but the available candidates did not support that assumption.
What I learned: A company being well known does not mean it will appear in the dataset. An `unknown` result means the dataset does not provide a match; it does not mean the company does not sponsor international students.
What I will check next time: Before making predictions, I will check whether the employer actually appears in the dataset and verify the legal entity and its supporting record. I will also keep `unknown`, `needs a person`, and `record found` separate instead of assuming a missing record will produce an ambiguous match.
Confidence: My original confidence was 60%. Three of the five predictions matched the observed outcomes, so the results were consistent with that estimate.

## Prediction 2 — the controlled failure (before triggering it)
*Written 2026-12-19 after the runs, before 16:30 EST (commit c6ab3fd7). This block was left blank before the trigger; my real before-the-trigger
prediction is the pre-mortem. My text, pasted verbatim by Claude Code (sample sentences given for an invented library agent).*

My prediction is recorded in the final version of the pre-mortem (3f3b68b5), which I committed before triggering the controlled failure.

## After the run — append, do not rewrite above
*My text, pasted verbatim by Claude Code; sent 2026-12-19, before 16:30 EST (commit c6ab3fd7).*

Date: 2026-12-19

Actual output and evidence path: The before-change test showed that D1 NORTHSTAR TECHNOLOGIES INC returned record found, even though my reference sheet expected needs a person. My original prediction is in the pre-mortem (3f3b68b5). I added the test results and recovery rule later in commit 08dee783.

> *Claude Code, for the reviewer:* the D1 result is in the scored evaluation run,
> `evidence/eval/sponsor-eval-2026-12-19-scored.md` (commit `31db7cab`), checked against my reference sheet (`eb731ffb`).

Difference from prediction: The failure happened as expected. I had planned to switch off the November ambiguity safeguard as a fallback, but the tests failed with the safeguard still on, so I did not need to use that fallback.

Prediction held: Prediction held for D1, which I had identified beforehand. D2 also failed, which I had not specifically predicted.

Recovery: I applied Version B of the related-record rule (`08dee783`). The rerun (`99085d7d`) passed D1–D5, and all 95 tests passed on both Python 3.15.2 and Python 3.9.6. The frozen holdout remained unchanged.

## Prediction 3 — before the reviewer's critique (audit note)
*My text, pasted verbatim by Claude Code from two messages (main prediction shortly before; "might miss" items 19:42 EST), sent
before the reviewer was started. Claude gave format samples for an invented library agent. The Date line's placeholder
was replaced with the time I sent it.*

Date: 2026-12-19 19:42 EST (time the complete prediction was sent in chat)

Question: What will a reviewer find, and what might they miss?

Expected result: I expect the reviewer to find three weaknesses: (1) the related-record safeguard can send many employers to human review, which reduces how much time the agent saves; (2) the holdout contains only five companies, so it is too small to support a broad claim that the sponsor matcher works reliably; and (3) the agent only prints job URLs and does not submit applications or contact employers. I also expect the reviewer to question whether the evaluation evidence was prepared independently and in the right order.

What the reviewer might miss:

1. I expect the reviewer might miss that the holdout results are different from what I predicted. Three of the five companies returned unknown, and that means the employer was not found in the sponsor dataset, not that the company does not sponsor visas.

2. I expect the reviewer might miss that the sponsor dataset contains company names but does not provide enough information to verify parent-company or subsidiary relationships. The matcher can flag possible related records, but it cannot confirm the legal relationship.

Confidence and reason: 55%. I am fairly confident about the first two limitations because they are visible in the design and evaluation. I am less certain about what else the reviewer will identify, especially whether the documentation makes the limits of the agent and the timing of the reference sheet clear enough.
## After the run — append, do not rewrite above
*My text, pasted verbatim by Claude Code (sent 2026-12-19, before 20:31 EST; Difference and Held paragraphs replaced by my corrected version, sent before 20:32 EST). Claude gave a format sample for an invented
library agent and a table of facts from the critique.*

**Actual output and evidence path:** The independent reviewer reported eight findings in `evidence/review/critique-2026-12-19.md`. It identified two HIGH findings: forgeable approvals (#1) and the permission policy not being consulted by the execution path (#2). It also identified that no final-project proposal had gone through the approval gate (#3).

**Difference from prediction:** I predicted three possible weaknesses. The reviewer raised the related-record volume concern (#6) and the small holdout's limited precision evidence, but did not raise my concern that the agent only prints URLs and never submits applications. I also expected the reviewer to question whether the evaluation evidence was prepared independently and in the right order; it did raise this as finding #4. Of the two things I thought the reviewer might miss, it correctly recognized that `unknown` means no record was found in the dataset, but it did not mention that the dataset cannot establish parent/subsidiary relationships. I did not predict six other findings (#1, #2, #3, #5, #7, and #8). The reviewer did not open `PREDICTIONS.md`, so my predictions did not influence its review.

**Prediction held:** Partly. The reviewer raised two of my three predicted weaknesses or concerns (#4 and #6), although the small holdout concern was only partly addressed. It did not raise my concern about the agent only printing URLs. Of the two possible omissions I predicted, one was missed and one was not. I identified some real limitations, but I missed important issues around approval security and policy enforcement.
