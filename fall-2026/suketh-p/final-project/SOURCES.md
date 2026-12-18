# Sources · Fine Print

Drafted by Claude Code on 2026-12-17 from the record. After the read-only review, the student asked on 2026-12-17 for corrections, which Claude Code made that day (the audit note, "Corrections"). **The student confirmed the corrected page on 2026-12-18** ([packet/audit-note.md](packet/audit-note.md), "Corrections"). Section 4 holds the student's review of the job boards' terms, their decision about what stays public, carried out for the release commit with the published history left as it is, and the other assistants the student used. What is not yet recorded is listed at the end of section 4.

This page lists what Fine Print is built from, what the student wrote and decided, what Claude contributed, and the third-party material with its licence. Each row names where the record shows it.

## 1. What Fine Print is built from

| Source | What it gave Fine Print | Where the record shows it |
|---|---|---|
| The student's JS5 folder, `fall-2026/suketh-p/js5-gate-register-run` at commit `41098bdf` | 24 files carried byte for byte: 13 in `jobwatch/` (the parser, filter v0.2, the quote check, the HTTPS GET), 9 test files, 1 variant and the JS5 persona `persona/alex_morgan.json`. On 2026-12-17, the two packet checks in `checks/` and their 2 test files, carried with only their docstrings changed. After the read-only review that day, Claude Code changed `checks/packet_links.py` and added four tests to `tests/test_packet_links.py` ([evidence/test-runs/README.md](evidence/test-runs/README.md)) | [CARRIED.json](CARRIED.json); `scripts/check_carried.py` prints "24 of 24 checks passed". The packet checks' docstrings name the JS5 commit |
| The October pitch, "Fine Print" (`fall-2026/suketh-p/final-project-film/` at commit `74da159c`, branch `final-project-film-2`) | The project's idea and name | [PROJECT-BRIEF.md at 74da159c](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/74da159c/fall-2026/suketh-p/final-project-film/PROJECT-BRIEF.md); [packet/brief.md](packet/brief.md) |
| The course: the assignment brief and Chapter 15 | The requirements, the ten packet documents, the three devices | `assignments/assignment-final-project.md` and `chapters/15-supervised-capstone.md` in the course repository |
| Nine public job boards, each downloaded once on 2026-12-13 (run `2026-12-13-capture-1`) | The 60 sampled postings (30 development, 30 held-out) | [approvals/REQUEST-C1.md](approvals/REQUEST-C1.md); [eval/SAMPLE.md](eval/SAMPLE.md) |
| Five of those boards (Notion and OpenAI on Ashby; Anthropic, Figma and Stripe on Greenhouse), asked again about 14 held-out postings on 2026-12-15 (L1) and 2026-12-17 (L2) | Whether each posting was still open before the gate | [approvals/APPROVALS.md](approvals/APPROVALS.md) |
| Alex, a fictional applicant | The background every rule compares a posting with | [persona/alex_background.json](persona/alex_background.json) |
| A GPT-based desktop workspace assistant the student used | The 60 labels and label CF1, filled at the student's request before 10:07 EST on 2026-12-14. The clean-copy check of 2026-12-15 | Section 4; [labels/labels.tsv](labels/labels.tsv); [STRANGER-RUN.md](STRANGER-RUN.md) |
| Claude, model `claude-opus-5-5`, through Claude Code's `claude -p` (version 2.1.291) | The readings of the postings in the live runs | 121 saved replies in `runs/*/replies/`, each naming that model and version, now in the evidence bundle; a redacted copy of each in `runs/*/replies-redacted/` |

## 2. What the student wrote and decided

The student says the OpenAI desktop workspace assistant helped draft their 17 December responses (section 4). Their words are recorded here as sent.

| What | Where | Notes |
|---|---|---|
| The twelve rules and the five contract test cases | [CONTRACT.md](CONTRACT.md) | "The words are the student's", with the changes they approved, each dated |
| The five contract tests, committed failing before the code they test | [tests/test_contract_student.py](tests/test_contract_student.py) | Commit `80dfb316`, 2026-12-13 14:17 EST |
| The premortem | [packet/pre-mortem.md](packet/pre-mortem.md) | Commit `5eb5ed34`, before any Phase 2 code. "The words are the student's" |
| The request for the labels, for the 60 postings and for the controlled-failure posting | [labels/labels.tsv](labels/labels.tsv); [eval/controlled-failure/student-label.tsv](eval/controlled-failure/student-label.tsv) | A GPT-based desktop workspace assistant filled them at the student's request (section 4). Commits `8d8d0366` and `bfbf4076`, 2026-12-14 10:07 EST, before Fine Print's first model call |
| Alex's assumptions: work setting, citizenship, clearance, F-1 with OPT dates, sponsorship, earliest start | [persona/alex_background.json](persona/alex_background.json) | Quoted in the student's words. The experience values were made up by Claude Code after the student chose "Make them up" (commit `07ad8d20`) |
| Every approval of a live step, in their own words | [approvals/APPROVALS.md](approvals/APPROVALS.md) | Each recorded word for word |
| The choices that changed the build: "Only ML and data", "Yes, cover them" (rule 3's words), "Yes, make both" (fp-2), "Try another fix" and "Build it" (fp-3), "Freeze fp-3" | [CONTRACT.md](CONTRACT.md); [eval/PROMPT-LOG.md](eval/PROMPT-LOG.md); [approvals/APPROVALS.md](approvals/APPROVALS.md) | Each is the student's answer to a question Claude Code asked |
| The 14 gate verdicts, 2026-12-17 | [approvals/APPROVALS.md](approvals/APPROVALS.md), section L2; [proposals/decisions.jsonl](proposals/decisions.jsonl) | Sent in the chat in their words. APPROVALS.md records that the student ran `review` and `gate-decide` in their own terminal and pasted the output, and that Claude Code ran neither command |
| The audit correction of 2026-12-17: L01 withdrawn from the working shortlist, with the gate's own records left as written | [approvals/APPROVALS.md](approvals/APPROVALS.md), section L2; [shortlist/README.md](shortlist/README.md) | Sent in the chat, received by 12:49:52 EST, and recorded word for word |
| The correction to Memo A: Alex's background is never sent to Claude | [packet/memo-a.md](packet/memo-a.md), section "Correction" | Sent in the same message. Claude Code checked it against the code before correcting the memo |
| The decision, the weights for the nine criteria, and what the student keeps doing themselves | [packet/transfer-reflection.md](packet/transfer-reflection.md) | First sent in the same message. The student's second version, received by 13:21:04 EST, replaced it and is recorded word for word |
| The review of the boards' terms and the decision about what stays public | Section 4 | Sent in the same message |
| How someone affected can contest a result, and the classmate's consent | [packet/data-boundary.md](packet/data-boundary.md), "Whose data, consent, and contesting a result" | Received by 13:21:04 EST on 2026-12-17, recorded word for word |
| The limit of the gate's name check, with the 15 December batch | [eval/LIMITS.md](eval/LIMITS.md), point 11 | The same message, word for word |
| The stranger run, and the student's own clean clone | [STRANGER-RUN.md](STRANGER-RUN.md); [the terminal output](evidence/stranger-run/2026-12-18-student-clean-clone.txt) | The student found a classmate who did not help build Fine Print, scheduled the session for 1 p.m. ET on 2026-12-15 and made commit `2232bbc2` available. What the classmate ran and saw is unconfirmed. On 2026-12-17 the student corrected the record: the walkthrough they sent on 2026-12-15 came from their GPT-based desktop workspace assistant's clean-copy check, not from the classmate's session. On 2026-12-18, with the classmate's account still pending, the student tested a fresh clone of `5712b865` from GitHub themselves, the brief's fallback. Their account, received by 11:54 EST, is recorded word for word, with the terminal output they saved, copied byte for byte |
| Frictional | [FRICTIONAL.md](FRICTIONAL.md) | Entries 1 to 8. Entries 2 to 5 were received by 18:35:36 EST on 2026-12-17, and entries 6 to 8 by 13:31 EST on 2026-12-18; each was recorded word for word |
| The three audit predictions | [packet/audit-note.md](packet/audit-note.md), "Pre-review predictions" | Received by 17:13:42 EST on 2026-12-17 and committed in `23ca0ef7`, before the review began at 17:26 |
| The rulings on the review's 16 findings, the prediction scores, the corrections to Claude Code's drafts, the Gap Account and the sign-off, withheld on 17 December 2026 | [packet/audit-note.md](packet/audit-note.md) | Received by 18:35:36 EST on 2026-12-17, recorded word for word |
| The driver's seat: the task names and the reasons for keeping each task or handing it over | [packet/drivers-seat.md](packet/drivers-seat.md) | The same message, word for word. Claude Code wrote the columns on what Claude and the student did, from the record |
| The rulings on Claude Code's two readings: both accepted | [CONTRACT.md](CONTRACT.md) | The same message, word for word |
| The ruling on the three items the corrections left open: "Use your picks", which accepted Claude Code's pick for each | [packet/audit-note.md](packet/audit-note.md), "Corrections" | Received by 19:17:33 EST on 2026-12-17, recorded word for word |
| The demo's narration | [evidence/demo/NARRATION.md](evidence/demo/NARRATION.md) | The text, sent in the chat on 2026-12-18 and recorded unedited. For the first cut, the student asked for "the same voice sound that you have kept for the Final Project Film" and, after Claude Code pointed out the brief's "Narrate as yourself", chose "Kokoro am_eric". Both cards carried the student's line about the voice, and the student approved that cut: "Approve this cut". That afternoon the student narrated the demo themselves (the table's last row) |
| The confirmation of the corrected drafts, and how the final sign-off, the evidence bundle and the final submission will go | [packet/audit-note.md](packet/audit-note.md), "Corrections" | Received by 11:54 EST on 2026-12-18 and recorded word for word. The message names no commit |
| The review of `a1c1c729`: one wording change, for what the clean clone shows, and the answers on Claude Code's choices | [packet/audit-note.md](packet/audit-note.md), "Corrections" | Received by 12:43 EST on 2026-12-18 and recorded word for word. The sentence is quoted in [STRANGER-RUN.md](STRANGER-RUN.md) and used in [packet/evidence.md](packet/evidence.md), row 1.14 |
| The retention schedule: how long the evidence bundle and every local copy of its files are kept, and how they are deleted | [packet/data-boundary.md](packet/data-boundary.md), "Retention and deletion" | Received by 13:31 EST on 2026-12-18 and recorded word for word |
| The status of the classmate's session, with the clean clone kept as the fallback in row 1.14 | [STRANGER-RUN.md](STRANGER-RUN.md); [packet/evidence.md](packet/evidence.md), row 1.13 | The same message, word for word |
| The go-ahead for the fixes from Claude Code's rubric check: "Make all fixes" | [packet/audit-note.md](packet/audit-note.md), "Corrections" | The same message, word for word |
| Course staff's reply, as the student reported it | [evidence/demo/README.md](evidence/demo/README.md), "The narration"; section 4, "Not yet recorded" | Received by 13:57 EST on 2026-12-18 and recorded word for word |
| The demo in the student's own voice: their choice, their recording, their approval of the new cut and its link | [evidence/demo/README.md](evidence/demo/README.md); [evidence/demo/NARRATION.md](evidence/demo/NARRATION.md) | The student chose "Yes, re-voice it" by 14:02 EST and sent their recording by 14:28 EST, asking Claude Code to "fit it under 4 minutes, no errors, no mistakes". They answered "Approve this cut" for the new cut by 15:10 EST and sent its Google Drive link by 15:14 EST. Their words are quoted as sent. The recording stays with their files, outside this folder |
| The final sign-off, naming `184f9d69` | [packet/audit-note.md](packet/audit-note.md), "Final sign-off — capstone packet" | Received in two messages, by 15:40 and 15:54 EST on 2026-12-18, and recorded word for word; for "Not claiming" the student wrote "Keep it.", so their 17 December section is copied there |

## 3. What Claude contributed

**Claude Code** (model `claude-opus-5-5`, in the Claude desktop app), 2026-12-12 to 2026-12-18. All 157 commits that touch this folder up to `2d2f2006` carry its `Co-Authored-By: Claude Opus 5.5` line, and so does the commit that adds this file (`git log -- fall-2026/suketh-p/final-project`).

- **Code and tests.** Everything under `fineprint/` and `scripts/`, and every test except [tests/test_contract_student.py](tests/test_contract_student.py) and the 11 test files carried from JS5: the 9 pinned in [CARRIED.json](CARRIED.json), and the packet checks' 2. That code was written test-first from the plans in [design/](design/README.md), except one gate test added after the code on 2026-12-17 ([packet/gates.md](packet/gates.md), "The gate in code"). Claude Code also wrote `checks/` and its 2 test files, for JS5; they were carried here on 2026-12-17. After the read-only review that day, Claude Code changed `fineprint/score.py` and `checks/packet_links.py`, each after a failing test. On the student's ruling on the three items the corrections left open, it changed `fineprint/score.py` again and the wording of `fineprint/deliberate.py`, `__main__.py`, `controlled_failure.py` and `labelfile.py`, also after a failing test ([evidence/test-runs/README.md](evidence/test-runs/README.md)). For the release that evening, it wrote `scripts/check_bundle.py`, `scripts/redact_replies.py` and `scripts/make_simulated_replay.py`, made `exposure` stop with a message when the capture is missing, and changed four strings that still called the labels the student's, each after a failing test. One plan was drafted by a Claude Code background agent ([design/README.md](design/README.md)).
- **The reader's prompt.** `fineprint/prompt.py` and its two changes, fp-2 and fp-3. Claude Code proposed each change. It made each one after the student's answer ([eval/PROMPT-LOG.md](eval/PROMPT-LOG.md)).
- **Readings that are Claude Code's.** Where the student's answers left a choice, the code follows a choice marked "Claude Code's reading" ([CONTRACT.md](CONTRACT.md), [INTERFACE.md](INTERFACE.md)). Two of them, listed under "Frozen: fp-3" in [eval/PROMPT-LOG.md](eval/PROMPT-LOG.md), waited for the student's ruling until 2026-12-17, when the student accepted both ([CONTRACT.md](CONTRACT.md)):
  - a met preference without rule 3's words changes nothing;
  - "deep" before learning, neural or reinforcement names a technique.
- **The six deliberate failure cases.** Claude Code picked them and wrote their PLANTED replies (commit `dbeb2826`, [eval/deliberate/cases.json](eval/deliberate/cases.json)). The six patterns are those of [design/DESIGN.md](design/DESIGN.md), section 5.9; the cases file also cites the November film's appendix, section 8, and the Phase 2 plan, Task 13. The October pitch names three of the six.
- **Documents.**
  - Main files: [README.md](README.md), [INTERFACE.md](INTERFACE.md), [design/](design/README.md) and the approval requests ([approvals/](approvals/APPROVALS.md)).
  - Text around the student's words in CONTRACT.md, APPROVALS.md, STRANGER-RUN.md, [shortlist/README.md](shortlist/README.md), [packet/transfer-reflection.md](packet/transfer-reflection.md), [packet/data-boundary.md](packet/data-boundary.md) and [eval/LIMITS.md](eval/LIMITS.md).
  - Evaluation pages: [eval/LIMITS.md](eval/LIMITS.md), [eval/PROMPT-LOG.md](eval/PROMPT-LOG.md) and the [controlled-failure casebook](eval/controlled-failure/README.md).
  - Pages written by Fine Print's own commands: [eval/SAMPLE.md](eval/SAMPLE.md), which names the command that wrote it, and the score pages `eval/DEV-1.md` to `DEV-3.md`, [eval/REPORT.md](eval/REPORT.md) and each run's results page, which say "nothing here is typed by hand". The score pages say "Rows the student labelled needs a person". Since the review, the score command writes "Rows labelled needs a person"; the pages already written are kept as printed, as the student ruled.
  - Test material: the SYNTHETIC controlled-failure posting that CF1 labels, its control, and every PLANTED reply, among them the controlled failure's planted reply. Claude Code wrote all of them; the assistant that filled CF1 did not. The SIMULATED replay fixture (`examples/simulated/`, `runs/simulated-1/`): Claude Code wrote its three CONSTRUCTED postings and four CONSTRUCTED replies, and `scripts/make_simulated_replay.py` made them into a run with no model call, on the student's request of 2026-12-17.
  - The packet drafts ([brief](packet/brief.md), [data boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [Memo A](packet/memo-a.md)), the text around the student's words in the [audit note](packet/audit-note.md) and the [driver's seat](packet/drivers-seat.md), and this file.
- **The read-only review.** A Claude Code subagent (`claude-opus-5-5`) with no access to the conversation that built Fine Print reviewed commit `fc396cbf` on 2026-12-17, from 17:26 to 17:50 EST. Its brief and its reply, word for word, are in [evidence/packet/](evidence/packet/2026-12-17-review-reply.txt).
- **The demo recording.** On 2026-12-18 Claude Code recorded the demo's commands in a fresh clone of `5712b865` from GitHub, drew the frames and the two cards, and assembled `Produtoor_Suketh_INFO7375_FinalProject_demo.mp4`. A first cut had a synthesized voice read the student's narration. For the submitted cut, SHA-256 `f093b66763ca5e1106a00ad525a2403f698f94d5502b6e5b9800887c7f5a2e90`, link <https://drive.google.com/file/d/1JZnR2UCkAk586rGrcJQvDcxWym0T0ue4/view?usp=sharing>, Claude Code transcribed the student's own recording on this computer, cut five slips, shortened its pauses, set its level and speed, and took the synthesized voice out of the cards. Its scripts are kept outside this folder. The MP4 is in the Canvas zip, not in GitHub ([evidence/demo/README.md](evidence/demo/README.md)).
- **Checks it ran.**
  - The test suite on four Pythons.
  - Fresh-copy and fresh-clone runs of the README's commands.
  - The rechecks of saved records.
  - Link and privacy checks.
  - The packet checks: each packet link's target holds its recorded phrase, and the ten documents are there ([evidence/packet/](evidence/packet/)).
  - For the release: the evidence bundle's check, the redacted replies' check and scan ([evidence/bundle/2026-12-17-redacted-replies.txt](evidence/bundle/2026-12-17-redacted-replies.txt)), the SIMULATED fixture's check, and the course's own check ([evidence/test-runs/2026-12-17-course-validator.txt](evidence/test-runs/2026-12-17-course-validator.txt)).
  - The logs are in [evidence/](evidence/test-runs/README.md).

**Claude** (`claude-opus-5-5`, through `claude -p`) read the postings in development runs `dev-2` to `dev-4` and in the held-out run. The single call in `dev-1` failed at sign-in. Its replies are saved in `runs/*/replies/`, now in the evidence bundle, and redacted in `runs/*/replies-redacted/`, with the prompts replaced by their SHA-256. Fine Print's code decides from those readings. The model's own view of the outcome is never read ([README.md](README.md)).

**Not Claude:**
- the boards' answers;
- the approvals and the gate verdicts, which are the student's;
- the labels, which a GPT-based desktop workspace assistant filled at the student's request, and the clean-copy check of 2026-12-15, which the same assistant ran (section 4);
- the OpenAI desktop workspace assistant, which the student says helped draft their 17 December responses (section 4).

## 4. Terms of use, other assistants, and what is not yet recorded

### The boards' terms of use

The student reviewed them and sent this on 2026-12-17 (received by 12:49:52 EST). It is copied word for word, including the address at the end of its first paragraph, which the student says came from the Greenhouse citation (below):

> I’d keep the 8.5 MB of raw responses, the full-text labelling page, and any saved prompts that contain complete postings out of the public release. Greenhouse documents job-listing reads without authentication. Ashby documents its API for an employer’s own careers page and says it does not support tools that aggregate postings through that endpoint. The guidance and customer terms I reviewed gave me no express permission to republish other employers’ full posting text in this repository. docs.greenhouse.io
>
> The public version can carry the code, synthetic examples, aggregate results, and source links and hashes. I’d keep the original evidence for instructor review through an agreed private channel. That decision also needs to account for earlier published commits containing the raw captures.

**Claude Code's note, 2026-12-17.** Claude Code read the three pages the student names below:
- Greenhouse's job board API page, `docs.greenhouse.io/job-board.html`, says only that submitting an application needs authentication. Claude Code found nothing on it about reusing or republishing postings.
- Ashby's public job posting API page, `developers.ashbyhq.com/docs/public-job-posting-api` (updated 2026-10-23), says a company that hosts its own careers page can use the data to fill that page. It says nothing about republishing.
- Ashby's integration partner page, `developers.ashbyhq.com/docs/integration-partners` (updated 2026-12-11), holds the statement the student cites: "We don’t support tools that aggregate postings from our Job Postings API." It points job boards to Ashby's dedicated partner job feeds instead. It says nothing about republishing or storing postings.

The customer terms the student's review mentions are not named.

**Status: carried out for the release commit, 2026-12-17.** Complete posting text sat in three places in this folder:
- the boards' raw answers, `runs/*/raw/`: 19 files, about 8.5 MB, from the capture and the two open-status checks;
- the labelling page, `labels/LABEL-POSTINGS.html`, about 0.4 MB;
- the saved prompts: each of the 121 files in `runs/*/replies/` keeps the prompt sent to Claude, which holds the whole posting (about 2.5 MB in all).

All three are in commits already pushed to the student's public fork and in the open pull request to the course repository. Shorter quotes from the postings also appear in the results, the review pages and the reports, none longer than 209 characters. The decision as sent does not cover those.

The student's go-ahead, as sent (received by 19:52:32 EST on 2026-12-17):

> I'll leave the raw posting text, the labelling page and the saved prompts out of the public commit, and keep the full evidence bundle locally until course staff confirm that I can share it through a private Canvas attachment. The README should explain that full replay requires that bundle and tell authorised reviewers how to request it, where to place the files and which command to run.

What Claude Code did, on 2026-12-17:
- took the 141 files out of the commit (`688c83c3`) and left them on the student's computer, where `.gitignore` keeps them out of later commits;
- listed each with its SHA-256 in [evidence/bundle/SHA256SUMS](evidence/bundle/SHA256SUMS), and wrote `scripts/check_bundle.py`, which checks a copy against that list (`0adc2583`);
- built the evidence bundle: one zip of the 141 files, 9,444,188 bytes, SHA-256 `1d0d48a883417a6d5b9fd512a4f8e287d2475e6aa5b30e1e647d19616250fc4d`, which the student keeps outside the repository;
- made `exposure` stop with a message, not a traceback, when the capture's raw answers are missing (`ec0c0e28`, then `b21064f9`);
- wrote the README's "Full replay needs the evidence bundle": what the bundle holds, how to request it, where to place its files and which command to run.

**The published history: a forward-only release.** The commits on GitHub up to `3738c07e`, the last before the 141 files left the commit (`688c83c3`), still hold all of them, and so does the open pull request. When the student decided, on 2026-12-17, the pushed history ended at `ee94435c`; the push of `5712b865` on 2026-12-18 published the commits after it. Removing them would mean rewriting that history and force-pushing; even then, copies already cloned and the pull request's record of its earlier commits may keep them. The student's decision, as sent (received by 20:32:15 EST on 2026-12-17):

> Proceed with a forward-only release so PR #83 and the cited commits remain usable for grading. Fix CI and make the public checkout runnable on its own. Keep the full evidence bundle local. Include the run metadata, evaluation reports, gate receipts and redacted model replies in the release. Replace embedded prompts with SHA-256 hashes, check the remaining reply text for copied postings and personal details, and disclose that earlier public commits still contain the original files.
>
> Use a synthetic fixture to demonstrate replay from the public checkout. In the README, explain how to replay the original run with the local bundle. Verify both paths from fresh checkouts and record the actual results. The original held-out result of 17 out of 19 should reproduce as the expected evaluation failure.
>
> Work through the submission rubric item by item, fix what you can, and prepare the final candidate locally. Send me the commit hash, the checks that passed and any remaining grading gaps before I approve the push.

What Claude Code did, on 2026-12-17:
- left the history as it is: no commit was rewritten, and README.md ("Data and privacy") says that the earlier commits still hold the original files;
- wrote `scripts/redact_replies.py`, test-first (`cec25043`, then `85ebd0f4`), and made from the bundle a redacted copy of each of the 121 saved replies, in `runs/*/replies-redacted/`: the system and user prompts replaced by their SHA-256, and the rest as saved, including the model, the command, the times and what `claude -p` printed. So the copies keep each reply's session ID, UUID and reported cost. These were public before the release too: the saved replies that hold them are in the commits already on GitHub, up to `ee94435c`;
- scanned the reply text left in the copies against each posting: the longest run of posting text is 209 characters, within the README's limit for quotes in the public files; no email address, phone number or home folder; and none of the seven names on a private list that the student keeps outside the repository (the student's names and user names, the classmate's name and the university's name). A check of capitalised word pairs in the reply text found 17: places, fields of study, teams and one company, and no person's name ([evidence/bundle/2026-12-17-redacted-replies.txt](evidence/bundle/2026-12-17-redacted-replies.txt));
- kept in the release, as before, the run metadata (each run's `results.json`, `RESULTS.md`, `trace.jsonl` and `results/`), the evaluation reports (`eval/`) and the gate's receipts (`proposals/decisions.jsonl`);
- made a SIMULATED fixture that shows the replay from the public checkout, test-first (`8a177c3e`, then `bf264fd3`; [examples/simulated/README.md](examples/simulated/README.md)), and wrote README.md's "Replay from the public files (SIMULATED)";
- ran the course's own check, `scripts/validate_course.py`: it reports nothing in this folder, and the pull request's CI fails on files outside it, which no change here can fix ([evidence/test-runs/2026-12-17-course-validator.txt](evidence/test-runs/2026-12-17-course-validator.txt)).

### Other assistants the student used

The student's words, copied word for word. The first two were received by 13:21:04 EST on 2026-12-17.

**The labels:**

> I asked a separate desktop assistant to fill the 60 labels from the approved review page using my contract and Alex’s fictional background. The committed 60-row TSV and the separate CF1 label match the generated files byte for byte, and both were fixed before Fine Print’s first model call.

**Their 17 December responses:**

> I used the OpenAI desktop workspace assistant to help draft my 17 December responses. Its web-search tool checked the [Greenhouse Job Board API documentation](https://docs.greenhouse.io/job-board.html?utm_source=chatgpt.com), the [Ashby Job Postings API documentation](https://developers.ashbyhq.com/docs/public-job-posting-api?utm_source=chatgpt.com) and [Ashby’s integration partner guidance](https://developers.ashbyhq.com/docs/integration-partners?utm_source=chatgpt.com). The docs.greenhouse.io text in my reply came from the Greenhouse citation.

**Which assistant, and the clean-copy check** (two of the student's answers, received by 13:47:05 EST, without their list numbers):

> The GPT-based desktop workspace assistant in this chat filled all 60 labels and the single CF1 label. The synthetic CF1 posting was already prepared when the assistant labelled it.
>
> The same assistant ran the separate clean-copy check through `exec_command`. It used commit `2232bbc2` and Python 3.13.3. The 383 passing tests and replay results came from that run.

By Claude Code's reading, "this chat" is the student's chat with that assistant. Claude Code is not GPT-based and did not fill the labels.

What the record shows (Claude Code, 2026-12-17):
- **The labels.** `8d8d0366` (the 60) and `bfbf4076` (CF1) are both dated 10:07:04 EST on 2026-12-14, and Fine Print's first model call started at 10:49:07 that day. Neither file has changed since: SHA-256 `fd6353b4…` and `64cf25bf…`. The student attached the 60 in the chat, so Claude Code saw every row before the commit ([eval/LIMITS.md](eval/LIMITS.md), point 8). The generated files are not in the repository, so the byte-for-byte match is the student's statement. The record fits the student's account of CF1: its SYNTHETIC posting was committed at 15:29:11 EST on 2026-12-13 (`6103384c`), the day before the label.
- **The review page**, by Claude Code's reading, is the labelling page, `labels/LABEL-POSTINGS.html`, now in the evidence bundle (README.md, "Full replay needs the evidence bundle"): it is the only page built to show the 60 postings for review by 10:07 on 2026-12-14. CF1's posting has its own page, [eval/controlled-failure/LABEL-POSTING.html](eval/controlled-failure/LABEL-POSTING.html). The student does not say what CF1 was filled from.
- **The clean-copy check.** No log of it is in the repository. Its walkthrough, received in the student's message by 20:22 EST on 2026-12-15, is in [STRANGER-RUN.md](STRANGER-RUN.md), and evidence row 1.12 cites it. `2232bbc2` was on GitHub from 12:32 EST that day.
- **The 17 December responses.** Which of the student's messages that day the assistant helped draft is not itemised. This folder records each as the student sent it.
- **The 15 December batch.** A separate assistant chose gate verdicts and supplied the student's name in a writable snapshot, not in the project checkout. The student's account is [eval/LIMITS.md](eval/LIMITS.md), point 11. None of its decisions is in [proposals/decisions.jsonl](proposals/decisions.jsonl).

### Not yet recorded

- **What the classmate ran and saw.** The student confirms the session of 2026-12-15. The revision they used, their Python version, the commands, what printed and where they needed help are unconfirmed ([packet/evidence.md](packet/evidence.md), row 1.13). The brief's fallback, the student's own clean clone, ran on 2026-12-18 ([STRANGER-RUN.md](STRANGER-RUN.md)).
- **The professor's answer on the evidence bundle:** whether the student may share it as a private Canvas attachment. From the student's report of course staff's reply, received by 13:57 EST on 2026-12-18, as sent: "Permission to share the full evidence bundle as a separate private Canvas attachment is still pending, so I’ll keep the bundle local until the professor confirms."

## 5. Third-party material and licences

| Material | Used for | Licence or terms |
|---|---|---|
| The course repository (a fork of `nikbearbrown/info-7375-prompt-engineering-for-generative-ai`) | This folder's home; the brief and Chapter 15 | MIT, in `LICENSE` at the repository root; `ATTRIBUTION.md` kept. This folder has no licence file of its own |
| Python 3, standard library only | All code and tests | Python Software Foundation License. No other package is imported (checked on 2026-12-17 over every `.py` file outside `runs/`) |
| Claude Code (`claude`, version 2.1.291) and the model `claude-opus-5-5` | Building, and the live readings | Used under the student's Claude account and its terms, not reproduced here |
| Postings from Anthropic, Databricks, Figma, HubSpot, Miro and Stripe (Greenhouse), and from Linear, Notion and OpenAI (Ashby) | The sample, the runs and the open-status checks | The text belongs to each company. No licence was granted. Terms: section 4 |
| `jobwatch/` and the other files carried from JS5 | Parsing, the filter, the quote check, the HTTPS GET | The student's own earlier coursework in this repository |
| faster-whisper 1.2.1 and CTranslate2 4.8.2, with OpenAI's Whisper models `small.en` and `base` in Systran's CTranslate2 conversions, already in the computer's model cache | Transcribing the student's recording on this computer, to find its slips; nothing was downloaded | faster-whisper: MIT; CTranslate2: MIT; Whisper's code and model weights: MIT, as OpenAI states; the cached copies carry no licence file |
| Kokoro-82M v1.0, through `kokoro-onnx` 0.6.1, voice `am_eric`, with eSpeak NG 1.52.0 in `espeakng-loader` 0.2.4 | The first cut's synthesized narration, which the student's own recording replaced; that cut is not submitted | Kokoro-82M: Apache-2.0; kokoro-onnx: MIT; eSpeak NG: GPL version 3 or later, as the eSpeak NG project states |
| PT Mono (the terminal) and Inter (the labels and cards), from the student's Brutalist toolkit's `runtime/fonts/` | The demo's frames and cards | SIL Open Font License 1.1 (`runtime/fonts/PT_Mono/OFL.txt`, `runtime/fonts/Inter/OFL.txt`) |
| FFmpeg 8.1; Pillow 12.3.0, NumPy (1.26.4 for the edit, 2.5.4 for the transcription) and soundfile 0.14.0, imported by Claude Code's demo scripts, which are kept outside this folder | Encoding the demo and its narration; drawing its frames; editing the narration; writing the first cut's voice | FFmpeg: LGPL/GPL; Pillow: MIT-CMU; NumPy: BSD 3-Clause, with bundled parts under other permissive licences; soundfile: BSD 3-Clause |

Apart from the student's own recording of the narration, no other dataset, image, font, voice or recording is used.
