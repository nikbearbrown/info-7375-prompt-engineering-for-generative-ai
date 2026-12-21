# R2 critique: original text, preserved unedited

This header was added by the development session (Claude Opus 5.5) when filing the critique.
Everything below the line is the reviewer's report, unchanged apart from one transport artifact:
the Claude Code harness indents every line of a subagent's report by two spaces, and those two
spaces were removed. The exact text is kept in [R2-CRITIQUE.txt](R2-CRITIQUE.txt). This Markdown copy
changes one thing. R2-04 quotes a link from pre-mortem.md whose target, `audit-note.md`, resolves
only from `packet/`, so here that link points to `../../../packet/audit-note.md`.

- **Review:** R2, the fresh-context, read-only critique required by Chapter 15 ("Audit the reviewer").
- **Requested by:** Aditya, 2026-12-20: "R2: go … Conduct the independent fresh-context, read-only
  R2 critique against the complete project, all ten packet documents and the final project
  requirements. Form findings independently before consulting my predictions."
- **Reviewer:** a Claude Code subagent (general-purpose) launched from the development session,
  with none of that session's conversation context. Its model is the development session's own
  (Claude Opus 5.5), so its blind spots are correlated with the builder's (audit-note 9.5).
- **Reviewed revision:** `128beca980704aa3a2b8fdd0f2e552440ad71165`. The predictions in
  audit-note 9.1 were committed in that commit at 2026-12-20 16:21:50 −0500, before the reviewer
  started (21:22:44Z = 16:22:44 −0500).
- **Inputs given:** a write-protected extraction of that commit; read-only `git` access; the brief
  PDF; Chapter 15.
- **Instructions given:**
  - do not read audit-note lines 16–29 (9.1) until every finding is final;
  - write nothing;
  - never open the sealed held-out locations or `_private/`;
  - findings must cite located evidence and must not be padded.
- **Not done here:** genuine or false-positive judgments, the Gap Account decisions and every
  correction. Those are Aditya's to decide (audit-note 9.2 and 9.5).

---

- Review: R2, fresh-context read-only critique
- Reviewer model: Claude Opus 5.5 (`claude-opus-5-5`), running as a Claude Code subagent
- Reviewed revision: 128beca980704aa3a2b8fdd0f2e552440ad71165 (snapshot of `fall-2026/aditya-r/final-project`)
- Timestamp: started 2026-12-20T21:22:44Z, findings finalised 2026-12-20T21:30:10Z. Section 9.1 was read only after the end timestamp.
- Scope actually read:
  - **Grading sources:** `Final Project requirements.pdf` (all 5 pages); `chapters/15-supervised-capstone.md` (sections: Ten artifacts, Controlled failure, Casebook, Audit the reviewer, Gap Account, Handoff, Sign-off, Ship/narrow/defer/stop, Driver's seat).
  - **Top-level documents:** README.md, ARCHITECTURE.md, CONTRIBUTIONS.md, SOURCES.md, FRICTIONAL-RESPONSES.md, PREDICTIONS.md, STRANGER-RUN.md and LICENSE in full. VERIFICATION.md header plus V-11 to V-17, with headings of V-01 to V-10. FRICTIONAL.md header, entry headings and "Account:" lines, and the entries at lines 286, 375, 404 and 433.
  - **Packet:** brief, data-boundary, action-surface-map, plan, gates, pre-mortem, evidence, artifact and transfer-reflection in full. audit-note lines 1–15 and 30–105 before writing the findings; lines 16–29 only afterwards.
  - **Run evidence:** runs/demo/controlled-failure-20261218/EVIDENCE.md and server-log-api-lines.txt. runs/stranger-run/2026-12-19/INDEX.md, SHA256SUMS and STRANGER-RUN-OBSERVATIONS.md. Screenshots 01, 03 and 07 viewed.
  - **Results:** eval/results/final/REPORT.md, attempt.json, eval/FREEZE.json, eval/results/posthoc/heldout_posthoc.json, data/challenges.jsonl, runs/eval/dev/{finetuned,keyword,untrained}.json and runs/eval/challenges/finetuned.json (overall), runs/training/…/run.json (summary fields).
  - **Code:** daythread/api.py lines 440–926 (scoring, run_checks, review_snapshot, decide, revise_proposal, execute, run_session), daythread/policy.py, the `from_pretrained` lines of daythread/checker.py, server/app.py (endpoint list and lab endpoint), server/__main__.py, server/scenarios.py (ids), start.sh, data/exclusions.py line 34. Greps over eval/final.py, web/src, web/dist, tests/ and daythread/INTERFACE.md (headings, §9, §10). Head of tests/claude/README.md.
  - **Git (read-only):** project log with author and committer dates; `git show` of a0d225d0, a0daf9a2, 8e9fc192, 6879c25b, c70c8019 and 128beca9; README.md and packet/artifact.md at d5ebf11c; history of tests/acceptance and eval/final.py; tracked-file counts at 128beca9.

## Findings

### R2-01: Many decisions and events are dated 2026-12-19, but they were committed on 2026-12-18. The worst case puts pre-run decisions "after" the held-out run.
- **Severity:** high
- **Rubric area:** Evaluation (claims no stronger than the evidence); honesty rule; Frictional traceability; packet integrity
- **Finding:** Across the packet, the pre-run decisions D-01, D-02, the leakage stop rule, Aditya's P-01/P-03 marks, his demonstration statement, and the checks V-13 and V-14 are dated 2026-12-19. The commits that first contain this text are dated 2026-12-18. So are the application's own timestamps, and the held-out run itself (2026-12-18T23:13Z). As written, decisions that the text says were "committed before the held-out file was opened" carry a date one day after the run.
- **Evidence:**
  - packet/gates.md:73: "Margin on the cap (D-01, 2026-12-19)".
  - packet/gates.md:74: "(D-02, 2026-12-19)".
  - packet/gates.md:75: "Final-evaluation leakage stop rule (Claude's specification, 2026-12-19, committed before the held-out file was opened)".
  - These three rows were added in commit a0d225d0, dated **2026-12-18 18:12:08 −0500**. Its diff contains "+| Margin on the cap (D-01, 2026-12-19)".
  - eval/results/final/attempt.json: `"started_at": "2026-12-18T23:13:12Z"`. README.md:6 says "run once on 2026-12-18".
  - PREDICTIONS.md:19–20 and 33 ("mark added 2026-12-19") and :92: committed in a0d225d0 (12-18). PREDICTIONS.md:49 "Recorded 2026-12-19": P-02's observed result was committed in a0daf9a2 (2026-12-18 18:31:21 −0500).
  - runs/demo/controlled-failure-20261218/EVIDENCE.md:4–6: "His account is his message of 2026-12-19 … Claude … extracted everything below … on 2026-12-18, after the demonstration". The account is dated after the extraction, and both are in a 12-18 commit.
  - VERIFICATION.md:521 (V-13 "(2026-12-19)") names candidate commit 8e9fc192 (12-18 18:23) at :525. VERIFICATION.md:552 (V-14 "(2026-12-19)") names 6879c25b (12-18 18:19). Both headings already read "(2026-12-19)" in a0daf9a2 (12-18 18:31).
  - CONTRIBUTIONS.md:52–62 dates Aditya's decisions and Claude running "the held-out evaluation once (V-12)" as "2026-12-19". VERIFICATION V-12 (:490) says 2026-12-18.
  - FRICTIONAL.md:375 and :404 (headings "2026-12-19"); FRICTIONAL-RESPONSES.md:12, 24, 25; packet/evidence.md:3 and :86; SOURCES.md:4.
  - The actual order in git is sound: a0d225d0 (decisions) → c1149c92 freeze 18:12:33 → 8c9f4291 dry run 18:13:05 → run 23:13:12Z at head 8c9f4291 → 25b6c787 at 18:14:49 −0500.
- **Why it matters:** The held-out protocol is the project's main credibility argument. A grader comparing dates will see a pre-run decision dated after the run, and a statement received "2026-12-19" inside a 2026-12-18 commit. The brief treats misstating what was verified, and when, as an integrity matter.
- **Recommended correction:** Re-date every affected entry from the commit timestamps and raw timestamps, which agree with each other. Add one note explaining the error and pointing to the commit sequence above as the evidence of order. Make the dates consistent in gates.md, PREDICTIONS.md, EVIDENCE.md, CONTRIBUTIONS.md, VERIFICATION.md, FRICTIONAL.md, FRICTIONAL-RESPONSES.md, evidence.md and SOURCES.md.
- **Confidence:** high

### R2-02: The packet describes the loop and its tool permissions more strongly than the code supports.
- **Severity:** high
- **Rubric area:** Working agentic system (loop, tools with an enforced permission policy); Control (action-surface map)
- **Finding:** `run_session` is a fixed pipeline: `record_turn` for each turn, then `verify_raw`, then `run_checks`, with one retry on a transient checker failure. It has no tool selection, no tool allowlist and no memory lookup, and its only decision is the retry. The action-surface map and plan still describe allowlisted loop tools, a memory lookup and a loop policy that denies cross-client reads. The 2026-12-19 code check kept those rows unchanged. Both the controlled failure and the held-out workflow bypass the loop.
- **Evidence:**
  - daythread/api.py:834–926: the step sequence is hard-coded; the only branch on outcome is at :908–925 (retry once if `checker_transient`). grep finds no tool allowlist in api.py; `PermissionDenied` is used only for raw edits (:422–424) and for proposal revision (:728–737).
  - packet/action-surface-map.md:12: "Read raw turns … | loop tools | … | loop policy (allowlisted tool)".
  - packet/action-surface-map.md:16: "Look up earlier observations (memory) | read | loop tool | observations for the same client only | loop policy; cross-client reads denied".
  - packet/action-surface-map.md:40–41: "The table is kept as written". Its correction table (:43–51) does not mention these rows.
  - packet/plan.md:38–39: "decide with a small explicit policy plus the checker's signal, act through one allowlisted tool".
  - README.md:105 points "Tools and the permission policy enforced in code" at policy.py. That module checks only the proposed action's target and payload, at revision and execution (policy.py:24–77).
  - Bypasses: server/app.py:241 (the Lab calls `ingest_session` and `run_checks` directly) and eval/final.py:279–281 (the held-out workflow does the same). server/app.py:174–176 exposes `POST /api/sessions/{id}/checks` outside any budget.
- **Why it matters:** The brief requires showing where the loop's decisions and its enforced tool permissions live. A reader who checks the code will find that the map's rows 1 and 5 describe mechanisms that do not exist. That weakens both the agentic-system criterion (40 points) and the control criterion (30 points).
- **Recommended correction:** Correct action-surface-map rows 1 and 5 to say what exists. The loop's three steps are hard-coded, so their permission is structural rather than a runtime allowlist. There is no memory lookup in the loop. Cross-client isolation holds through `get_observations(client_id)` and `payload_problem`'s `client_id` check. State in README and plan that the loop's only runtime decision is the transient retry, and that policy.py is the executor's action policy. Note that the Lab and the held-out workflow call `run_checks` without the loop. If a real loop decision or tool allowlist is wanted, it is new work, not a documentation fix.
- **Confidence:** high

### R2-03: Aditya's own success criterion about Day 2 memory has no implementation, test or evidence, and it is not reported as unmet.
- **Severity:** medium
- **Rubric area:** Working agentic system (memory or state); Evaluation (honest limits); packet integrity (brief → evidence)
- **Finding:** The brief quotes Aditya: "Day 2 must retrieve an exact Day 1 observation without the client repeating it." Nothing in the code, the tests, the claim-to-evidence graph or the "what did not run" lists addresses this. One document also claims Day 1/Day 2 scenarios that do not exist.
- **Evidence:**
  - packet/brief.md:53 (Aditya, worksheet B2).
  - packet/data-boundary.md:11: "There is no separate Day 1 / Day 2 fixture file".
  - ARCHITECTURE.md:73: "`GET /scenarios` | fixture list: Peg Day 1 and Day 2, the three-case check-in, the forced omission". server/scenarios.py:32–53 defines only `three-cases`, `raw-tumble`, `quiet` and `overflow`.
  - packet/evidence.md:12–26: no claim row for cross-day retrieval. README.md:347–365 does not list it under "Not run".
- **Why it matters:** Chapter 15 says "The brief's success criterion maps to evidence". An owner's success condition that silently disappears is a broken link in the evidence chain.
- **Recommended correction:** Add an evidence-graph row and a README "Not run / not built" entry saying that Day 2 retrieval of a Day 1 observation was not implemented or demonstrated. Alternatively, cite an existing test if one covers it; none was found. Fix ARCHITECTURE.md:73 to list the real scenarios.
- **Confidence:** high

### R2-04: The audit note does not contain the controlled failure, although the pre-mortem links to it for that outcome.
- **Severity:** medium
- **Rubric area:** Controlled failure and the audit; packet integrity ("A link between documents is a claim")
- **Finding:** packet/pre-mortem.md:6 says "Outcome of PM-1: [audit note](../../../packet/audit-note.md)". The audit note has no PM-1 outcome and no casebook entry for the controlled failure. Its only PM-1 mention is the October replay row. The transfer reflection does not cite the controlled recovery either.
- **Evidence:**
  - packet/pre-mortem.md:6.
  - packet/audit-note.md 9.3 (:48–59): failed cases only. The single PM-1 reference is the October row (:58). Nothing cites `lab-f986b77f` or runs/demo/…/EVIDENCE.md.
  - packet/transfer-reflection.md: links at :7–8, and Memo A cites only C7 (:44). There is no link to the demonstration or the stranger-run recovery.
  - Chapter 15: "The premortem predicts a failure demonstrated in the audit note … The transfer reflection cites the controlled recovery." It also asks for an eight-item casebook entry.
- **Why it matters:** The 20-point criterion pairs the controlled failure with the audit note. The evidence exists (EVIDENCE.md, V-11, V-16) but is not where the packet says it is.
- **Recommended correction:** Add a controlled-failure casebook entry to audit-note.md covering Chapter 15's eight items. Draw it from EVIDENCE.md: prediction P-01/E2, the input, the summary-only outcome, the raw-path outcome, the gap, the containment and recovery events, and the remaining uncertainty. Cite it from transfer-reflection.md.
- **Confidence:** high

### R2-05: The pre-mortem predictions PM-2 to PM-9 have no recorded outcomes, two of the checks Aditya specified were never run, and PM-10 has no prediction.
- **Severity:** medium
- **Rubric area:** Controlled failure and the audit (predicted first); Evaluation
- **Finding:** Aditya wrote one-line predictions with a named check for PM-2 to PM-9. No document records any outcome. The meaning-drift check (PM-5) and the transcript-injection check (PM-6) appear never to have been run.
- **Evidence:**
  - packet/pre-mortem.md:43–50. For example, PM-5: "Compare the daughter statement by hand"; PM-6: "I expect a tool request embedded in a transcript to have no authority. Check the denial trace and resulting state."
  - grep for `PM-[2-9]` across all .md files matches only packet/pre-mortem.md.
  - No test in tests/ concerns transcript injection: grep for "inject" and "instruction" found nothing relevant. The "daughter" strings in tests are destination-filter cases (tests/claude/test_c05_action_policy.py:16–35), not meaning drift.
  - packet/pre-mortem.md:52: "Aditya has not yet given a prediction for it" (PM-10).
  - Some outcomes exist implicitly but are not linked back: PM-2 → evidence C5; PM-3 → P-03; PM-7 → test_c08; PM-8 → CH-3/CH-5 in audit-note:57; PM-9 → leakage 0/0.
- **Why it matters:** Chapter 15 says to record predictions and "never edit" them. The learning is in the gap between prediction and outcome, and here the gap goes unrecorded for eight predictions.
- **Recommended correction:** Add a PM-2 to PM-9 outcome table to the audit note. For each prediction, give "held / not held / not tested", with links where evidence exists. Say plainly that PM-5's hand comparison and PM-6's injection check were not performed, or perform them and record the results. Record PM-10 as "no prediction made".
- **Confidence:** high

### R2-06: The data-boundary table contradicts Aditya's own classifications and leaves out the stranger-run and Google Drive data.
- **Severity:** medium
- **Rubric area:** Control (data boundary); Privacy and boundaries
- **Finding:** Aditya's quoted classification decisions (B5) are not reflected in the table rows, and one label falls outside the brief's five. Third-party data committed with the stranger run, and model and bundle files distributed through Google Drive, have no row and no retention or deletion rule.
- **Evidence:**
  - packet/data-boundary.md:50 (B5): "D12 is personal because the recording includes my voice … D7 is synthetic for disposable simulated runs and internal where it contains my decisions … D6 weights are internal".
  - The table says otherwise:
    - D12 at :22: "synthetic content, Aditya's voice".
    - D7 at :17: "synthetic".
    - D6 at :16: "synthetic-derived". That is not one of the five labels the file itself claims to use at :4.
  - runs/stranger-run/2026-12-19/*.png show a third party's name, computer name, user path (`/Users/kshitij/…`), browser profile and bookmarks (screenshots 01, 03, 07; SOURCES.md:59).
  - README.md:28–33 names a Google Drive folder holding the model archive and `DayThread-d5ebf11c.bundle`.
  - None of these has a data-boundary row. Consent appears only as one undated sentence: CONTRIBUTIONS.md:79, "Kshitij provided consent for including his stranger-run evidence".
- **Why it matters:** The brief asks for every source "labeled … by the real policy", with retention and deletion, and asks the author to "say whose [data] … how they consented". The table is the control document graders check for this.
- **Recommended correction:**
  - Reconcile D6, D7 and D12 with B5, or record Aditya's reason for differing.
  - Add rows for the stranger-run screenshots (classed as personal: the tester's identifying details), the observations report, and the Drive folder (archive, checksum, bundle), each with access, retention and deletion.
  - Record the date and scope of Kshitij's consent.
- **Confidence:** high

### R2-07: FRICTIONAL.md is written entirely by Claude, in a first-person voice that can be read as Aditya's.
- **Severity:** medium
- **Rubric area:** Frictional (25): "honest accounts of what you tried … what you accepted, modified, or rejected from Claude"; attribution
- **Finding:** Every one of the 20 entries is labelled as Claude's observation, or as Claude's write-up with Aditya's decisions quoted. None is written by Aditya. The template's "What I did (my response)" and "I tried / expected" are filled with Claude's actions, so "I" means Claude.
- **Evidence:**
  - FRICTIONAL.md:5–6 defines the two kinds of account.
  - The "Account:" lines at :28, 46, 64, 82, 100, 118, 136, 154, 172, 190, 208, 230, 248, 266, 288, 308, 341, 377, 406 and 435 are all Claude's observation, or Claude's with quoted decisions.
  - Entry at :433, "What happened": "**My own recheck failed twice before passing.**" The speaker here is Claude.
  - FRICTIONAL.md:28: "Aditya has not reviewed this entry yet."
- **Why it matters:** The log is labelled honestly, so this is not misattribution. But the graded log is meant to be the student's account, and the first-person template invites a reader to take Claude's "I" as Aditya's. The criterion for accepting, modifying or rejecting Claude's work is answered only through quotations.
- **Recommended correction:** Aditya adds dated entries in his own words for the parts that were his: the held-out generation session, his label review, the training launch, his demonstration, his D-01/D-02 reasoning, and arranging the stranger run. Relabel Claude's response fields, for example "What Claude did", so that "I" is unambiguous.
- **Confidence:** medium. Labelling makes the authorship discoverable; whether graders accept this structure is their call.

### R2-08: In the controlled failure, the "independent check" uses the same model and rules as the path that fails, and the damage is a fixed string.
- **Severity:** medium
- **Rubric area:** Controlled failure ("caught by an independent check")
- **Finding:** The summary-only path and the raw-sentence path both score with the same fine-tuned checker and the same rules. The damaged summary is a hard-coded constant. The independence is of the input text, not of the checking mechanism. A checker fault would affect both paths. The packet says "independent" without that qualification.
- **Evidence:**
  - daythread/api.py:577–587: `summary_only_concerns` calls `self._score_rows(fake, self.checker)` and `rules.route`, the same machinery as `run_checks`.
  - server/scenarios.py:24: `SUMMARY_DAMAGED = "I had porridge this morning."`. server/app.py:229–247 runs both paths.
  - packet/brief.md:49: "caught by a check independent of the summary".
  - packet/evidence.md:20 (C7): "the raw-sentence check catches it independently".
  - Chapter 15: "Use different failure routes … Two Claude prompts sharing the same context are not automatically independent."
- **Why it matters:** The demonstration shows that keeping the raw record and checking it directly recovers what a summary dropped. That is useful. It does not show a separate mechanism catching an error the first mechanism made, and the wording could be read as claiming that.
- **Recommended correction:** Narrow the wording in brief, evidence C7, README and artifact. For example: "independent of the summary text; the same checker scores both, so a checker fault is not caught by this design." Note that the summary damage is a fixed, constructed omission.
- **Confidence:** high

### R2-09: The brief's "at least five deliberate failure cases" are never named as such.
- **Severity:** low
- **Rubric area:** Evaluation
- **Finding:** Suitable cases exist: the five challenge sentences CH-1 to CH-5 (two positives, three negatives) and the 20 held-out negatives. No document says which cases are the deliberate failure set, and their results are scattered.
- **Evidence:**
  - README.md:300–303 says only "five known challenge sentences".
  - Results appear in packet/evidence.md:56 ("fine-tuned wrong on CH-3 and CH-5") and audit-note.md:57.
  - grep for "deliberate" or "failure case" in all .md files finds nothing relevant.
- **Why it matters:** A grader checking this requirement has to infer it.
- **Recommended correction:** Add a short README/evidence section, "Deliberate failure cases", that lists CH-1 to CH-5 (and, if intended, the held-out negative case types), with each model-only and workflow result.
- **Confidence:** high

### R2-10: Aditya's note in STRANGER-RUN.md claims more than the run shows, and two of its provenance cells are not supported.
- **Severity:** low
- **Rubric area:** The demo and the stranger run; honesty rule
- **Finding:** The note says the run "established that the application can be easily setup on a new system". The same document says otherwise: an agent did the install on a warm cache, three README gaps could have stopped a person, and the corrected README was never rerun by a stranger. One source cell also cites a screenshot that cannot show what it is cited for.
- **Evidence:**
  - STRANGER-RUN.md:237 (the note), against :27–29 ("Not an uncached install"), :201–204 ("A person following the README by hand could have been stopped by items 1, 2 and 4"), :221 and :225–227.
  - STRANGER-RUN.md:44 cites screenshot 01 as the source for "Kshitij wrote the prompt". Screenshot 01 shows only the prompt's first two lines; it cannot show who wrote them.
  - STRANGER-RUN.md:42–43 give their source as "—"; these are Aditya's statements of 2026-12-20.
- **Why it matters:** The brief says "No invented … results" and "Past tense only for what you … can show". The rest of the document is careful, which makes the note stand out.
- **Recommended correction:** Aditya rewords the note within what the evidence shows. For example: "On a second Mac with a warm cache, an agent completed the install and tests, and Kshitij completed the controlled failure and recovery by hand; a by-hand clean install remains untested." Source rows 42–44 as "Aditya, 2026-12-20". Keep screenshot 01 as evidence that the prompt existed, not of who wrote it.
- **Confidence:** high

### R2-11: Attribution placement and wording in CONTRIBUTIONS.md.
- **Severity:** low
- **Rubric area:** Driver's seat; SOURCES/CONTRIBUTIONS attribution
- **Finding:** A first-person statement by Aditya sits inside the list headed "2026-12-19, Claude, on that request:" (the stranger-run work). It repeats his 2026-12-16 account I2, so it reads as dated 12-19 and as one of Claude's items. Separately, Aditya says he "selected" the development FPR cap, which the record shows Claude proposed and he approved.
- **Evidence:**
  - CONTRIBUTIONS.md:71–76; line 75: "I accepted the proposed packet structure … I rejected recording expired approvals …". Compare I2 at :84.
  - CONTRIBUTIONS.md:17: "selected the 15% development false-positive cap". packet/gates.md:72: "Claude proposed an optional cap, `--max-dev-fpr 0.15` … Aditya … 'I approve the development FPR cap of 0.15'".
  - Both passages are Aditya's text (commit 128beca9's message says so).
- **Why it matters:** The driver's seat requires telling Claude's contributions from Aditya's at a glance.
- **Recommended correction:** Move line 75 out of the Claude list into Aditya's account, with its date, or delete it as a duplicate of I2. Reword line 17 to "approved and launched with the 15% cap that Claude proposed".
- **Confidence:** high

### R2-12: Status statements that are now stale.
- **Severity:** low
- **Rubric area:** Packet integrity
- **Finding:** Several statements predate later changes.
- **Evidence:**
  - audit-note.md:43–44: T-01 "open: the field is Aditya's" and T-02 "P-02 … mark pending". CONTRIBUTIONS.md:87 is now filled in, and PREDICTIONS.md:60–61 records P-02's mark.
  - FRICTIONAL-RESPONSES.md:21–22: the same two items.
  - SOURCES.md:17: "their marks for P-01 and P-03" (P-02 is also marked).
  - gates.md:4: "his tests are written (commit pending)". They were committed as c70c8019.
  - CONTRIBUTIONS.md:76: "Aditya's note in STRANGER-RUN.md is left to him". The note exists at STRANGER-RUN.md:237.
  - STRANGER-RUN.md:6: gaps "marked **Aditya to state**"; none remain.
  - web/src/views/Overview.tsx:55: the missing-checker banner says "until Aditya's training run produces the model". A grader who has not yet installed the archive sees this; the fix is to install the archive.
  - ARCHITECTURE.md:73: see R2-03.
- **Why it matters:** Each one is minor, but together they make the packet look unsynchronised, and the banner points a stranger to the wrong fix.
- **Recommended correction:** Update each item. Change the banner text to name option A (install the archive) and **Reload checker**.
- **Confidence:** high

### R2-13: Small README and artifact inconsistencies.
- **Severity:** low
- **Rubric area:** Runs from a fresh clone; README that survives a stranger
- **Evidence:**
  - Archive size: "332 MB" (README.md:28) versus "another 317 MB" (README.md:153; packet/artifact.md:24) versus "328 MB" (FRICTIONAL-RESPONSES.md:27). These mix MB and MiB for 332,062,720 bytes.
  - README.md:307–313 lists `eval.final dry-run` under "Development data are reproduced deterministically by". README.md:227 and VERIFICATION V-13 say that command stops in any clone because the private practice set is absent.
  - The same block runs `data.generate` and `eval.score`. These rewrite files that are frozen or committed as evidence (data/*.jsonl are listed in eval/FREEZE.json), while README.md:72 tells agents not to change frozen files.
  - packet/artifact.md:25–26 says the base model is downloaded for "`eval.final`"; README.md:227 narrows this to `eval.final dry-run`.
- **Why it matters:** These are the parts a stranger or agent would hit, and they contradict nearby text.
- **Recommended correction:** Use one unit, for example "332 MB (317 MiB)". Mark the dry-run line as "will stop without the private practice set". Warn that the regeneration commands overwrite committed files, and that `git diff` should be empty afterwards. Align the artifact wording.
- **Confidence:** high

### R2-14: README and LICENSE describe the license scope differently.
- **Severity:** low
- **Rubric area:** SOURCES / third-party licenses
- **Finding:** README says "MIT for Aditya's original code only". LICENSE applies MIT to the folder's "Python files", which it says "Claude assisted in writing". SOURCES attributes nearly all the Python to Claude. The TypeScript dashboard is covered by neither. The copied shadcn/ui component files (MIT) have no accompanying license notice; LICENSE is the only license file tracked.
- **Evidence:** README.md:391; LICENSE:3–5; SOURCES.md:68 and :71; `git ls-tree` at 128beca9 shows LICENSE as the only license or notice file.
- **Why it matters:** The brief requires third-party licenses to be stated. Copying MIT-licensed code normally requires keeping its notice.
- **Recommended correction:** Make README and LICENSE state the same scope, including the dashboard source. Add the shadcn/ui MIT notice, for example in `web/src/components/ui/` or a THIRD-PARTY notice file.
- **Confidence:** medium

## Known pending items
These are not findings; the owner expects them to be outstanding at this stage.
- The demo recording, with its link, filename and SHA-256 (README.md:16; data-boundary D12).
- Aditya's sign-off (audit-note 9.6); his Memo B and ship / narrow / defer / stop decision (transfer-reflection 10.4); his 10.1 and 10.2 reflections.
- The Gap Account "Aditya" column (audit-note 9.5); genuine / false-positive judgments for T-01 to T-03 and for these R2 findings (audit-note 9.2).
- The R3 final Frictional self-audit; the audit-note R2 row, which still reads "not run yet" (:35).
- Pushing branch `aditya-r/final-project` and naming the commit in Canvas.

## Things checked and found sound
- **Commit order of the gate and protocol:**
  - The predictions (6de72f37, 2026-12-16 21:09) came before any data or model.
  - The acceptance tests (c70c8019, 2026-12-17 19:08) came before the implementation (82769f49, 2026-12-18 14:09) and are unchanged since.
  - The seal (134a6429) came before the training data (c5cccec8).
  - eval/final.py first appears in the freeze commit c1149c92. attempt.json records head 8c9f4291, `tracked_changes: []`, seal MATCH and 40 rows.
- **Held-out numbers agree** across README.md:316–335, packet/evidence.md:64–77, eval/results/final/REPORT.md, PREDICTIONS P-02 and the post-hoc file:
  - fine-tuned 18/3/17/2, F2 90/101; keyword 50/98; workflow 16/2/18/4;
  - HO-006/HO-034 scores 0.011402 and 0.000311; HO-013/HO-025 at 0.9999 and 0.9998, unroutable; HO-028/HO-038 false alerts; HO-033 rescued by a rule.
  - "No rule suppressed a true concern" matches `corrected_counts`. The frozen "incorrect_suppression" label is disclosed and corrected only in the separate post-hoc file (audit-note 9.4; V-12).
- **Development and challenge numbers** match runs/eval/dev/*.json (159/24/136/1, F2 0.966; keyword 0.601; untrained 0.833) and runs/eval/challenges/finetuned.json (CH-3 and CH-5 are the false positives).
- **Gate and executor code** match gates §5.2 and INTERFACE:
  - `decide` checks in the documented order and refuses `approval_expired` at or after the deadline (api.py:612–677).
  - `snapshot_request_consumed` and `display_not_fresh` behave as documented after a defer or a material change; a material revision creates a new proposal and supersedes the old one (:701–760).
  - `execute` independently re-checks supersession, the decision, raw integrity, the policy, the digest and expiry, and writes a receipt with `simulated: true, delivered: false` (:775–827).
  - Caveat: the "separate executor" is a separate method in the same class and process, not a separate module.
- **Action policy:** exactly one action type and one target, an exact payload schema, and filters for destinations and phone numbers (policy.py).
- **Network boundary:**
  - No HTTP client in daythread/, server/ or scripts/; uvicorn binds 127.0.0.1 (server/__main__.py:10).
  - The built dashboard contains no external fetch URLs, only library error-documentation strings.
  - The checker loads from the local model directory. V-17 tested offline with an empty Hugging Face home.
  - The remaining limit is disclosed (evidence C11; Gap Account).
- **No demo-sentence leakage into training:** "tumble" and "kettle" are excluded (data/exclusions.py:34) and appear in 0 rows of train.jsonl and dev.jsonl.
- **Controlled-failure record:** EVIDENCE.md agrees with server-log-api-lines.txt, including the 409 on the second decision, and with V-11.
- **Stranger-run evidence:**
  - Screenshots 01, 03 and 07 match INDEX.md and the STRANGER-RUN.md tables (events 1–14, times, both digests, the refusals `superseded_proposal`, `no_decision` and `already_executed`, and `rcpt-0001`).
  - Claude Code's role is disclosed accurately and matches the observations report.
  - The 13:18:16 EST diagnostic block is correctly described as pre-installation (screenshot 03).
  - The seven README observations match README and artifact at d5ebf11c ("Hugging Face downloads it once, about 330 MB"; the Install section began with `./start.sh`; "About 2 GB").
- **Test counts:** 19/67/28/8 are consistent across README, evidence, V-13, V-17 and the stranger run. The six skips without a model are disclosed (README.md:296; V-13).
- **Labelling of AI-written tests:** tests/claude is labelled AI-authored and not independent (tests/claude/README.md). The three Claude-written methods in the acceptance tests are disclosed (gates.md:24–26).
- **Validator note:** README.md:372 says 32 tracked .ts/.tsx/.js files under web/; `git ls-tree` confirms 32.

## Comparison with the 9.1 predictions
Read after the findings above were finalised; no finding was changed.
- **A-P1 (expected genuine): the reproducibility claim, because six model tests skip without the weights.** No finding matches; the prediction missed. I treated the skip behaviour as disclosed and sound (README.md:296; V-13; evidence C3). R2-13 bears loosely on reproducibility for a different reason: README lists a dry-run command that stops in any clone, and regeneration commands that overwrite frozen files.
- **A-P2 (expected genuine): "nothing leaves the machine" was assessed by code reading, not traffic monitoring.** No finding matches; the prediction missed. I checked the claim (no HTTP client, loopback bind, no external URLs in the built bundle, V-17 offline run) and listed it as sound. Its limit is already disclosed in evidence.md C11 and the Gap Account. R2-06 is related only in that it concerns data leaving the machine by a different route: Drive distribution and committed screenshots of a third party.
- **A-P3 (expected false positive): the reviewer would blame the two extra workflow misses on suppression rules.** That did not happen. I read REPORT.md and heldout_posthoc.json and found the packet's routing explanation correct (listed under "sound"). The misattribution this prediction anticipated did not occur.
- **None of the three predictions** aimed at the most severe findings here: dates contradicting the commit history (R2-01), and loop and tool claims stronger than the code (R2-02).
