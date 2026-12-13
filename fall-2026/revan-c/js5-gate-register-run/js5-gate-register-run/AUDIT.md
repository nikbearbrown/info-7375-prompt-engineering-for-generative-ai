# 09 · Audit note

## Predictions before the final packet review

December 12, 2026 ET · Working tree based on `e1657f4`

I expect the reviewer to question two things first. How much of the filtering did JS5 actually do? What can someone verify from the submission without access to my machine?

These predictions draw on the saved runs and earlier design, test and implementation checks. Those checks came before this note. I recorded P1–P5 before the separate packet review. The review has since run, and the original predictions remain below.

|ID|What I expect the reviewer to flag|How I’ll check the finding|
|---|---|---|
|P1|The 98.91% skip rate could give JS5 too much credit. Of 183 present postings, 179 were already rejects. JS5 excluded two of the four remaining leads.|I’ll check the [run counts](runs/probes/2026-12-13T04-04-47Z/report.json) against the [five historical keeps](EVALUATION.md). The fifth keep was absent and belongs only in the all-records count.|
|P2|The report says all predictions held, but S4 and S6 still slipped through. A reader could mistake that for six correct screening decisions.|I’ll compare the [full descriptions and labels](seeded_review.json) with the [fields the gate saw](seeded.jsonl). Predicting a miss still leaves a miss.|
|P3|Someone with only the ZIP may be unable to repeat the independent source check. The snapshot omits information, and two [pinned paths](inputs.sha256) point outside the packet.|I’ll compare what runs in a clean extraction with what requires the original JS4 checkout. A successful local test alone cannot settle that question.|
|P4|Two F1 runs have different fingerprints. A reviewer may question which proposal my decision covered.|I’ll compare the [earlier rebuild](runs/f1/2026-12-13T03-18-30Z/rebuilt_proposal.json) with the [later rebuild](runs/f1/2026-12-13T03-58-09Z/rebuilt_proposal.json), then match the latter to the [recovery note](runs/f1/2026-12-13T03-58-09Z/RECOVERY_REVIEW.md). The decision log stays private.|
|P5|The independent checker caught a changed title, but a classification error already in JS4 could survive both checks.|I’ll trace the [F1 result](runs/f1/2026-12-13T03-58-09Z/report.json) back to the [failure prediction](PREMORTEM.md) and distinguish the edited field from judgments both readers inherit.|

## Review findings and my verdicts

A fresh Claude subagent reviewed an archive of `a7b4d42` without this note, prior conversation, Git history, private decision log or JS4 originals. The [condensed report](PACKET_REVIEW.md) separates the reviewer’s observations from Claude Code’s later checks in the full checkout. I’m judging what was in the reviewed copy, even where a later change fixed it.

P3 was the clearest hit. Five of the 86 tests needed files outside the packet. The reviewer reproduced the counts I worried about in P1 and distinguished the two fingerprints in P4. P2 and P5 came back in a different form. The reviewer questioned who labeled the probes and how independent the checks were. I hadn’t predicted that the checker could lose the experience caveat and still pass.

1. **Genuine — evidence of human review.** My [recovery note](runs/f1/2026-12-13T03-58-09Z/RECOVERY_REVIEW.md) was AI-assisted. The [gate](js5_gate.py) records the response time but no display time. I reject the inference that I spent 58 seconds reviewing. That interval starts at the probe run, not when I saw the cards. Five minutes per card was a planning estimate. I can’t document my actual reading time.

2. **Genuine for the packet alone — prediction order.** The [premortem](PREMORTEM.md) still describes the pre-run state. The manifest alone cannot prove timing. In the project history, the same premortem bytes appear in `a1468f9` before the first F1 evidence in `9a81f7c` and the rerun in `e1657f4`. The [ancestry and hash check](audit_checks.txt) also covers the reviewed revision and the fix. I reject the stronger inference that the prediction was written after the run.

3. **Genuine — missing phrase and caveat checks.** The reviewed checker could accept a blanked A07 phrase after local hashes were recomputed. Commit `0050d96` added comparisons for the snapshot, displayed phrase and required caveats. The [regression tests](test_js5_checker_phrase.py) include a blanked phrase with updated pins and an excerpt on the wrong card. All 94 tests passed in the [full checkout](audit_checks.txt). The field checks are fixed. A folder containing both files and hashes still needs a trusted external revision to establish provenance.

4. **Genuine — limited independence.** Claude wrote both readers. The gate merges duplicate reasons, so T2–T4 cannot identify which reader detected a changed title. T5 in the [F1 report](runs/f1/2026-12-13T03-58-09Z/report.json) ran the checker separately. That is evidence for this title edit. Both readers can still inherit an incorrect upstream judgment.

5. **Genuine — policy versions.** I adopted the historical scope and two-card limit. The [design history](DESIGN_NOTES.md) records later clarifications and wording edits. The adopted terms, the exact bytes at adoption and the proposal I approved are distinct. My December 12 terminal response covered the later [proposal](ARTIFACT.md). I am not claiming a separate adoption of every edit.

6. **Genuine — local data handling.** The [register](REGISTER.md) reserves the decision log for local use. I allowed an AI-assisted local check of its fields, as disclosed in [sources](SOURCES.md). The register should have described that access explicitly. Keeping a file out of Git does not settle who processed its contents. The review gives no evidence that the raw file was published. I’ve kept it out of the packet.

7. **Genuine — label provenance.** The [probe report](runs/probes/2026-12-13T04-04-47Z/report.json) calls a fixture value human_label. The [labels](seeded_review.json) were AI-written, and I have no record of personally confirming them before execution. I treat 4/6 agreement as a comparison with those labels. Three skips out of six meet the threshold exactly. That says little about accuracy on real jobs.

8. **Genuine — incomplete packet and unreachable checks.** The reviewer saw no transfer reflection or completed sign-off. I’ve since added [my decision](TRANSFER.md) and [sign-off status](SIGNOFF.md). In the [console path](js5_gate.py), pending is fixed to false and reviewer defaults to the owner. Tests that inject other values do not demonstrate live identity verification. The code rebuilds before comparing the supplied digest, contrary to the [specified order](APPROVAL.md). The simulated edit still recorded both failures. The ordering difference remains.

9. **Genuine — evidence descriptions.** The [test plan](TEST_PLAN.md) described the initial run. The [later results](verification.txt) belong to a different stage. The approval link describes the [log writer](ACTIONS.md), not the private log. The first recovery note was added later. The second run at 03:58 UTC December 13 was at 10:58 p.m. ET December 12. The [packet verifier](verify_packet.py) recounts this snapshot using a simplified filter. It cannot replace the full gate. U1 in the [claim graph](CLAIMS.csv) documents the rejected claim, but no saved draft diff proves its removal.

10. **Genuine — retention and capture.** “After appeals” is a trigger without a calendar date. I need the actual appeals deadline before I can schedule deletion. The [register](REGISTER.md) describes removal of the MCP tap. The configuration changed, but I have no fresh-session before-and-after measurement showing that the transcript stayed unchanged.

## Gap Account

The reviewer could recompute the hashes, compare the two saved cards and inspect the rules. More time with the same archive would still leave these questions open.

- **What did the original sources say?** The JS4 memory and Klaviyo response were outside the archive. The reviewer could not rebuild the projection, check its omissions against the source, or consult the earlier JS3 relevance analysis.
- **Who approved and with how much attention?** The private log was excluded. Even with that log, a response timestamp and the owner label cannot establish whether a person or an AI typed the response, when reading began or how carefully anyone compared the cards.
- **What came first?** The reviewer had neither Git ancestry nor my withheld predictions. A digest verifies bytes against a reference. It cannot date a prediction or show what a reviewer knew.
- **Was the selected sentence the right one?** The [projection](project.py) and [checker](js5_independent.py) each carry the same reviewed sentence. The checker can detect a missing or changed phrase and confirm that the words appear in the saved body. If both copies select the same misleading excerpt, agreement cannot establish that it was the right requirement to extract. That takes another reading in context.
- **Can I use either lead today?** The snapshot describes November 29. No archive-only reviewer can establish current availability, current sponsorship policy or my eligibility. Those require fresh evidence.

These limits are why I [narrowed the agent’s role](TRANSFER.md).
