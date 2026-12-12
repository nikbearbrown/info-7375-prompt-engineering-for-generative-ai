# audit-note — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Sections marked "to be written by Nishant" are headings only.

## Predictions before critique
| # | I predict the reviewer will say… | Where | I expect it to be… |
|---|---|---|---|
| P1 | "Live" claims rest on the board list, not per-job checks, so the approved shortlist may contain closed jobs | CLAIMS.md C14; packet/artifact.md | Genuine (I already know it) |
| P2 | The evaluation set is 12 hand-picked cases, and the agent failed E7/E9/E10, yet similar weak postings can still reach the shortlist | EVALUATION.md; CLAIMS.md C19 | Genuine |
| P3 | A posting could change between my review and my approval without the gate noticing | APPROVAL.md; packet/gates.md | False positive: the gate re-checks the fingerprint at apply (controlled failure) |

## Reviewer and what they looked at
- **Who:** a fresh Claude session (model `claude-opus-5-5`), session id `a55650ad-d482-4787-bd5b-ceb7156bb14e`,
  on 2026-12-12. Claude Code ran it on Nishant U's request. It was one call, not a conversation.
- **Read-only, no repository access:** `claude -p --tools ""`, run from a new, empty temporary folder. It had
  no tools: no file reads, shell, web or git. The whole input was one prompt
  ([review/prompt.md](review/prompt.md)): Nishant U's audit instruction, then the full text of 16 files as
  committed at `633cd247`.
- **What it saw:** the 10 packet documents (this file included, with predictions P1–P3 already in it),
  FINAL-REPORT.md, CLAIMS.md, APPROVAL.md, REGISTER.md, CONTROLLED-FAILURE.md and EVALUATION.md.
- **What it did not see:** code, tests, raw board data, memory and notes, run folders, `approved/`, git
  history, LINK-CHECK.md, and the earlier documents the packet links to (PLAN.md, PREMORTEM.md,
  EVIDENCE-MATRIX.md, GATE.md and the rest). Its findings about those are inferences from the 16 files, as
  its reply says.
- **Records:** [review/README.md](review/README.md) (date, times, session id, command),
  [review/reply.md](review/reply.md) (the reply, unedited), [review/reply-raw.json](review/reply-raw.json).
- **Caveat:** because it could read P1–P3, its finding A2 responds to P3 directly. The review is not
  independent of the predictions.


## Findings and my judgments
The reviewer's findings, in its order and with its labels. The short wording is Claude's summary; the full text is in [review/reply.md](review/reply.md). The last two columns are Nishant U's verdicts, given on 2026-12-12 after Claude checked A4, A7, A15, B7 and B8 against the files. Claude wrote them into the table and added the commit hashes and records.

| # | Finding (short) | Where | My verdict (genuine / false positive) | What I'll do (revise / defend / acknowledge) |
|---|---|---|---|---|
| A1 | Both approvals took far less than APPROVAL's ~5 min per entry (d-01 4.5 min, d-02 under 6 min for 8 entries) | APPROVAL.md Attention budget; CONTROLLED-FAILURE.md Results §2, §7 | Genuine (Nishant U) | Acknowledge (Nishant U): my reviews took about 5 minutes for 8 entries and relied partly on Claude's summaries in claude.ai, not only on reading each posting. Only cf124dba's full description was read. C12a is marked UNSUPPORTED (7856d9e0). |
| A2 | P3 is not a false positive: apply rebuilds from local memory, not the boards; with no run between review and apply, a changed posting passes | audit-note P3; packet/gates.md; APPROVAL.md predicate 4 | Genuine (Nishant U) | Acknowledge (Nishant U): my P3 prediction was wrong. `apply` rebuilds from local memory, not from the boards, so a posting that changes with no run in between passes the gate. |
| A3 | The brief's "unacceptable result" (real personal data in the folder) already holds: the Faire employee's email is in committed raw bodies | packet/brief.md; REGISTER.md Data, People; packet/pre-mortem.md Privacy | Genuine (Nishant U) | Acknowledge (Nishant U): the address is in committed raw bodies. Where it is: REGISTER amendment A5 (6e3190fa). |
| A4 | The Faire email is probably copied into notes.jsonl, which REGISTER forbids; the data-boundary paraphrase drops "copied into memory or notes" | packet/data-boundary.md Open items; REGISTER.md Data | Genuine (Nishant U) | Act (Nishant U): the check found the address only in 10 raw files, not in notes or memory, but it was absent by luck. Control added: notes store posting text with email addresses replaced by "[email removed]" (tests 3afc4417, code 2544fb32). |
| A5 | REGISTER says the address stays "only where Faire published it", but the bodies are republished on the GitHub fork | REGISTER.md People | Genuine (Nishant U) | Revise: dated REGISTER amendment (6e3190fa). |
| A6 | "The decision cannot be reused" is overstated: restoring memory v6 would make d-01 match again before expiry; d-01 was never revoked | CONTROLLED-FAILURE.md §7 | Genuine (Nishant U) | Act: Nishant U revoked d-2026-12-12-01 at 16:16:16Z (b8841deb); CONTROLLED-FAILURE note (6b15702a). |
| A7 | The r6 body-hash defect affects all 8 rebuilt entries, not one field; C20 understates it | CONTROLLED-FAILURE.md §6 vs §7; CLAIMS.md C20 | Genuine (Nishant U) | Revise: CONTROLLED-FAILURE note (6b15702a); FINAL-REPORT and CLAIMS C20 (7856d9e0). Checked: all 8 rebuilt entries carried r6 hashes. |
| A8 | "The gate blocked the unreviewed posting" credits the gate with something it did not do specifically | FINAL-REPORT.md C10; CONTROLLED-FAILURE.md §6; packet/gates.md | Genuine (Nishant U) | Revise: CONTROLLED-FAILURE note (6b15702a); FINAL-REPORT and CLAIMS C10 (7856d9e0); gates.md (0aba8576). |
| A9 | C12's "read the new posting in full" has no record, so "No claim … is UNSUPPORTED" is false | CLAIMS.md C12 and closing line; FINAL-REPORT.md | Genuine (Nishant U) | Revise: C12a marked UNSUPPORTED; the "no claim is UNSUPPORTED" line fixed (7856d9e0). |
| A10 | "Only Nishant U can approve" is stated as fact; the approver is a typed string, the prefix is printed, Claude Code could run approve | FINAL-REPORT.md C2; packet/brief.md | Genuine (Nishant U) | Revise: FINAL-REPORT and CLAIMS C2 (7856d9e0); brief.md decision scope (0aba8576). |
| A11 | Brief Success 1 ("only while … still has that fingerprint") cannot hold: the approved file stays after memory changes; a prefix, not the fingerprint, is typed | packet/brief.md Success | Genuine (Nishant U) | Revise: brief.md Success 1 (0aba8576). |
| A12 | "Nothing was sent" rests on code inspection, with no network capture; GETs are called "external writes" | packet/brief.md; FINAL-REPORT.md C1; packet/action-surface-map.md | Genuine (Nishant U) | Acknowledge (Nishant U): no network capture exists. The action map now says so (0aba8576). |
| A13 | "Model output: none" is false for the packet: Claude drafted most documents and ran several commands | packet/evidence.md; packet/data-boundary.md | Genuine (Nishant U) | Revise: evidence.md and data-boundary.md (0aba8576). |
| A14 | The human observation (d-01 refusal) reached the record through Claude; it is not a primary record | packet/evidence.md; CONTROLLED-FAILURE.md Results header | Genuine (Nishant U) | Acknowledge (Nishant U): the d-01 refusal record is my terminal output as relayed by Claude. |
| A15 | C14 "in any run" searched only runs/*/W-GH/checks.json, not JS2 out/ or runs/2026-10-2* | CLAIMS.md C14 | Genuine (Nishant U) | Revise: C14 cites the wider search over all tracked JSON/JSONL, 0 records (7856d9e0). Checked: the first search covered only `runs/*/W-GH/checks.json`. |
| B1 | APPROVAL's expiry "or earlier if a later run changes the memory record" is missing from plan, gates and artifact | APPROVAL.md; packet/plan.md, gates.md, artifact.md | Genuine (Nishant U) | Revise: plan.md, gates.md, artifact.md (0aba8576). |
| B2 | gates.md attributes a batch fingerprint over run id, scope and times to APPROVAL, whose Fingerprint section says the whole proposal | packet/gates.md; APPROVAL.md Fingerprint, Amendments | Genuine (Nishant U) | Revise: gates.md separates APPROVAL's text from what the code fingerprints (0aba8576). |
| B3 | The 14 entries outside the review budget have no recorded defer | APPROVAL.md Attention budget, Outcomes; CLAIMS.md C6, C12 | Genuine (Nishant U) | Act: `defer --entries` added (tests f57e0834, code 53e09130). The defer itself is Nishant U's to record. |
| B4 | The outcome log misses records: no decided_by on the refusal, no d-01 refusal, no apply record for d-02; "since 2026-12-12" is ambiguous; CONTROLLED-FAILURE and C11 disagree on what wrote line 2 | CLAIMS.md C6, C11; packet/gates.md; packet/action-surface-map.md; CONTROLLED-FAILURE.md §7 | Genuine (Nishant U) | Acknowledge (Nishant U). |
| B5 | The code that wrote the approved file is not the tested code; the 464-test run has no commit or time | packet/evidence.md; CLAIMS.md C11 | Genuine (Nishant U) | Acknowledge (Nishant U). |
| B6 | No evidence is shown that the six mutants are killed | packet/gates.md; APPROVAL.md Wrong versions | False positive (Nishant U) | Defend: [runs/2026-12-12-eval/mutants-report.txt](../runs/2026-12-12-eval/mutants-report.txt): "6 of 6 wrong versions caught", each named, the real gate passing each check. |
| B7 | PAUSE scope differs across documents and no test is cited; "decision_id" is never defined | REGISTER.md; packet/plan.md; packet/gates.md | Genuine (Nishant U) | Revise: dated REGISTER amendment matching the code: PAUSE stops run, propose, evaluate and apply; approve may still record a decision, which apply refuses (6e3190fa); plan.md (0aba8576). Checked: tests cover run and apply, not propose or evaluate. |
| B8 | The authorization check may run only in evaluate, not in propose/review; r7 postings are not shown checked | CLAIMS.md C5; REGISTER.md Deferral case | Genuine (Nishant U) | Acknowledge (Nishant U): `propose` and `review` do not run the authorization check, only `evaluate` does. Record: [runs/2026-12-12-eval/authorization-check-f915046f.json](../runs/2026-12-12-eval/authorization-check-f915046f.json), 22 of 22 entries checked, 0 restrictions (df3ccf89). |
| B9 | Known false accepts E7 and E9 are still eligible (likely in the 14-entry tail); E10 was refused, they were not | EVALUATION.md Disagreements; CLAIMS.md C19 | Genuine (Nishant U) | Acknowledge (Nishant U). Checked: E7 (8747498002) and E9 (8372846) are among the 14 unreviewed keys of f915046f. |
| B10 | Defer cannot happen for accepted postings, so E9/E10 are structural defects, not ordinary disagreements | EVALUATION.md | Genuine (Nishant U) | Acknowledge (Nishant U). |
| C1 | "First review batch" means two things; the refuse/approve commands and the r6 proposals are missing from the evidence table | EVALUATION.md Disagreement 3; CONTROLLED-FAILURE.md §2; packet/evidence.md | Genuine (Nishant U) | Revise: evidence.md adds the r6 proposals, refusal and d-01 approval, and says which batch is meant (0aba8576). |
| C2 | Who uses the shortlist is unclear: a fictional seeker's list that Nishant U acts on; the F-1 framing implies the owner's information | packet/brief.md; APPROVAL.md; EVALUATION.md | False positive (Nishant U) | Defend (Nishant U): Priya is fictional, and the F-1 OPT status is her synthetic profile's, not the owner's. Record (outside this folder): `~/the-reallocation-engine/search/examples/priya-nair/profile.yml` in the Reallocation Engine repo, commit d08afdd (2026-08-17): `visa.type: F-1`, `visa.current_status: "F-1 OPT (post-completion, year 1)"`. Claude read it at that commit on 2026-12-12. It is not in this folder (only `data/resume.example.json` is, with no visa field); the course brief describes the same F-1 OPT situation (`assignments/assignment-reallocation-engine-recipe-design.md`, line 24). |
| C3 | data-boundary says Nishant U ran the commands that wrote approved/, but Claude ran propose | packet/data-boundary.md; packet/evidence.md | Genuine (Nishant U) | Revise: data-boundary.md says Claude ran all three `propose` commands (0aba8576). |
| C4 | The data-boundary inventory omits out/**/raw, runs/2026-10-2*, out3/, audit and label files; deletion is shortened; git history is not addressed | packet/data-boundary.md; REGISTER.md Data | Genuine (Nishant U) | Revise: data-boundary.md inventory and deletion (0aba8576). |
| C5 | data-boundary and action-surface-map cite each other for the no-send guarantee (circular) | packet/data-boundary.md; packet/action-surface-map.md | Genuine (Nishant U) | Revise: data-boundary.md and action-surface-map.md rest the guarantee on code (0aba8576). |
| C6 | The action map omits Claude Code's shell, evaluate, revoke and linkcheck; linkcheck writes outside REGISTER's allowed folders; approve accepts any name | packet/action-surface-map.md | Genuine (Nishant U) | Revise: action-surface-map.md rows for Claude Code's shell, evaluate, revoke, linkcheck (0aba8576). |
| C7 | Pre-mortem misfiles: sponsorship under correlated checks; a sandbox replay called "happened"; injection cites no run; two anchors for Failure 1 | packet/pre-mortem.md | False positive (Nishant U) | Defend: both anchors exist. `#failure-1-lost-update` is the prediction and `#failure-1-lost-update-r2-runs2026-11-29-r2-replay-replay` is its result ([LINK-CHECK.md](LINK-CHECK.md), every link ok). |
| C8 | The link check proves less than the brief says; some links have no anchor; the SQL-or-Excel link points at Case 3 | packet/brief.md; packet/artifact.md | False positive (Nishant U) | Defend: [LINK-CHECK.md](LINK-CHECK.md) checks targets, anchors and quoted text ("0 broken"). The "faire:8396231002" quote is in SHORTLIST.md's Case 3 section, line 70: [SHORTLIST: "You can use SQL or Excel to analyze large datasets"](../SHORTLIST.md#L70). |
| C9 | Two of three faire rows were JS3 weak-support audit cases; every faire row has a known defect; not in the artifact's limits | packet/artifact.md | Genuine (Nishant U) | Revise: artifact.md limits (0aba8576). |
| C10 | The sponsorship producer bug has no fix path; the one-"$" pay scan of the 8 shortlisted claims is not shown | packet/plan.md; CLAIMS.md C7, C15 | Genuine (Nishant U) | Acknowledge (Nishant U). |
| D1 | Human decisions in CLAIMS (C7, C11, C19) have no record or date | CLAIMS.md C7, C11, C19 | Genuine (Nishant U) | Acknowledge (Nishant U). |
| D2 | The evaluation ran with an uncommitted CLI fix; "the brief's floor" is undefined in the packet | EVALUATION.md What ran | Genuine (Nishant U) | Acknowledge (Nishant U). |
| D3 | "Before the trigger" and "unedited" have no commit evidence in the documents | CONTROLLED-FAILURE.md header, Notes; packet/pre-mortem.md | False positive (Nishant U) | Defend: commit times (committer clock, UTC-05:00): prediction 7b9d32e2 10:01:21, notes 4cac171b 10:12:25 and 9c4be5a1 10:14:57; d-01 recorded 15:30:29Z (10:30:29 local); r7 lists fetched 15:31:04Z; trigger records committed in 8633b6eb at 10:34:57. `git diff 9c4be5a1 HEAD -- CONTROLLED-FAILURE.md` removes or changes no line: everything since was appended. |
| D4 | APPROVAL's promised one-posting fingerprint demonstration is not evidenced | APPROVAL.md Fingerprint | Genuine (Nishant U) | Act: sandbox demo, one title edited: control 77cf7f64…, edited 6741485e…, apply refused `["fingerprint"]` ([runs/2026-12-12-d4-sandbox/output.json](../runs/2026-12-12-d4-sandbox/output.json), 706cbd2b). |
| D5 | audit-note and transfer-reflection are empty; no ship/stop decision; audit-note says "headings only" but has predictions; other pages are unreviewed drafts | packet/audit-note.md; packet/transfer-reflection.md | False positive (Nishant U) | Defend (Nishant U): audit-note and transfer-reflection are written after the review, by design (Chapter 15: predictions before critique, then findings). |
| D6 | No plan for the growing unchecked backlog; v6 → v8 in one run is unexplained | packet/plan.md; packet/evidence.md | False positive (Nishant U) | Defend: [notes/notes.jsonl](../notes/notes.jsonl): line 33 "W-GH committed memory version 7", line 35 "W-ASHBY committed memory version 8": one commit per worker in run r7. |

### Which predictions came true
- **P1** ("live" rests on the list, not per-job checks): **not raised as a finding.** The reviewer accepted C14's narrowing and only questioned how far its search reached (A15).
- **P2** (12 hand-picked cases; weak postings like E7/E9/E10 can still reach the shortlist): **raised**, as B9 (E7 and E9 still eligible) and B10. C9 makes a related point about two faire rows on the approved shortlist.
- **P3** (a posting could change between review and approval without the gate noticing): **raised** (A2). The reviewer argues it is genuine, not a false positive, because the fingerprint is rebuilt from memory, not from the boards. The verdict is Nishant U's.
- **Not predicted:** the other 38 findings, including the approval timing (A1), the Faire email (A3–A5) and the empty decision documents (D5).

## Evidence-based responses
to be written by Nishant

## Failed cases
to be written by Nishant

## Corrections
to be written by Nishant

## Unresolved gaps
to be written by Nishant

## Gap Account
to be written by Nishant

## Sign-off — Job-Search Agent 5
to be written by Nishant
