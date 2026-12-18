# audit-note — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Predictions, verdicts, the Gap Account and the sign-off are Nishant U's; the other sections were written by Claude from the records, for Nishant U to review.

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
Written by Claude from the records, 2026-12-12, for Nishant U to review.
- **Defended with records:** B6 ([mutants-report.txt](../runs/2026-12-12-eval/mutants-report.txt): 6 of 6 wrong
  versions caught); C7 and C8 (both PREMORTEM anchors exist; [LINK-CHECK.md](LINK-CHECK.md) checks targets,
  anchors and quoted text); D3 (commit times: the prediction and both notes were committed 10:01–10:14 local,
  before d-01 was recorded at 15:30:29Z, and nothing above the Results has changed since); D6
  ([notes/notes.jsonl](../notes/notes.jsonl) lines 33 and 35, one commit per worker); C2 (Priya's profile.yml
  in the Reallocation Engine repo, commit d08afdd); D5 (written after the review, by design).
- **Checked against the files before a verdict:** A4 (the address is only in 10 raw files, not in notes or
  memory; absent by luck), A7 (all 8 rebuilt entries carried r6 hashes), A15 (the wider search found 0
  per-job records for the 8 keys), B7 (PAUSE stops run, propose, evaluate and apply; tests cover run and
  apply), B8 (only `evaluate` runs the authorization check; 0 restrictions in f915046f,
  [record](../runs/2026-12-12-eval/authorization-check-f915046f.json)).

## Failed cases
- **My P3 prediction was wrong** (A2). I expected the reviewer's point to be a false positive. `apply`
  rebuilds from local memory, not from the boards, so a change with no run in between passes the gate.
- **P1 was not raised.** The reviewer accepted C14's narrowing and only questioned how far the search went
  (A15).
- **The controlled failure exposed two gaps:** the gate's refusal was printed but not logged, and the rebuild
  used r6 body hashes for all 8 entries
  ([CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)).
- **The evaluation set:** E7 was kept instead of skipped, and E9 and E10 were kept instead of deferred
  ([EVALUATION: Disagreements](../EVALUATION.md#disagreements-stated-plainly)).
- **My reviews** took about 5 minutes for 8 entries and relied partly on Claude's summaries (A1).
- **Claude's first C14 search** covered only `runs/*/W-GH/checks.json`. **Claude's first link checker**
  missed quoted text after a prefix, which was fixed with tests first (f1ff9706, 569eaf96). **Claude's first
  C2 citation** did not find the profile, which lives outside this folder.

## Corrections
Every correction has a date and keeps the text it replaced:
- **REGISTER amendments** A5 and B7 (6e3190fa).
- **CONTROLLED-FAILURE notes** A6, A7 and A8 (6b15702a).
- **FINAL-REPORT and CLAIMS** A7, A8, A9, A10 and A15 (7856d9e0).
- **The packet** A10, A11, A13, B1, B2, B7, C1, C3, C4, C5, C6 and C9 (0aba8576).
- **Code, tests first:** every apply outcome logged (2ad6ff20, fefb1c76); email addresses removed from notes
  (3afc4417, 2544fb32); defer --entries (f57e0834, 53e09130).
- **Records:** the D4 demo (706cbd2b), the B6 mutant report (643a717e), the B8 authorization check (df3ccf89).
- **Nishant U's actions:** revoked d-01 (b8841deb) and deferred the 14 unreviewed keys (745407c0).

## Unresolved gaps
Acknowledged, not fixed:
- A1: my reviews leaned on summaries, and no record shows reading.
- A2: apply does not re-read the boards.
- A3: the Faire address stays in committed raw bodies.
- A12: no network capture.
- A14: the d-01 refusal record is relayed.
- B4: gaps in the outcome log before the fix.
- B5: the tested code is newer than the code that wrote d-02.
- B8: no authorization check in propose.
- B9: E7 and E9 are still eligible, now deferred.
- B10: defer cannot happen for accepted postings.
- C10: the sponsorship producer bug.
- D1: the decisions in CLAIMS have no record.
- D2: the evaluation ran with an uncommitted CLI fix.

Also open:
- The r6 body-hash issue in `apply` (C20).
- The one-"$" pay producer bug (C7).
- 57 unconfirmed postings from r7 (C17).
- No per-job check for any of the 8 shortlisted postings (C14).

## Gap Account
*Nishant U's text, 2026-12-12.*

- **Contingent (more evidence would fix it):** the reviewer saw no code, tests, data or git history, so B6, C7/C8, D3 and D6 were false positives that the records answered.
- **Structural (no document-reader can reach it):** whether I actually read each posting (no record exists, and A1 shows my reviews leaned on summaries); whether a posting is worth Priya's time (seniority tolerance, her priorities); whether an employer really sponsors visas (no posting says, so it needs asking or a DSO); who was at the keyboard when "Nishant U" was typed; and whether a 404 means "closed" or just "moved."

## Sign-off — Job-Search Agent 5
*Nishant U's sign-off, 2026-12-12. The same text was in README.md at commit `58329bed` (the JS5 README).*

```text
Sign-off — Job-Search Agent 5
Checked:      the seven-condition approval predicate plus `paused` and `decision_id` (tests/test_js5_gate.py,
              tests/test_js5_cli.py); the six wrong versions in APPROVAL.md, each caught
              (tests/test_js5_mutants.py; runs/2026-12-12-eval/mutants-report.txt, 6 of 6); refuse/defer/
              escalate/revoke record who decided and both fingerprints (tests/test_js5_outcomes.py,
              tests/test_js5_who.py); defer --entries (tests/test_js5_defer_entries.py); every apply outcome
              logged (tests/test_js5_apply_log.py); refused keys excluded from proposals
              (tests/test_js5_exclusion.py); round-robin order, budget 8 and the reviewed batch
              (tests/test_js5_attention.py); skip checks and their precedence (tests/test_js5_skips.py,
              tests/test_js5_precedence.py); PAUSE before any live request (tests/test_js5_cli_run.py);
              no email address in notes (tests/test_js5_notes_redaction.py); packet links
              (tests/test_js5_linkcheck.py, packet/LINK-CHECK.md). Full suite: 479 tests, OK, 1 skipped
              (JS2 symlink case on Windows). Live: the controlled failure (CONTROLLED-FAILURE.md); sandbox:
              the one-posting fingerprint demo (runs/2026-12-12-d4-sandbox/output.json).
How:          by hand: my verdicts on the 41 audit findings, the refusal, both approvals, the revoke and
              the defer; my reviews relied partly on Claude's summaries (A1).
              by a test written before the code: every test file above was committed failing before its
              code, but Claude Code wrote the tests from my APPROVAL.md and REGISTER.md; I did not write them.
              by recomputation (run by Claude Code): the offline rebuild of the d-01 batch (d0279f09…), the
              per-key r7 report, the searches for the Faire address (A4) and for per-job records (A15), the
              authorization check over f915046f (B8), the D4 sandbox demo.
              with Claude's help: the gate code, tests, link checker, FINAL-REPORT, CLAIMS, the packet
              drafts, and the audit review (a fresh Claude session).
Cleared by:   APPROVAL.md and REGISTER.md written and approved by Nishant U before the gate code; the JS4
              PLAN review and this audit by fresh Claude sessions, with every finding judged by Nishant U;
              review batch 1 refused (E10) by Nishant U; decision d-01 approved by Nishant U, refused by the
              gate at apply, then revoked by Nishant U; decision d-02 approved by Nishant U and cleared by the
              gate at apply; 14 entries deferred by Nishant U; tests and code by Claude Code.
Not checked:  (1) the authorization check is not run by propose or review, only by evaluate (B8);
              (2) 8 of 8 shortlisted postings have no per-job check in any run (C14);
              (3) person binding is not enforced: "Nishant U" is a typed name (A10);
              (4) apply takes body_sha256 from the decision's run, so a later rebuild carries old list
                  hashes (A7, C20), not fixed;
              (5) apply rebuilds from local memory and does not re-read the boards (A2);
              (6) 57 postings from r7 stay unconfirmed, unchecked per job (C17);
              (7) no network capture shows the agent sends only GETs (A12);
              (8) the one-"$" pay-range producer bug and the sponsorship producer bug are not fixed (C7, C10);
              (9) E7 and E9, known false accepts, are still eligible and only deferred (B9).
Not claiming: that any shortlisted job is open today; that any employer sponsors visas; that the agent
              judges which jobs are worth applying to; that the 58.3% skip rate holds beyond the 12 chosen
              cases; that the gate authenticates a person; that I read every posting in full.
Signed or withheld: Signed: Nishant U, 2026-12-12
```

## Final project audit (2026-12-18)

### Predictions before the review (Nishant U)

Written by Nishant U on 2026-12-18, committed alone before any review was run:

- P1: The held-out test is weak: all 20 labels were "not fit", so it can't show the agent finding good jobs. I expect this to be fair.
- P2: The controlled failure is only simulated: the real trigger didn't fail. I expect this to be unfair.
- P3: The agent doesn't check seniority or people-manager roles. I expect this to be fair.

### Reviewer and what they looked at
A fresh Claude session (`claude-opus-5-5`, session id `f98c7f18-8207-4432-bbe9-5cdf7fa408a2`), run by Claude
Code on 2026-12-18 05:08:56–05:12:04Z, exactly as in JS5: `claude -p --tools ""` from a new, empty temporary
folder, one prompt, no tools and no repository access. The prompt was the JS5 instruction followed by the full
text of 19 files as committed at `b2ab7d50` (README.md, the 10 packet documents, CONTRACT-FINAL.md, RUBRIC.md,
EVALUATION-FINAL.md, DELIBERATE-FAILURES.md, CONTROLLED-FAILURE-FINAL.md, REDACTION.md, STRANGER-RUN.md,
heldout/RULES.md). The reply says "17 files"; the prompt held 19. It could read the predictions above.
Records: [review-final/README.md](review-final/README.md), [review-final/prompt.md](review-final/prompt.md),
[review-final/reply.md](review-final/reply.md) (unedited), [review-final/reply-raw.json](review-final/reply-raw.json).

### Findings
The reviewer's 41 findings, in its order and with its labels (its section F had three unlabelled bullets,
numbered F1–F3 here). The short wording is Claude Code's summary; the full text is in
[review-final/reply.md](review-final/reply.md). None had been checked against the code or records when it was written. The last two columns are Nishant U's
verdicts, given on 2026-12-18; Claude Code wrote them into the table, and checked the facts for A3 and D1
before they were entered. claude.ai suggested a grouping of the verdicts, which Nishant U reviewed and decided.

| # | Finding (short) | Where | My verdict | What I'll do |
|---|---|---|---|---|
| A1 | Claude Code did approve and apply (dry run, SIMULATED fallback and recovery, F10 fixture), but the action map says it did not | packet/action-surface-map.md final update; CONTROLLED-FAILURE-FINAL.md; DELIBERATE-FAILURES F10 | Genuine (Nishant U) | Revise (Nishant U) |
| A2 | The "genuine fits" table lists postings Nishant U refused on 12-18 as more than 3 years; most rows are Senior/Staff, not fits under RUBRIC | EVALUATION-FINAL.md Genuine fits; CONTROLLED-FAILURE-FINAL.md batch table | Genuine (Nishant U) | Revise (Nishant U): relabel the "genuine fits" table by RUBRIC.md, not JS3's my_relevant |
| A3 | faire 8660923002 refused as too senior, but faire 8618124002 (same title) approved twice; no record of what the page showed; no opens | CONTROLLED-FAILURE-FINAL.md batch table, step 7 | False positive (Nishant U) | Defend (Nishant U): the page showed different years text: #4 `8618124002` "3+ years building production ML systems", #7 `8660923002` "5+ years of industry experience" (recomputed with the page's own code from proposal `41ef3f46`'s run: [check_a3_d1.py](../runs/2026-12-18-audit-checks/check_a3_d1.py), [output](../runs/2026-12-18-audit-checks/output.txt)). The page stores no copy of what it displayed; this is a recomputation from the same saved text and code |
| A4 | CONTRACT-FINAL was not "before any new code": capture, kit and redaction-fix code commits precede `0b41e182` | CONTRACT-FINAL.md header; README.md | Genuine (Nishant U) | Revise (Nishant U) |
| A5 | Real `apply` accepts `--recheck-replay`; with `--nothing-gone` the re-check passes with no live request; no guard stated | README.md What it is; packet/plan.md; packet/gates.md | Genuine (Nishant U) | Revise (Nishant U): a real-root apply with --recheck-replay must be labelled SIMULATED in the outcome and shortlist, or refused; tests first |
| A6 | "Text was compared" is inferred from a missing `note`; no test shows `same` requires a text comparison | CONTROLLED-FAILURE-FINAL.md Results, step 5 | Genuine (Nishant U) | Revise (Nishant U) |
| A7 | "The endpoint returns 404 for closed postings" reverses JS5's open gap (404 = closed or moved?) | CONTROLLED-FAILURE-FINAL.md step 8 | Genuine (Nishant U) | Revise (Nishant U) |
| A8 | "Labelled blind" overstated: company names shown, group C from development memory, Claude saw the 35-kit, no transcript for RUBRIC's claude.ai claim | README.md item E; packet/plan.md H4 | Genuine (Nishant U) | Revise (Nishant U) |
| A9 | JS5 transfer reflection credits a per-job 404 check at apply; gates.md says it was a fingerprint mismatch; no correction note | packet/transfer-reflection.md The decision | Genuine (Nishant U) | Revise (Nishant U) |
| B1 | Controlled failure still called "not yet run" | README.md artifact table; packet/transfer-reflection.md Records | Genuine (Nishant U) | Revise (Nishant U) |
| B2 | Artifact page says no final-project shortlist approved; `approved/d-2026-12-17-01.md` exists | packet/artifact.md final update | Genuine (Nishant U) | Revise (Nishant U) |
| B3 | Gates says per-job text unconfirmed, then reports it matched; README sign-off omits the 2 live comparisons | packet/gates.md final update; README.md sign-off | Genuine (Nishant U) | Revise (Nishant U) |
| B4 | Data boundary says review-page records don't exist and stay on the laptop; three exist, two committed | packet/data-boundary.md final table | Genuine (Nishant U) | Revise (Nishant U) |
| B5 | Audit note has the predictions and also "Predictions: TO BE WRITTEN"; README lists them as not done; no hash | packet/audit-note.md; README.md | Genuine (Nishant U) | Revise (Nishant U) |
| B6 | README calls `runs/2026-12-18-controlled-failure-SIMULATED/` the git-ignored snapshot; it is committed | README.md What ran | Genuine (Nishant U) | Revise (Nishant U) |
| B7 | README drops "for how long" from the review page; every `views` field is empty, so duration capture is unshown | README.md item C; CONTRACT-FINAL item 3 | Genuine (Nishant U) | Revise (Nishant U) |
| B8 | Re-check ceiling "at most 7" for 6 GH + 2 Ashby ignores the retry (8) | packet/action-surface-map.md final | Genuine (Nishant U) | Revise (Nishant U) |
| B9 | Evaluation command differs: `--labels-commit 37d9ce5c` in evidence, absent in README and plan | packet/evidence.md; README.md step 3; packet/plan.md H5 | Genuine (Nishant U) | Revise (Nishant U) |
| B10 | Check order (FILTER first) contradicts rows attributed to `location` first and F1's liveness-first | EVALUATION-FINAL.md breakdown; DELIBERATE-FAILURES F1, F2 | Genuine (Nishant U) | Revise (Nishant U) |
| C1 | A default 8-entry, Greenhouse-heavy batch exceeds W-GH's 6 checks and is always refused `unverified`; the offered recovery batch was such a batch | packet/plan.md final; CONTROLLED-FAILURE-FINAL.md recovery decision | Genuine (Nishant U) | Acknowledge (Nishant U) |
| C2 | Entries outside the chosen budget (14 of 16, 14 of 15) were not deferred; repeats JS5 B3 | CONTROLLED-FAILURE-FINAL.md | Genuine (Nishant U) | Acknowledge (Nishant U) |
| C3 | The 48-hour expiry bounds proposal age, not data age (12-18 proposal on 12-12 data) | packet/plan.md; packet/gates.md | Genuine (Nishant U) | Acknowledge (Nishant U) |
| C4 | `purpose="heldout-transfer"` and "one capture only" are conventions, not code controls | heldout/RULES.md; README.md | Genuine (Nishant U) | Acknowledge (Nishant U) |
| C5 | No document says whether PAUSE stops the re-check, review-page or capture | packet/gates.md; README.md | Genuine (Nishant U) | Revise (Nishant U) |
| C6 | The propose-time authorization skip is tested on one exact phrase, presented as general | README.md item B; DELIBERATE-FAILURES F5 | Genuine (Nishant U) | Revise (Nishant U) |
| D1 | Whether the redacted address is still in this branch's history (ancestry of `58329bed`) is unshown | REDACTION.md; README.md | False positive (Nishant U, on the evidence) | Defend (Nishant U): the address is in no commit reachable from this branch: 0 of 3174 commits change it (`git log -S`, binary as text, case-insensitive), 0 files in HEAD, `58329bed` is not an ancestor; the same search finds it once in `58329bed`'s history (positive control) ([check_a3_d1.py](../runs/2026-12-18-audit-checks/check_a3_d1.py), [output](../runs/2026-12-18-audit-checks/output.txt)). The older branches nishant-u-js1…js5 still hold it |
| D2 | "Still open from JS5" omits the 57 unconfirmed r7 postings and E7/E9 (both in the default recovery batch) | README.md sign-off facts | Genuine (Nishant U) | Revise (Nishant U) |
| D3 | Clean-clone test ran at `824aaa5a`, before the controlled-failure and `--nothing-gone` commits; step 6 now gives 16, not 22 | README.md; STRANGER-RUN.md | Genuine (Nishant U) | Revise (Nishant U): re-run the clean-clone test |
| D4 | The 600-test run and 183-link check carry no commit hash; repeats JS5 B5 | packet/evidence.md final table | Genuine (Nishant U) | Revise (Nishant U) |
| D5 | Dry-run evidence was deleted; the pre-fix false `changed: title` rests on Claude Code's account | CONTROLLED-FAILURE-FINAL.md dry run; packet/evidence.md | Genuine (Nishant U) | Acknowledge (Nishant U) |
| D6 | Held-out verdicts can't be re-derived by a reviewer (sealed mapping local, evaluate refuses a rerun) | heldout/RULES.md; STRANGER-RUN.md | Genuine (Nishant U) | Revise (Nishant U): commit the held-out sealed mapping now that the evaluation is done, and check its sha256 against SEAL.json |
| D7 | Prediction says "the 8 approved jobs" before any approval; the test then ran on 2 postings chosen afterwards; narrowing not counted as a change | CONTROLLED-FAILURE-FINAL.md Prediction; README.md commit list | Genuine (Nishant U) | Acknowledge (Nishant U) |
| D8 | "Memory holds 100 and 18" has no command or record behind it | README.md pitch table | Genuine (Nishant U) | Revise (Nishant U) |
| D9 | No final-project report for brief Success 2; Success 1 not rewritten for the re-check | packet/brief.md | Genuine (Nishant U) | Acknowledge (Nishant U) |
| E1 | Held-out design could not test the guessed borderline AI/ML disagreements: 16 of 20 were title rejects; only the title filter was tested | EVALUATION-FINAL.md; CONTRACT-FINAL item 4; README.md item E; packet/brief.md | Genuine (Nishant U) | Acknowledge (Nishant U) |
| E2 | No held-out posting tested seniority or people management, the known error modes (F6, F8, F9) | EVALUATION-FINAL.md; DELIBERATE-FAILURES.md | Genuine (Nishant U) | Acknowledge (Nishant U) |
| E3 | The agent never defers; RUBRIC's "unknown" never used; JS5 B10 carried forward silently | EVALUATION-FINAL.md; RUBRIC.md | Genuine (Nishant U) | Acknowledge (Nishant U) |
| E4 | Pre-mortem doesn't record the new unpredicted failure modes (A5, C1, A3) | packet/pre-mortem.md final | Genuine (Nishant U) | Revise (Nishant U) |
| F1 | Step 5 still asks "whether you take this path"; it never applied, so "not applicable" | CONTROLLED-FAILURE-FINAL.md step 5 | Genuine (Nishant U) | Revise (Nishant U) |
| F2 | "Every feature had its tests committed before its code", but `51db9ed4` changed test and code together | README.md sign-off | Genuine (Nishant U) | Revise (Nishant U) |
| F3 | "No live run since 2026-12-12" is ambiguous: live GETs on 12-17 and 12-18; re-check results not written to memory | README.md | Genuine (Nishant U) | Revise (Nishant U) |

The reviewer's own "most important to fix first": A1, A5, A2 and A3, C1, A4, D1.

### Which of my predictions came up
- **P1** (held-out test weak, all "not fit"): **came up**, as E1 (the design could test only the title
  filter) and E2 (no held-out posting tested seniority or people management). A2 goes further: it says the
  "genuine fits" table shown beside the held-out set is itself mostly not fits under the rubric.
- **P2** (controlled failure only simulated): **did not come up as stated.** No finding objects that the
  failure was SIMULATED. Related: D7 (the test was narrowed from 8 to 2 postings after the prediction), A5
  (the replay path can satisfy the re-check), A1 (Claude Code ran the SIMULATED applies).
- **P3** (no seniority or people-manager check): **came up**, as E2, and indirectly in A2 and A3.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

*(Revised 2026-12-18 (final audit B5, Nishant U's verdict: genuine, revise): this section said "No final-project audit has been run yet", with the predictions, reviewer and
findings TO BE WRITTEN. The audit has run: predictions committed alone (`b2ab7d50`), the review
(`05c525db`), the findings and verdicts are in
[Final project audit (2026-12-18)](#final-project-audit-2026-12-18) above.)*

### Failed cases (facts from the records)
- DELIBERATE-FAILURES: F6 (3–5 years), F8 (8+ years) and F9 (people manager, no title word) were kept. All three
  were predicted before the run ([DELIBERATE-FAILURES.md](../DELIBERATE-FAILURES.md)).
- Re-check: a false `changed: title` from a trailing space, found by the dry run and fixed
  ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md)).
- Held-out: no disagreement, but every label was "not fit", so missed fits could not be measured
  ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).

### Gap Account
What a document-only reviewer could never check: "Whether I actually read each posting; whether a job is truly
worth Priya's time; whether an employer really sponsors visas; whether a 404 means 'closed' or just 'moved'."
(Nishant U, 2026-12-18)

Records that bear on it: the empty `views` and `opened_keys` in every review-page decision
([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md)); [RUBRIC.md](../RUBRIC.md); the sponsorship
claims marked `contradicted` ([artifact.md](artifact.md)); A7 above.

### Sign-off
Signed by Nishant U, 2026-12-18: [README.md: Sign-off — Final Project](../README.md#sign-off--final-project).
