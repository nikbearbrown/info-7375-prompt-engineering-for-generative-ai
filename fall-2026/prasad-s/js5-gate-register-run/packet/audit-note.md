# audit-note

Chapter 15: predictions before critique, findings, evidence-based responses, failed cases, corrections and unresolved gaps, ending with the Gap Account and the sign-off.

**Author:** Prasad Shinde
**Version:** v0.1 — 2026-12-08: §1, my predictions, committed before the review; §2–§7 follow after it.
**The reviewer:** Claude (Claude.ai), in the review chat (the brief allows a classmate, a TA, or Claude). The same chat drafted much of JS5's text and reviewed it as it went, so this review is not independent of the work; §6 accounts for what that costs.

## 1. My predictions, before the review
Written and committed before the reviewer saw this file or was asked to review. The drafts of these predictions were prepared by Claude (Claude.ai) in my main chat from the JS5 record, and are mine by ratification in this commit — which is itself an instance of the non-independence §6 accounts for: I am predicting a Claude review with a Claude's help.

What I expect the reviewer to find:

1. **Run 3 ran with no prediction committed before it.** run3_2026-12-06.md was filled in after the run, in past tense, with every expectation correct, and cannot be told apart from hindsight (my own ruling, 2026-12-06). I expect this flagged, and I expect it to be **genuine** — the git record shows nothing committed before 2026-12-06T18:17:08Z.
2. **The gate never answered a real run's proposal.** P1 is refused as expired, P2's proposal is empty, and P3 is constructed — so everything the supervised run demonstrates about the gate is demonstrated on constructed data. I expect this flagged as a coverage gap, and **genuine**.
3. **The evaluation predicts a wrong skip and does not fix it.** eval_set.md's E11: FILTER v2 treats "prefers 6–10+ years" as a hard requirement — the JS3 miss — and the set documents the expected recurrence rather than correcting the rule. I expect this flagged, and **genuine**; whether documenting a known miss is enough is the ruling I will have to make in §3.
4. **A wrong keep that no check catches.** E04, "Remote - California", passes the location check by substring; APPROVAL.md §7 already lists it as a limit. I expect it flagged, and **genuine** — the finding adds nothing I have not already written down, which is itself worth the reviewer saying.
5. **List-only is never exercised in a proposal.** P2's shortlist was empty and P3's postings are constructed-labeled, so the list-only acknowledgement (D1/D2) is tested only in gate_cases, never in a live approval. I expect this flagged, and **genuine**.
6. **A hand-typed approval can pass.** Attempt 7 / gate_cases F6: a typed line with a hand-made copy passes the check, so the gate tests the line, not the hands (APPROVAL.md §7's first limit). I expect this flagged as the gate's weakest point, and **genuine** as a limit — though it is shown deliberately, not discovered.
7. **The review is not independent.** The reviewer chat supplied APPROVAL.md v1's layout and five framings, drafted text across JS5, and reviewed it as it went (§9's G1–G18 included). I expect the reviewer to name this themselves, and **genuine**; §6 is where I account for what it costs.
8. **Madison's facts are not checkable from the repo.** Anything JS5 writes about me traces to my Branding and AI submissions on Canvas, which a stranger cannot open (REGISTER.md §1). I expect this raised; I expect it to be **partly a false positive** — the gate uses no Madison data and no proposal rests on it — while the traceability point itself stands for any sentence about me in the packet.

What I expect the reviewer to miss:

1. **Anything I did not paste.** The review chat reads what I bring it — files, outputs, check results. Work that stayed on my laptop and was never pasted (the gitignored bodies, the throwaway copies' full contents, any run I did not report) is invisible to it, so its findings are bounded by my selection, not by the project's actual surface.
2. **Whether the timed review was honest.** Part 1's review time is my own start and stop stamps in a review file I wrote. Nothing independent checks them, and a reviewer reading the file cannot tell a careful ten minutes from a skimmed one — the §6 attention claim rests on my word in a way the other claims in this packet do not.

## 2. The review's findings
To be added after §1 is committed: the reviewer's findings, each numbered, quoted as given, with the date.

## 3. My rulings
To be added: genuine or false positive for each finding, with the evidence, and what I changed.

## 4. Failed cases and corrections
To be added: what failed during JS5, and what was corrected.

## 5. Unresolved
To be added: what remains open, and where.

## 6. The Gap Account
To be added: what a reviewer of this kind could never reach.

## 7. The sign-off
To be added on 2026-12-10, with SIGNOFF.md.

## Changelog
- **v0.1 — 2026-12-08.** The structure, and §1, my predictions, before the review. The structure was drafted by Claude (Claude.ai) in the review chat at my request; §1 is mine, written before the review.
