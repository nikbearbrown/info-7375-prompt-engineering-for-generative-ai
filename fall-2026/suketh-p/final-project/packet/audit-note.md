# Audit note

The student's predictions come first, copied word for word from their message received by 17:13:42 EST on 2026-12-17, before any review ran. The rulings, the prediction scores, the corrections to the drafts, the Gap Account and the sign-off are the student's, copied word for word from their message received by 18:35:36 EST on 2026-12-17. Their confirmation of the corrected pages, their review of `a1c1c729` and their go-ahead for the fixes that followed, under "Corrections", are copied word for word from their messages received by 11:54, 12:43 and 13:31 EST on 2026-12-18. Their final sign-off, at the end, is copied word for word from their messages received by 15:40 and 15:54 EST on 2026-12-18. Claude Code wrote this note, the sections on the review, the failed cases and the corrections, and the heading and table marks.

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

Claude Code made the corrections the student ruled on, on 2026-12-17, in the commits below. Code changed only after a test failed on the old behaviour; each test log has a row in `evidence/test-runs/README.md`. The student confirmed the corrected pages on 2026-12-18, in a message received by 11:54 EST that names no commit. Their words, as sent:

> Drafts and sign-off. I confirm the corrected packet drafts, Memo A, evaluation limits, source notes and CF1 casebook. I’ve approved the 3:19 demo, and the verified Drive copy matches the approved MP4 byte for byte. The held-out result was 17 out of 19, with 18 needed, so Fine Print stays an offline course prototype. I’ll add my final sign-off once the stranger-run evidence is recorded and I’ve reviewed the exact submission commit.
>
> Evidence bundle. I’ll keep the full bundle on my computer. I’ll share it separately as a private Canvas attachment only if course staff confirm that’s allowed.
>
> Final submission. I’ll approve the final push by its full commit hash. Once that commit is on GitHub, I’ll build the submission zip from its git archive plus the verified MP4, add the same hash to the Canvas draft and upload the zip.

The first two paragraphs of the student's message received by 12:43 EST, their review of `a1c1c729`, as sent:

> I’d make one wording change in STRANGER-RUN.md line 35 and in evidence row 1.14. Use “The README commands recorded in the log ran as written from a fresh GitHub clone.” That scopes the claim to what I ran, including four of the six README checks.
>
> Line 21 is accurate. Keep my clean clone in row 1.14 and the classmate’s session in row 1.13. I agree with classifying my written account as personal and the terminal log as internal. My 11:54 confirmation covered the corrected drafts and did not name a commit.

The first line of the student's message received by 13:31 EST, their go-ahead for the fixes Claude Code's rubric check proposed, as sent:

> Make all fixes. Include the retention decision and Frictional additions below. Send me the new commit hash so I can review the corrected packet before signing.

The rest of that message is recorded where it belongs: the retention schedule in data-boundary.md ("Retention and deletion"), the status of the classmate's session in STRANGER-RUN.md and evidence row 1.13, and entries 6 to 8 in FRICTIONAL.md.

| Commit | Time (EST) | What it holds |
|---|---|---|
| `8fafc9d0` | 18:40 | Failing tests for findings 4 and 7 |
| `f1056d9f` | 18:45 | The code fixes for findings 4 and 7, in `fineprint/score.py` and `checks/packet_links.py` |
| `28693316`, then `d2924488` | 18:57, 18:58 | A failing test, then the fix, for one message of the link check (below) |
| `8feb22c1` | 18:59 | The corrected documents, 14 files |
| `cba37202` | 19:12 | The refreshed inventory, the clone log for finding 7, this list and a second packet-check log |
| `493949c3`, then `3582bd3b` | 19:19, 19:21 | On the student's ruling below: failing tests, then the code, for the deliberate line and the label wording |
| `49a0aca1` | 19:22 | The documents for that ruling |
| `3738c07e` | 19:24 | A second offline clone test, at `49a0aca1`, and the inventory, refreshed |
| `688c83c3`, then `0adc2583` | 20:07 | On the student's release decision (below): the evidence bundle leaves the commit, with a failing test for its check, then the check |
| `ec0c0e28`, then `b21064f9` | 20:07 | A failing test, then the fix: `exposure` stops with a message without the bundle |
| `da15bd87` | 20:12 | The documents for the release decision |
| `4496eff7` | 20:14 | The clone test without and with the bundle, at `da15bd87`, and the inventory, refreshed |
| `cec25043`, then `85ebd0f4` | 20:42, 20:43 | On the student's forward-only release (below): a failing test, then `scripts/redact_replies.py`, the 121 redacted replies and their scan |
| `8a177c3e`, then `bf264fd3` | 20:51, 20:52 | A failing test, then the SIMULATED replay fixture |
| `9e2bad2b` | 20:55 | The course's own check, run on this checkout, and PR #83's CI |
| `27ff6693`, then `2c54feb1` | 21:02, 21:03 | Found while correcting (below): a failing test, then the fix, for four strings that still called the labels the student's |
| `26a08054` | 23:34 | The documents for the forward-only release |
| `e8d1c030` | 23:36 | Found in the rubric pass: brief.md and Memo A no longer say the release decision waits |
| `ad650859` | 23:41 | The fresh clones of `e8d1c030`, without and with the evidence bundle, and the inventory, refreshed |
| `5712b865` | 23:50 | Found in the check of `ad650859`: SOURCES.md and data-boundary row 5 said that, before the release, only dev-1's session ID was public. The saved replies in the commits already on GitHub, up to `ee94435c`, hold the session IDs, UUIDs and costs of all 121 |
| `09135020` | 10:01 | On 2026-12-18, after the student's "Push 5712b865": the push's row in APPROVALS.md, the logs of two fresh clones of `5712b865` from GitHub, and the pages that waited on the push |
| `cdc24285` | 11:21 | On 2026-12-18, after the student's "Approve this cut": the demo's record in `evidence/demo/`, the recording's file name, SHA-256 and link in README.md and SOURCES.md, and the inventory's row 22 |
| `a1c1c729` | 12:09 | On 2026-12-18, after the student's message received by 11:54 EST: their own clean clone, the brief's fallback, with its terminal output (STRANGER-RUN.md, `evidence/stranger-run/`, evidence row 1.14 and plan step 23); their confirmation of the corrected pages, above, which each page now records; and the inventory's row 11 |
| `d0a3b05a` | 12:45 | On 2026-12-18, after the student's review of `a1c1c729`, above: their sentence for what the clean clone shows, quoted in STRANGER-RUN.md ("What it shows") and used in evidence row 1.14 (the claim table and the first residual gap); and their review, quoted above |
| `06f63a72` | 13:53 | On 2026-12-18, after the student's go-ahead received by 13:31 EST, above: the fixes from Claude Code's rubric check, all in Claude Code's own text. Five lines that still asked for the student's confirmation now give it (2026-12-18), and seven places that still called Claude Code's two readings unruled now record the student's rulings (2026-12-17). brief.md no longer places the saved postings in this folder. The published history that still holds the evidence bundle's files now runs to `3738c07e`, and data-boundary.md counts six pushes. The sentences on Claude Code's clone logs now say how far those logs ran the README's commands as written. README.md opens with a two-minute summary, gives its full status after the commands, and says where the loop's other exits ran. With them: the student's retention schedule (data-boundary.md, "Retention and deletion"), their status of the classmate's session (STRANGER-RUN.md; evidence row 1.13) and their Frictional entries 6 to 8 |
| `184f9d69` | 15:31 | On 2026-12-18, after the student narrated the demo themselves and approved the new cut ("Approve this cut", by 15:10 EST): the demo's record in `evidence/demo/` for that cut, its file name, SHA-256 and link in README.md and SOURCES.md, course staff's reply as the student reported it (SOURCES.md), the plan's status line and the inventory's row 22 |
| The commit that adds this row | | On 2026-12-18, after the student's final sign-off, below, which names `184f9d69`: the sign-off, word for word; a log of the suite and the public checks at `184f9d69` (`evidence/test-runs/2026-12-18-reviewed-commit-184f9d69.txt`); and the lines that still said the sign-off was to come, or only that it was withheld, in README.md, SOURCES.md, artifact.md, evidence.md, plan.md, drivers-seat.md, this note and data-boundary.md (rows 15 and 18, and the file count) |

By finding:

1. **What the gate binds.** README.md, brief.md, gates.md, artifact.md and evidence row 1.10 now say a decision is bound to its page's bytes, through the page's SHA-256 in the receipt. They say the student's verdicts were received by 12:01:50, before the four L2 pages were made at 12:10:00, and that the reconstructed console shows the order of the commands. README.md and gates.md quote the student: "Claims about what I read need separate evidence." APPROVALS.md is a record and is unchanged.
2. **Status.** README.md's "Not done yet" names what still needs evidence: the stranger run (the classmate's account, or the student's own clean clone; the clean clone done since: run on 2026-12-18, STRANGER-RUN.md), the demo (done since: recorded and approved on 2026-12-18; README.md, "Where it stands"), the student's confirmation (done since: 2026-12-18, above) and final sign-off (done since: 18 December 2026, "Final sign-off — capstone packet", below), the release work (done since: "The forward-only release", below), and the push the student approves by its hash. Each corrected page said the student had not yet confirmed it; since the confirmation, each says the student confirmed it on 2026-12-18. STRANGER-RUN.md had a section for the student's own clean clone, not run yet; it now holds their account and their terminal output. FRICTIONAL.md holds the student's entries 2 to 5 (`ba653c08`) and, since 2026-12-18, entries 6 to 8 (the table's last row).
3. **Assisted labels.** README.md ("Assisted labels, not hand labels") and brief.md ("Labels") quote the pitch's plan and the film appendix at their commits. They say the assistant filled all 60 labels and CF1, so agreement shows how far Fine Print matches those assisted labels, not the student's reading or any person's.
4. **Who labelled.** The score command now writes "Rows labelled needs a person" (`fineprint/score.py`). brief.md, memo-a.md (E3, E7, E9 and "Against stop", with a dated entry), SOURCES.md and the controlled-failure casebook were corrected; the casebook now says "the assisted CF1 label the student submitted". As the student ruled, the score pages (`eval/REPORT.md`, `eval/DEV-1.md` to `DEV-3.md`) and the label files are kept as the record. A new report therefore differs from `eval/REPORT.md` in its agreement line as well as its title, and, since item 5's change, in its deliberate line.
5. **Both deliberate results.** README.md, brief.md and eval/LIMITS.md now put 6 of 6 planted faults caught beside the real readings: 3 handled, 1 missed and 2 not known. DELIBERATE.md already gave both. On the student's ruling below, the score command's deliberate line now also gives the real readings' count, marked as not part of rule 10 (`493949c3`, then `3582bd3b`). `eval/REPORT.md` is kept as printed.
6. **The release limit.** README.md ("Data and privacy") and data-boundary.md ("Retention and deletion") quote the student's ruling. The release copy was reviewed on 2026-12-17, after the student chose a forward-only release (below): the saved prompts are out of the commit, and the reply text left in the redacted copies was scanned. The published history is not rewritten, and README.md says what it still holds.
7. **The latest commands.** `checks/packet_links.py` now runs git with no network. It lists a link to a commit that a shallow clone lacks as NOT OPENED, not as an issue. README.md, artifact.md and evidence row 1.12 keep each dated claim to its logged commit. The current commands ran in a clone of `8feb22c1` from the local repository, not GitHub (`evidence/test-runs/2026-12-17-folder-clone-offline.txt`). In that shallow clone the link check printed `0 issues, 7 not opened`; in a full clone, `0 issues, 1 not opened`. The same test at `49a0aca1`, after the ruling below, gave the same link results with 420 tests (`evidence/test-runs/2026-12-17-folder-clone-offline-2.txt`). A clone of the release commit from GitHub waits for the push.
8. **The sample-count claim.** Removed from README.md, eval/LIMITS.md (point 8) and evidence row 1.3, with the `links.json` entry that tied evidence.md to the README for it. Point 8 now gives the chronology: the labels were committed 42 minutes before Fine Print's first model call. README.md says the packet checks confirm recorded phrases and judge no claim.
9. **Defer.** gates.md, artifact.md and memo-a.md (E11 and the Reversibility row) now say a defer is a logged outcome, and that the code keeps no queue. Not changed: each page's own line that a ruled-out posting may be deferred "to move it to review", printed by `fineprint/gate.py`. Each page's SHA-256 covers that line, so changing it would stop the four decided pages from matching their receipts. On the student's ruling below, it stays.
10. **DC2.** plan.md records DC2 as a departure from REQUEST-H1's selection procedure. Evidence row 1.7, data-boundary.md (row 6), README.md and eval/LIMITS.md treat it as a planted guard check. `eval/deliberate/cases.json` and REQUEST-H1.md are records and are unchanged.
11. **The checks' git calls.** action-surface-map.md, artifact.md and evidence section 2.1 list the git subprocesses of `checks/packet_links.py` (`git rev-parse`, `git remote -v`, `git show COMMIT:PATH`), apart from Fine Print's runtime actions.
12. **The course validator.** plan.md now says it ran at 17:25 and printed no line about this folder. It ran again at 19:11 with the same result (`evidence/packet/2026-12-17-packet-checks-2.txt`).
13. **The gate tests.** Evidence row 1.10 counts 19 gate tests. It says the test for an unreadable decision time was added after the code and passed on its first run.
14. **SOURCES.md.** The SAMPLE.md quote is corrected, DESIGN.md section 5.9 is cited for all six deliberate patterns, and the two carried packet checks and their two test files are counted.
15. **The inventory.** data-boundary.md counts every file tracked at the commit that adds its latest version, now in 22 rows, and keeps the dated 545 for `2d2f2006`. It was refreshed for the release commit, `5712b865` (598 files), and again for the commit that adds the logs of its clones from GitHub (600), for the commit that adds the demo's record, `cdc24285` (614), and for the commit that adds the terminal output of the student's own clean clone (615).
16. **What was observed.** README.md says every recorded run was on macOS, and scopes each run to its logged commit. README.md, plan.md and STRANGER-RUN.md attribute the clean-copy walkthrough to the student's GPT-based desktop workspace assistant. The student's own clean clone ran on 2026-12-18, on macOS 27.0.1, by their account and their saved terminal output (STRANGER-RUN.md).

**Found while correcting.** The link check called the pull request page, on github.com, "a web address outside GitHub". It now says "a web address, not a file pinned to a commit" (`28693316`, then `d2924488`).

**Found while correcting, for the forward-only release.** Two more, on 2026-12-17:
- Four strings in the code still called the labels the student's, against the student's ruling below: the `--labels` help of `run`, `score` and `deliberate`, and the controlled failure's opening note. The test added for that ruling looked only for "student's label". Widened, it failed on the four (`27ff6693`); then they were changed (`2c54feb1`).
- eval/LIMITS.md said that no line of code under `fineprint/` or `scripts/` had changed since the prompt was frozen. That stopped being true at `f1056d9f`. Five files under `fineprint/` have changed since, and three scripts were added; the prompt and the code that reads and decides a posting have not. LIMITS.md ("The result stands") and eval/PROMPT-LOG.md now say so.

**The student's ruling on the three items left open.** Claude Code's message listed the gate page's line (item 9), the score command's deliberate line (item 5) and the code's own wording "the student's label", with its pick for each, and asked whether to go with its picks. The student's answer, as sent: "Use your picks" (received by 19:17:33 EST on 2026-12-17). The picks: keep the gate page's line, so the four decided pages still match their receipts; give the real readings' count in the deliberate line, marked as not part of rule 10; and say "the committed label" in the code's wording, keeping the saved DELIBERATE.md as written. The last two were made test-first (`493949c3`, then `3582bd3b`; 420 tests pass on four Pythons). "The student's label conventions" stays: those are the student's answers (`labels/conventions.json`).

**The release scope.** The student's message, as sent (received by 19:52:32 EST on 2026-12-17): "I'll leave the raw posting text, the labelling page and the saved prompts out of the public commit, and keep the full evidence bundle locally until course staff confirm that I can share it through a private Canvas attachment. The README should explain that full replay requires that bundle and tell authorised reviewers how to request it, where to place the files and which command to run." Claude Code took the 141 files out of the commit, listed each with its SHA-256 in `evidence/bundle/SHA256SUMS`, built the bundle as one zip that the student keeps, and wrote the README's "Full replay needs the evidence bundle" (SOURCES.md, section 4). Found while doing it: without the bundle, `exposure` ended in a traceback; it now stops with a message. Not done: the review of the release copy together with the published history, which the student's ruling on finding 6 asks for. The commits already on GitHub still hold these files, and the six early logs with the full home path.

**The forward-only release.** Then the student asked for a forward-only release, "so PR #83 and the cited commits remain usable for grading". Their message, as sent (received by 20:32:15 EST on 2026-12-17), is in SOURCES.md, section 4, with what Claude Code did. In short:
- **The history** is not rewritten. README.md ("Data and privacy") says that the earlier commits still hold the original files, and that the six early logs still hold the home path.
- **The model replies** are in the release, redacted: each prompt replaced by its SHA-256 (`cec25043`, then `85ebd0f4`). The scan of the reply text left in them found no run of posting text longer than 209 characters, no email address, phone number or home folder, and no name from the private list (`evidence/bundle/2026-12-17-redacted-replies.txt`). The copies keep the session IDs, UUIDs and costs.
- **The run metadata, evaluation reports and gate receipts** were already in the commit.
- **A SIMULATED fixture** replays from the public checkout (`8a177c3e`, then `bf264fd3`; README.md, "Replay from the public files").
- **CI.** The course's own check finds nothing in this folder. The pull request's CI fails on files outside it, which this folder cannot change (`evidence/test-runs/2026-12-17-course-validator.txt`).
- **The fresh checkouts.** Two fresh clones of `e8d1c030`, from the local repository, not GitHub. Without the bundle, the six checks passed and the SIMULATED replay gave the same decisions on four Pythons (`evidence/test-runs/2026-12-17-release-clone-public.txt`). With it, the held-out replay gave the same decisions on four Pythons, and the score the expected FAIL, 17 of 19 (`evidence/test-runs/2026-12-17-release-clone-with-bundle.txt`). After the push of 2026-12-18, two fresh clones of the release commit, `5712b865`, from GitHub gave the same results (`evidence/test-runs/2026-12-18-github-clone-public.txt`, `evidence/test-runs/2026-12-18-github-clone-with-bundle.txt`).

With this, the release copy is reviewed, as the ruling on finding 6 asks. The published history is left as it is.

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

## Final sign-off — capstone packet

The student's words, from two messages received on 2026-12-18: the first, by 15:40 EST, held "Checked", "How" and "Signed or withheld"; the second, by 15:54 EST, held "Not checked", "Not claiming" and "Cleared by". For "Not claiming" they wrote "Keep it.", so that section is their 17 December one, above, copied word for word. Claude Code added only the heading marks.

### Checked

I reviewed 184f9d69e8c365443464a2bc06c93c05b0296a5b. I checked the audit corrections, my clean-clone record, the 30-day retention schedule, the four gate receipts and the approved 3:55 demo in my own voice.

### How

I ran the fresh GitHub clone of 5712b865 myself. My log records 454 passing tests, 24 carried-file checks, three matching simulated decisions and verification of all 141 bundle files. The held-out replay reproduced all 30 decisions and the original result of 17 out of 19, with 18 needed.

The local suite also passed all 454 tests at the reviewed commit. All four gate receipts matched their page hashes. The approved MP4 in demo/out-own/ matches the recorded Drive download by SHA-256.

### Not checked

My fresh clone covered four of the six README checks. I did not run the redacted-reply or simulated-fixture checks in that session, and the link checker left seven links unopened. My classmate’s observations and consent, Windows and Linux runs, independent human validation of the labels and repeat live readings remain open. The record leaves what I read before choosing the 14 verdicts unconfirmed. I’m still waiting for the professor’s permission to share the full bundle privately.

### Not claiming

A Rule 10 pass, human ground truth, authenticated approval, blind validation, cleared redistribution rights or readiness for live use.

### Cleared by

Suketh Reddy Produtoor for the recorded run approvals, the 17 December gate decisions and L01 withdrawal, the own-voice demo, the retention schedule and the decision to defer live use. I’ll approve the final push separately by its full commit hash.

### Signed or withheld

Signed, Suketh Reddy Produtoor, 18 December 2026. This sign-off covers the offline course packet at the commit named above. I’ll approve the push separately by the full hash of the commit that records this sign-off.
