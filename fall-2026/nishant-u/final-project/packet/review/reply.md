# Audit findings: Job-Search Agent 5 evidence packet

These come from reading the documents only. I did not open any repository files, code, JSON records or LINK-CHECK.md. Anything about file contents is as the packet quotes it. They're grouped by severity.

## A. Claims the evidence does not support, or that the evidence contradicts

**A1. The approvals were too fast to be the reviews APPROVAL.md describes.**
- **Where:** `APPROVAL.md` (Attention budget) compared with the timestamps in `CONTROLLED-FAILURE.md` (Results §2, §7).
- **What's wrong:** The attention budget says one honest review takes about 5 minutes per entry, about 40 minutes for 8. The timestamps show:
  - d-01: proposal created at 15:26:00Z, decision recorded at 15:30:29Z. That is 4.5 minutes for 8 entries.
  - d-02: proposal created at 15:34:29Z (worked back from the 48-hour expiry), decision recorded at 15:40:18Z. That is under 6 minutes, and it is supposed to include reading the new posting "in full" first.
- **Why it matters:** The packet's main safety story is that "a person reviewed this batch." By the owner's own standard, that reading did not happen. No document mentions this.

**A2. Audit-note P3 is labeled a false positive, but it is a real gap.**
- **Where:** `packet/audit-note.md` P3; `packet/gates.md` ("Checked at the effect boundary"); `APPROVAL.md` predicate 4.
- **What's wrong:** The "fresh fingerprint" at apply is rebuilt from local memory. It does not re-read the boards. If a posting changes or closes between review and apply and no run happens in between, the fingerprint still matches and the gate passes. The controlled failure caught a change only because a live run was deliberately placed between approve and apply.
- **Why it matters:** The pre-written dismissal is wrong. The gate binds the approval to memory, not to the postings themselves.

**A3. The brief's own "unacceptable result" has already happened.**
- **Where:** `packet/brief.md` (Unacceptable results: "any real personal data in the folder"); `REGISTER.md` (Data, People); `packet/pre-mortem.md` (Privacy row).
- **What's wrong:** The Faire employee's email is real personal data. It sits in committed raw bodies in this folder and on the GitHub fork. The pre-mortem admits this and calls it "a policy choice, not a control."
- **Why it matters:** The brief's success definition fails on its own terms, and nothing in the packet reconciles the two.

**A4. The Faire email is probably in notes.jsonl, which REGISTER forbids.**
- **Where:** `packet/data-boundary.md` (Open items: "notes.jsonl stores full posting text, quoted"); `REGISTER.md` (the email is "never extracted, indexed, copied into memory or notes").
- **What's wrong:** If notes.jsonl quotes full Faire posting text, it very likely contains the contact email. Two further problems:
  - The data-boundary row for that email paraphrases REGISTER as "not extracted, indexed or used." It drops "copied into memory or notes," which is the clause that may be broken.
  - The open item frames the problem as "boilerplate about named programs," not the email.
- **Why it matters:** This may be a privacy breach of the register, and no check (for example, a grep of notes.jsonl and memory.json for the address) is cited.

**A5. REGISTER contradicts itself about where the email lives.**
- **Where:** `REGISTER.md` (People: "Their address stays only where Faire published it (the verbatim bodies)").
- **What's wrong:** The verbatim bodies are on the owner's public GitHub fork. That is a new place of publication, not where Faire published the address.
- **Why it matters:** Republishing on GitHub makes the address easier to index. The register's wording hides that.

**A6. "The decision cannot be reused" is overstated, and d-01 was never revoked.**
- **Where:** `CONTROLLED-FAILURE.md` §7 ("the fingerprint no longer matches any batch the agent can build").
- **What's wrong:** `memory.json` is a plain file in git (`packet/action-surface-map.md` flags this). Restoring memory v6, for example with `git checkout`, would make d-01 match again until it expires at about 2026-12-14T15:26Z. No `revoke` of d-01 is recorded.
- **Why it matters:** A recorded "yes" for a batch that includes a posting known to be dead is still usable. Containment rests on memory never being reverted.

**A7. CONTROLLED-FAILURE contradicts itself about the body_sha256 problem.**
- **Where:** `CONTROLLED-FAILURE.md` §6 ("that one provenance field in the fresh batch is wrong") compared with §7 ("the same 8 keys as the refused rebuild d0279f09… but with r7 list hashes").
- **What's wrong:** apply rebuilds every entry with r6 list hashes. All 8 entries in the rebuilt batch carry r6 hashes next to r7 status and last_seen, not just cf124dba. §7 confirms this: 77cf7f64 and d0279f09 differ only in the hashes.
- **Why it matters:** C20 understates the defect. Predicate 4 ("a fresh fingerprint") is not fully fresh for any entry.

**A8. The packet says the gate "blocked" the unreviewed posting, but it did nothing specific to that posting.**
- **Where:** `FINAL-REPORT.md` [C10]; `CONTROLLED-FAILURE.md` §6 ("the gate stopped that too"); `packet/gates.md` ("the reviewed recovery then passed").
- **What's wrong:** CLAIMS C10's own residual says there is no separate check for new entries. The refusal had other sufficient causes: the last_seen changes alone would have refused it.
- **Why it matters:** This is the same "misleading success" the pre-mortem says to avoid ("report the evidence, not the refusal").

**A9. CLAIMS says nothing is UNSUPPORTED, but C12 contains an unsupported sub-claim.**
- **Where:** `CLAIMS.md` C12 residual ("No file records that reading"); `FINAL-REPORT.md` ("reading the new posting in full").
- **What's wrong:** The only source for the reading is a statement relayed by Claude. By CLAIMS' own rule it should be marked UNSUPPORTED or clearly attributed. A1 makes it less plausible still.
- **Why it matters:** The closing line "No claim in the final report is UNSUPPORTED" is false.

**A10. "Only Nishant U can approve" is stated as fact.**
- **Where:** `FINAL-REPORT.md` [C2]; `packet/brief.md` (Success 1, Decision scope).
- **What's wrong:**
  - The approver is a typed string.
  - The 12-character prefix is printed by `review` and can be computed from the proposal file, so it authenticates nothing.
  - Claude Code ran `propose`, `evaluate` and edited `cli.py` in the same environment. It could run `approve --approver "Nishant U"` just as easily.
- **Why it matters:** The caveat appears only in CLAIMS residuals and the action map. The reader-facing documents state the strong version.

**A11. Brief Success 1 describes a state the system cannot maintain.**
- **Where:** `packet/brief.md` Success 1 ("only while a batch rebuilt from current memory still has that fingerprint").
- **What's wrong:** `approved/<id>.md` is created once and kept. `packet/action-surface-map.md` says "the file stays as a record" even after revoke. Nothing removes or invalidates it when memory changes. Also, Nishant U typed a 12-character prefix, not "that fingerprint."
- **Why it matters:** The success criterion can't be checked as written, and it is false after the next run.

**A12. "Nothing was sent" has no observation behind it.**
- **Where:** `packet/brief.md` Success 3; `FINAL-REPORT.md` [C1]; `packet/action-surface-map.md` ("The only external writes are GET requests").
- **What's wrong:** The evidence is code inspection plus policy. C1's residual admits there is no network capture. REGISTER's "never follows a redirect" has no cited test or capture either. Calling GETs "writes" also muddles the claim.
- **Why it matters:** An observable-state success criterion is backed only by a statement about what the code can do.

**A13. "Model output: none" is false for this packet.**
- **Where:** `packet/evidence.md` (Kinds table); `packet/data-boundary.md` ("no posting text goes to a model provider").
- **What's wrong:**
  - Claude drafted FINAL-REPORT, CLAIMS, EVALUATION, the CONTROLLED-FAILURE Results and every packet page.
  - Claude ran `propose`, `evaluate`, the offline rebuild and the test suite, and read raw posting content (for example, C16 compares description text).
  - REGISTER lists "judge replies."
  The statement is true only for the narrow runtime path.
- **Why it matters:** The evidence hierarchy hides that most of the narrative layer, and several key observations, are model output or model-relayed.

**A14. The human observations reached the record through Claude.**
- **Where:** `packet/evidence.md` (Human observation); `CONTROLLED-FAILURE.md` Results header ("Claude wrote this section from … printed output as Nishant U reported it").
- **What's wrong:** The d-01 refusal record is a human report transcribed by the model. It is not a primary record.
- **Why it matters:** C9 and C11 rest on it, and there is no machine log (C11).

**A15. "None of the 8 has had a per-job check in any run" was checked in only part of the history.**
- **Where:** `CLAIMS.md` C14 (Evidence: "no record … in any `runs/*/W-GH/checks.json`").
- **What's wrong:** JS2 `out/` and `runs/2026-10-2*` also hold per-job records; EVALUATION used "JS2 `out/`" bodies. They weren't searched.
- **Why it matters:** "In any run" is broader than what was searched. The direction probably doesn't change, but the stated support is overclaimed.

## B. Gaps in the gate

**B1. Expiry lost the "or earlier" clause.**
- **Where:** `APPROVAL.md` (Expiry: "48 hours … or earlier if a later run changes the memory record of any posting on it"); `packet/plan.md`, `packet/gates.md` and `packet/artifact.md`, which give 48 hours only.
- **What's wrong:** The approved file shows a 2026-12-14 expiry with no condition. Any later run changes last_seen, so by APPROVAL's own rule the approval lapses at the next run.
- **Why it matters:** The artifact tells readers it is current longer than the owner's rule allows.

**B2. gates.md cites APPROVAL for a fingerprint APPROVAL never defined.**
- **Where:** `packet/gates.md` (Exact content: "fingerprint of the canonical JSON of that batch [APPROVAL: Fingerprint]"; "plus run id, scope, creation and expiry times [APPROVAL: Amendments]").
- **What's wrong:** APPROVAL's Fingerprint section says the hash covers the whole proposal, "not a subset." The Amendment narrows approval to the batch but never amends the Fingerprint section, and says nothing about run id, scope or times.
- **Why it matters:** Two fingerprints exist (proposal f915046f2508 and batch 77cf7f644b57). Which one is bound, and to what, is misattributed.

**B3. The 14 entries left out of review have no recorded defer.**
- **Where:** `APPROVAL.md` (Attention budget: "defers the rest … listed by key"; Outcomes: "Every outcome is recorded"); `CLAIMS.md` C6 and C12 (outcomes.jsonl lines 1 and 2 only).
- **What's wrong:** There is no defer record with condition, checker and deadline for the 14 entries.
- **Why it matters:** Known false accepts can sit in that unlogged tail (see B9).

**B4. The outcome log breaks the "every outcome recorded" rule three ways.**
- **Where:** `CLAIMS.md` C6, C11; `packet/gates.md` (Other outcomes; "Since 2026-12-12, every apply outcome is logged"); `packet/action-surface-map.md` ("apply logs itself"); `CONTROLLED-FAILURE.md` §7.
- **What's wrong:**
  - The refuse record has no `decided_by`, which contradicts gates.md "recorded with who decided."
  - The d-01 refusal is missing.
  - d-02's apply was also on 2026-12-12 but was not logged as an apply. "Since 2026-12-12" should give the time or commit of the fix.
  - CONTROLLED-FAILURE says apply "logged an approve record," while C11 says the line is the older `approve` record and not an apply record. Those disagree about which command wrote it.
- **Why it matters:** The log can't serve as the audit trail the gate design assumes.

**B5. The code that wrote the artifact is not the code that was tested.**
- **Where:** `packet/evidence.md`; `CLAIMS.md` C11.
- **What's wrong:** The apply-log fix changed `agent5/cli.py` after d-02 was written. The 464-test run has no commit hash and no time. No commit is given for the gate that wrote `approved/d-2026-12-12-02.md`.
- **Why it matters:** "Tests pass" is evidence about later code, not about the code that produced the artifact.

**B6. No evidence that the six mutants were killed.**
- **Where:** `packet/gates.md` (the six wrong versions in `tests/js5_mutants.py`); `APPROVAL.md` (Wrong versions).
- **What's wrong:** `packet/evidence.md` shows only `unittest discover`, with no mutant-run command or output.
- **Why it matters:** Catching the wrong versions is the main test-adequacy claim, and its evidence is missing.

**B7. PAUSE: the documents disagree on scope, and nothing tests it.**
- **Where:** `REGISTER.md` ("every run and every approval refuse"); `packet/plan.md` ("run and apply refuse"); `packet/gates.md` ("plus `paused`").
- **What's wrong:** It is unclear whether `approve`, `refuse` or `revoke` honor PAUSE. No test or code line is cited, and "decision_id," the other extra condition, is never defined.
- **Why it matters:** The owner's only stop control is unverified and unclearly specified.

**B8. The authorization check may never run in production.**
- **Where:** `CLAIMS.md` C5 (`agent5/evaluate.py:55` `check_authorization`); `REGISTER.md` (Deferral case).
- **What's wrong:** The check is cited only in the evaluate module. Nothing shows `proposal.build` or `review` calls it. "0 of 234" predates r7, so r7's new postings, including cf124dba, were never cited as checked.
- **Why it matters:** The REGISTER's one stop-and-ask-a-person rule may only exist in evaluation.

**B9. Known false accepts are still eligible for approval.**
- **Where:** `EVALUATION.md` (Disagreements 1–2: E7 and E9 are "on the current shortlist"); `CLAIMS.md` C19 ("could reach a future review batch").
- **What's wrong:** E7 and E9 are probably already in proposal f915046f's 14-entry tail. Neither was refused, while E10 was refused by hand.
- **Why it matters:** The inconsistent handling is unexplained, and "could reach" understates that they are already queued.

**B10. The "defer" outcome can never happen.**
- **Where:** `EVALUATION.md` ("`judge` can return defer only when FILTER v2 gave neither accept nor reject").
- **What's wrong:** E9 and E10 expect defer, but the code has no path to defer for accepted postings.
- **Why it matters:** These are structural defects, but they are reported as ordinary disagreements, and the plan says not to fix them.

## C. Inconsistencies between documents

**C1. "First review batch" means two different things.**
- **Where:** `EVALUATION.md` Disagreement 3 compared with `CONTROLLED-FAILURE.md` §2 and `FINAL-REPORT.md` (The refusal).
- **What's wrong:** At 15:02Z, E10 (8623235002) was "in today's first review batch (entry 8)." d-01's batch was built with that key already refused. At least two r6 proposals exist (c89a63d6a944 cited in C7, and e278d802d205), but evidence.md lists neither, nor the `refuse` or d-01 `approve` commands.
- **Why it matters:** The sequence from refusal to d-01 can't be rebuilt from the evidence table.

**C2. Who actually uses the shortlist is unclear.**
- **Where:** `packet/brief.md` (a fictional job seeker; "nothing here rests on her agreement"; inappropriate "for a real job seeker"); `APPROVAL.md` ("the shortlist I will act on myself"); `EVALUATION.md` ("a posting that I could not take").
- **What's wrong:** The real user is Nishant U, acting on a list filtered for Priya's synthetic profile. The F-1 framing also implies personal information about the owner.
- **Why it matters:** The brief's own "inappropriate" condition applies, and the purpose statement is wrong.

**C3. data-boundary says Nishant U wrote everything in `approved/`, but Claude wrote the proposal.**
- **Where:** `packet/data-boundary.md` (approved/ row, "written by `agent5` commands that Nishant U ran") compared with `packet/evidence.md` (`propose` run by Claude).
- **Why it matters:** The provenance in the inventory is wrong for the proposal the approval rests on.

**C4. The data-boundary inventory is incomplete.**
- **Where:** `packet/data-boundary.md` compared with `REGISTER.md` (Data).
- **What's wrong:** It leaves out:
  - `out/**/raw` and `runs/2026-10-2*/raw.json`, which also hold Faire bodies and the email.
  - `out3/`, snapshots and verify files.
  - `audit/audit.csv` and `labels.csv` (the owner's personal judgments).
  It also shortens deletion to "run folders are deleted," while REGISTER also requires deleting the fork branch and the local clone. Nothing addresses git history.
- **Why it matters:** The retention plan leaves personal data in place.

**C5. Two documents cite each other for the no-send guarantee.**
- **Where:** `packet/data-boundary.md` (the boundary "constrains" the map) and `packet/action-surface-map.md` (the data boundary "limits this map").
- **What's wrong:** Data class does not limit what code can do. Only code does. Each page relies on the other.
- **Why it matters:** This circular support stands in for evidence.

**C6. The action map leaves out the most capable actor.**
- **Where:** `packet/action-surface-map.md`.
- **What's wrong:**
  - There is no row for Claude Code's shell, which can run approve, edit outcomes.jsonl or memory.json, change code mid-run (as it did in EVALUATION) or `git push`.
  - There are no rows for `evaluate`, `revoke` or `linkcheck`.
  - `linkcheck --out packet/LINK-CHECK.md` writes outside the REGISTER Never list's allowed directories.
  - The `approve` row says "Nishant U only," but the command accepts any name. Enforcement happens only at apply.
- **Why it matters:** The capability-versus-authority analysis misses the main source of capability without authority.

**C7. Pre-mortem misfiles failures.**
- **Where:** `packet/pre-mortem.md`.
- **What's wrong:**
  - The sponsorship false friend is filed under "Correlated checks," but the checker caught it. That is a producer bug detected by an independent check.
  - Lost update "Happened" only in a sandbox replay, which is a test, not an incident.
  - Injection "Held in a seeded run" cites no run.
  - "Failure 1" is linked by two different anchors (`#failure-1-lost-update` and `#failure-1-lost-update-r2-runs2026-11-29-r2-replay-replay`).
- **Why it matters:** The failure map is unreliable, and one anchor is probably broken.

**C8. The link check proves less than the brief says, and one link targets the wrong section.**
- **Where:** `packet/brief.md` ("every link was opened"); `packet/artifact.md` (Earlier artifacts).
- **What's wrong:**
  - The linkcheck ran on `packet` only.
  - Several links have no anchor (`../CONTROLLED-FAILURE.md` for a quote), so opening them checks the file, not the quote.
  - Per C7, one of two anchors for the same section must fail, or the checker doesn't check anchors.
  - The link for "faire:8396231002 under 'SQL or Excel'" points to Case 3, the "one option among several" case about 8660923002 and 8856357002.
- **Why it matters:** "Every link was opened" does not show the quotes are there. LINK-CHECK.md isn't included to check.

**C9. Two of three approved Faire entries were weak cases in the earlier JS3 audit, and the packet doesn't flag them.**
- **Where:** `packet/artifact.md` (Earlier artifacts, which names faire:8660923002 and faire:8396231002 as JS3 audit cases under "relevance is not entailment").
- **What's wrong:** These are the same kind of weak skill support as E9, which was expected to defer. The limits section doesn't mention it, and there's no record of re-review. Combined with the duplicate-requisition issue (C16) and the contradicted sponsorship claim (C15), every Faire row has a known defect.
- **Why it matters:** The artifact's limits section understates how weak the approved Faire rows are.

**C10. The sponsorship producer bug is not tracked for a fix.**
- **Where:** `packet/plan.md` (Replanning triggers list only the pay bug).
- **What's wrong:** The sponsorship producer emits "offered" from a retirement-plan "sponsor" on every Faire posting (C15). That is a producer bug with higher stakes for an F-1 reader, yet it has no trigger, owner or version plan. Also, C7's "only one pay fact is known to be affected" comes with no scan of the 8 shortlisted pay claims for the one-"$" pattern.
- **Why it matters:** The higher-stakes bug has no path to a fix.

## D. Missing items and unsupported decision claims

**D1. Human decisions in CLAIMS have no records.**
- **Where:** `CLAIMS.md` C7 ("chose not to fix"), C11 ("asked for the fix and no backfill"), C19 (the quoted "don't add rules to fix disagreements").
- **What's wrong:** None of these decisions has a record, date or source.
- **Why it matters:** The "decision owner" column claims human decisions the evidence doesn't show.

**D2. The evaluation results come from uncommitted code.**
- **Where:** `EVALUATION.md` (What ran: commit 7b9d32e "plus one CLI fix made during this run").
- **What's wrong:** The fix changed which records count as evidence. Separately, "the brief's floor is at least half" refers to a floor that no packet document defines.
- **Why it matters:** C3 and C4 can't be reproduced from a commit.

**D3. "Before the trigger" and "unedited" have no commit evidence.**
- **Where:** `CONTROLLED-FAILURE.md` (header, both Notes); `packet/pre-mortem.md` (Stale state row).
- **What's wrong:** Only APPROVAL has a commit (eed5a8e). The second note, written the same day, is exactly what turns the refusal from a confirmation into an over-determined result, and nothing proves it came before the trigger.
- **Why it matters:** The pre-registration claim rests on assertion.

**D4. The promised one-posting fingerprint demonstration is missing.**
- **Where:** `APPROVAL.md` (Fingerprint: "I will show this with one posting changed").
- **What's wrong:** No evidence row shows it. The controlled failure changed membership and every last_seen, not a single posting.
- **Why it matters:** A stated commitment wasn't met, or isn't evidenced.

**D5. Two of the ten packet documents are empty, so there is no ship decision.**
- **Where:** `packet/audit-note.md`, `packet/transfer-reflection.md`.
- **What's wrong:**
  - Both are headings only, so there is no ship, narrow, defer or stop decision.
  - audit-note says "headings only" but has a filled predictions table with no author.
  - pre-mortem defers its own testing to that empty note.
  - The other eight pages are marked "for Nishant U to review" with no record of review.
- **Why it matters:** The packet is mostly unreviewed Claude drafts and has no decision.

**D6. Two smaller unexplained items.**
- **Where:** `packet/plan.md`; `packet/evidence.md`.
- **What's wrong:**
  - "Incomplete is now the normal exit" while the unchecked backlog grows (C17), with no drain plan.
  - A single run takes memory from v6 to v8, a double increment that isn't explained.
- **Why it matters:** The first means unchecked postings keep piling up. The second can't be verified against the lost-update control without explanation.

---

**Most urgent to fix:**
- **A1** (approvals far faster than the 5-minutes-per-entry budget)
- **A2/P3** (the gate checks memory, not the boards, so it misses changes when no run happens)
- **A4** (the Faire email is probably copied into notes.jsonl)
- **A6** (d-01 is still usable and should be revoked)
- **B8** (the authorization check may not run in production)
- **D5** (two empty documents and no ship/stop decision)