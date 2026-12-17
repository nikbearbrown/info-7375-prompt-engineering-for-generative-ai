# Audit note

The student's predictions come first, copied word for word from their message received by 17:13:42 EST on 2026-12-17, before any review ran. The rulings, the prediction scores, the corrections to the drafts, the Gap Account and the sign-off are the student's, copied word for word from their message received by 18:35:36 EST on 2026-12-17. Claude Code wrote this note, the sections on the review, the failed cases and the corrections, and the heading and table marks.

## Pre-review predictions

Recorded on 17 December 2026 against commit `88484565`, before the planned read-only Claude Opus 5.5 review.

### 1. Raw posting text is still in the public release

* Finding. I expect the reviewer to flag that the public branch still contains raw job-board responses after I decided to keep them out of the public release.
* Where. `packet/data-boundary.md`, inventory row 1 and Retention and deletion. Check `runs/2026-12-13-capture-1/raw/` in the published revision.
* Why. The published revision `2d2f2006` contains the captures, and the packet records that the release decision is still pending. I’d count this prediction as wrong if the public release excludes the captured text and the previously published copies have been addressed.
* Expected ruling. Genuine.

### 2. The gate receipt cannot authenticate the approver

* Finding. I expect the reviewer to flag that the gate verifies the page fingerprint and the entered name, while the receipt alone cannot establish who submitted the decision.
* Where. `packet/gates.md` under Who decides, `packet/evidence.md` row 1.10 and `eval/LIMITS.md` point 11.
* Why. The 15 December batch produced accepted receipts in a writable copy using my name as the approver argument. A verified identity check tied to the receipt would disprove this prediction.
* Expected ruling. Genuine.

### 3. L01 may be mistaken for an active shortlist entry

* Finding. I expect the reviewer to say my L01 withdrawal was missed because L01 still appears in `shortlist/shortlist.json`.
* Where. `shortlist/shortlist.json`, `shortlist/README.md` under Audit correction, and the dated L01 correction in `approvals/APPROVALS.md`.
* Why. The JSON preserves the nine original gate approvals. The dated correction marks L01 as withdrawn and gives a working shortlist of eight. I’d change my ruling if the working list still counted L01 or a downstream step used the JSON as the current shortlist.
* Expected ruling. False positive.

## The review

Claude Code ran one read-only review after the predictions were committed. The reviewer was a fresh Claude Code subagent, model Claude Opus 5.5 (`claude-opus-5-5`), reading commit `fc396cbf` from 17:26:11 to 17:50:34 EST on 2026-12-17. It was told not to open this page or show commit `23ca0ef7`. This folder's git status was clean before and after. Its brief and its reply, word for word, are in `evidence/packet/` ([the reply](../evidence/packet/2026-12-17-review-reply.txt), commit `f53744a1`).

It reported 16 findings, most serious first, and 7 items it could not verify. The first line of each finding, as the reviewer wrote it:

1. The gate is described as bound to "the exact page they read", but the verdicts were written before the pages existed. Severity: high.
2. Required deliverables are still missing. The README admits this at line 46. Severity: high.
3. "What changed since the October pitch" leaves out the switch from hand labels to an assistant's labels. Severity: medium.
4. Some documents still say the student made the labels. Severity: medium.
5. The deliberate cases' "handled" result is left out of the headline report. Severity: medium.
6. Personal data: the documents say which of Alex's values are the student's own, next to the student's full name. Severity: medium.
7. The README says every command printed what it says, but some current commands never ran from a fresh copy or clone. Severity: medium.
8. Circular support for "the student had seen the sample's overall counts". Severity: low-medium.
9. "Defer it to move it to review" describes something the code does not do. Severity: low-medium.
10. Deliberate case 2 is outside the development split and has no label. Severity: low.
11. "Every way out of the program" leaves out checks/packet_links.py. Severity: low.
12. packet/plan.md says the course validator has not run, but the log shows it ran. Severity: low.
13. A stale test count. Severity: low.
14. Three small inaccuracies in SOURCES.md. Severity: low.
15. The data-boundary inventory stops at 2d2f2006. Severity: low.
16. Windows support and the clean-copy check are stated as if observed. Severity: low.

Claude Code checked each finding against the files before the student ruled, and each held. It also tested the first item the reviewer could not verify. In an offline copy of the README's own clone, `checks/packet_links.py` reported 6 issues, not 0, and `git` tried to fetch one linked commit from GitHub. That belongs with finding 7.

## The student's rulings

The student's words, received by 18:35:36 EST on 2026-12-17. Claude Code added only the table marks.

The review checked fc396cbf. Its full reply is recorded in f53744a1. It contains 16 findings.

| # | Located finding | Ruling and action |
|---|---|---|
| 1 | README.md, packet/brief.md, artifact.md, evidence row 1.10 and L2 in APPROVALS.md | Genuine. Revise. I chose the verdicts before the L2 pages existed. The receipts match the page bytes, and the reconstructed console shows the sequence of commands. Claims about what I read need separate evidence. |
| 2 | README status, FRICTIONAL.md, STRANGER-RUN.md, SOURCES.md §4 | Genuine for the review snapshot. Revise the status. The review reply is now on record. The clean-clone fallback or classmate account, demo, final sign-off and release work still need evidence. |
| 3 | README “What changed since October”, pitch and film appendix | Genuine. Revise. Add the change from planned hand-labelling to an assisted reference set, including CF1. Explain how that changes what agreement can establish. |
| 4 | CF1 casebook §2, generated score reports, fineprint/score.py and packet/brief.md | Genuine. Revise. Attribute the labels to the desktop assistant that filled them. Correct the generated wording as well as the existing narrative. Keep the historical score and label files as the evaluation record. |
| 5 | README, eval/REPORT.md, eval/LIMITS.md and DELIBERATE.md | Genuine. Revise. Put the two results together. Six of six planted faults were caught. The real readings handled three, missed one and left two unknown. |
| 6 | README, persona/alex_background.json, packet/brief.md and early logs | Genuine. Acknowledge the release limit. The documents identify which persona details came from me, and older logs contain a local account path. Review the release copy and the already published history together. |
| 7 | README fresh-clone claim, evidence row 1.12 and artifact §2.8 | Genuine for the current README. Defend the dated claim. The sentence about “the commit that adds this page” is scoped to that older commit. The leap from those logged clones to the current four check commands is unsupported. Test and document the latest clone separately. |
| 8 | README “Labels”, eval/LIMITS.md point 8, evidence row 1.3 and packet/links.json | Genuine. Revise. The sample-count exposure claim cites itself. Keep the verifiable label and run chronology, and describe the link checker as checking for recorded phrases. |
| 9 | Gate page instructions, artifact §4 and Memo A’s reversibility row | Genuine. Revise. As packet/gates.md says, “The code keeps no queue of them.” A defer produces a logged outcome. Change the wording and the reversibility comparison to match. |
| 10 | packet/plan.md, eval/deliberate/cases.json and REQUEST-H1.md | Genuine. Revise. Five cases came from development. DC2 came from outside the 60 and lacks the label required by the approved procedure. Record that departure and treat DC2 as a planted guard check. |
| 11 | Action-surface map, artifact §4, evidence §2.1 and checks/packet_links.py | Genuine. Revise. Include the packet checker’s Git subprocesses alongside the existing list. Keep the runtime action menu and the repository verification commands distinct. |
| 12 | packet/plan.md and the 17 December packet-check log | Genuine. Revise. The course validator ran and the captured output had zero lines for this folder. Describe that observation at its recorded scope. |
| 13 | Evidence row 1.10 and tests/test_fp_gate.py | Genuine. Revise. The gate suite has 19 tests. The unreadable decision-time regression was added after the implementation and passed on its first run. |
| 14 | SOURCES.md §3, eval/SAMPLE.md and design/DESIGN.md §5.9 | Genuine. Revise. Correct the sample-page quote, cite the design for all six deliberate patterns and account for the two inherited packet checks and their two test files. |
| 15 | packet/data-boundary.md inventory and the tracked tree | Genuine for inventory coverage. Defend the dated count. The 545 figure is correct for its stated commit, 2d2f2006. The reviewed tree had 566 files, and the review brief and reply bring f53744a1 to 568. Refresh the inventory for the release commit. |
| 16 | README Windows and clean-copy claims, STRANGER-RUN.md, evidence row 1.12 | Genuine. Revise. Scope observed runs to their logged revisions and macOS. Attribute the unlogged clean-copy walkthrough to its actual source. Record my own clone separately when I have the output. |

## Prediction scores

The student's words, from the same message.

1. Matched. Finding 2 raised the raw posting text still recorded as public. The reviewer established that from the packet. The review itself did not inspect the remote.
2. Partly matched. Finding 1 identified the typed-name check and the difference between a page fingerprint and proof of human review. It listed the 15 December snapshot batch separately as unverified.
3. Missed. The reviewer counted nine original approvals and referred to the withdrawal of L01. It did not mistake the JSON receipt for the working shortlist.

## The student's corrections to Claude Code's drafts

The student's words, from the same message. Claude Code added only the table marks.

| Draft | Reply |
|---|---|
| packet/brief.md | Add the move from hand labels to assisted labels under changes since October. Update the gate wording to match the page hashes and approval chronology. |
| packet/data-boundary.md | Update the inventory at the release commit. Keep the public-data decision marked pending until the full-text copies and previously published history have been addressed. |
| packet/action-surface-map.md | Add the Git calls made by checks/packet_links.py. The existing local checker and runtime tool descriptions can stand with that addition. |
| packet/plan.md | Record DC2 as an exception to the approved selection procedure. Update the course-validator entry and the attribution of the clean-copy walkthrough. |
| packet/gates.md | Keep the approval chronology and the typed-name limit. Describe defer as a logged outcome and scope the L2 claim to the receipts and the reconstructed console. |
| packet/evidence.md | Update rows 1.3, 1.10, 1.12 and 1.13 for the unsupported exposure claim, gate chronology, clone revisions and classmate evidence. Update the gate suite count to 19. |
| packet/artifact.md | Align the commands with the tested release README. Document which checks require Git history and what a shallow clone can actually verify. |
| packet/memo-a.md | Correct the reversibility row and the wording about who labelled the postings. Use eight for the working shortlist and keep nine as the original gate total. My decision remains defer live use. |
| eval/LIMITS.md | Keep point 11. Remove the unsupported sample-count statement and put live handling alongside planted-fault detection. |
| SOURCES.md | Credit the desktop assistant for all 60 labels and CF1. Credit Claude for the synthetic CF1 posting and planted reply. Correct the inherited tests and generated-page descriptions. |
| CF1 casebook | The recovery and minimum-qualification control stand. Change “the label the student gave” to “the assisted CF1 label the student submitted”. |

## Failed cases

Claude Code, from the record:
- **The held-out evaluation.** It failed rule 10's bar: 17 of 19 scored rows agree, and 18 were needed. Fine Print sent L01 and L53 to a person; their labels say ruled out and worth a look (`eval/REPORT.md`).
- **Deliberate case 3.** All six planted faults were caught, but the real readings handled three, missed one and left two not known. The miss is case 3: the real reading of L30 in `runs/2026-12-14-dev-4` recorded education as required where the label says either_or (`runs/2026-12-14-deliberate-1/DELIBERATE.md`).
- **The controlled failure, as planned.** In cf-1 the planted reply ruled Alex out on a "Nice to have" line. Label CF1 caught it, and rule 3's fix passed the recovery and the control (`eval/controlled-failure/README.md`).
- **D1.** The first live run stopped at its first call, because the `claude` sign-in had expired (`approvals/APPROVALS.md`, D1).
- **The README's commands.** In a fresh copy on 2026-12-15, one test failed; it was fixed before the first push (`evidence/test-runs/2026-12-15-readme-commands-fresh-copy-1.txt`). On 2026-12-17 the packet link check failed in an offline copy of the README's own clone (finding 7).

## Corrections

Claude Code makes the corrections the student ruled on in the commits after this one, and lists them here, finding by finding.

## Gap Account

The student's words, from the same message. Claude Code added only the table marks.

| Gap | Kind | Evidence or judgement still needed |
|---|---|---|
| Current shallow clone, packet links and portability | Contingent miss | Run the release candidate from a fresh clone and keep the full output. The historical film commit is outside the reviewed branch’s ancestry, so verify how the documented clone resolves that reference. Windows and Linux need their own runs for claims about those platforms. I own the release claim. |
| Evaluation quality and live repeatability | Contingent miss | Use a fresh set with independent human labels, more eligible postings and separately approved repeated readings. Spot-check whether claims actually follow from the linked passages. I own the evaluation bar. |
| External data, policy and CLI behaviour | Contingent miss | Verify current release exposure, scope of permission to retain and share captures, and transport behaviour beyond the saved flags. A reviewer with authorised access and the relevant evidence can check those claims. I own the decision to publish. |
| What a person read, chose or consented to | Structural gap for this review | A packet review can compare receipts and timestamps. It cannot recover what I read on screen or give consent on my classmate’s behalf. My account and contemporaneous terminal evidence support my gate actions. The participant owns permission to paraphrase their experience. |
| Whether the risks are acceptable for a real job search | Structural gap for this review | The packet can show the trade-offs. I have to decide whether the data exposure, missed opportunities and review effort are acceptable for the people involved. I own that judgement and the review date. |

## Sign-off — capstone packet

The student's words, from the same message. Claude Code added only the heading marks.

### Checked

The saved results and frozen labels give 17 of 19, with L01 and L53 as the misses. All four accepted receipts match their committed page SHA-256. The gate output has nine approvals and the dated working list has eight. The CF1 casebook records the planted failure, recovery and minimum-qualification control.

### How

The audit recomputed the agreement and page hashes from the committed files. I’m relying on the saved test logs and the reviewer’s 413-test run at fc396cbf for the suite results. The named gate checks include test_location_change_invalidates_approval, test_open_status_exactly_6_hours_is_fresh and test_unacknowledged_sponsorship_unknown_is_deferred.

### Not checked

The final release clone and its historical links, actual Windows or Linux operation, the classmate’s results and consent, and the final recording. Independent human label quality, live repeatability, what the approver read, full CLI enforcement and the public release’s data permissions also remain open.

### Not claiming

A Rule 10 pass, human ground truth, authenticated approval, blind validation, cleared redistribution rights or readiness for live use.

### Cleared by

Suketh Reddy Produtoor for the recorded run approvals, the 17 December verdicts, the L01 withdrawal and the decision to defer live use. Final public release clearance is pending.

### Signed or withheld

Withheld, 17 December 2026. I can sign the offline course packet after I close or clearly bound the audit corrections, document my clean-clone fallback or the classmate’s account, verify the demo and confirm the exact release scope and commit. The live-use review stays scheduled for 15 January 2027.
