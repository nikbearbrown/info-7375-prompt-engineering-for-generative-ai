# Grading pass 1: a fresh Claude Code subagent acting as a strict TA

Run on 2026-12-13, returned at 19:55:36 UTC, on the folder as it stood after the eight first packet pages, README and SOURCES were written, before my audit prediction. Its findings led to PLAN.md amendment A5, claims C17 to C21 and the fixes listed in FRICTIONAL.md. It was asked to grade this folder against the brief and the TA's earlier remarks, read only. It shares a model with the Claude Code that built this, and its scores are estimates, not the TA's grade.

The text below is its report as returned; only bold marks were removed.

---

JS5 TA pre-grade (read only; I ran only unittest, check_claims and git)

Verified OK: 257 tests pass. check_claims.py reports 16 of 16 and exits 0. About 20 numbers match the records (158, 462/451/11, 97.6%, 8 to 7 to 2/5, 16/20, 9/13, 7/7, 110, sha 84dbde…, expiry 2026-11-27T20:41:44Z, all release and decision times, v5 to v7). Expected lines were committed before their runs: PREDICTIONS at Dec 12 18:05:36Z, before L1 at Dec 13 18:16:49Z; cases at 19:00:52Z, before eval at 19:00:55Z; amendment A1 at 18:10:26Z, before the drill at 19:31:22Z. Her documents have no em dashes and no bold. The only broken link is packet/brief.md:13 to transfer-reflection.md, which is pending.

1. Scores (as it stands / with pending done and fixes)
- Gate 14: 11.5 / 12.5. Strong fingerprint and STALE pair, but the attention budget was broken and not reported, and APPROVAL-before-gate cannot be shown.
- Register 10: 8 / 9. The never-list is contradicted, section references are wrong, and the pause test covers only release.
- Controlled failure 12: 10 / 11. Predicted and caught, but the recovery tool was written during the drill and "closed" is overclaimed.
- Graph, packet, audit 12: 6 / 10. No audit note yet, and no claim is marked unsupported.
- Decision and transfer 6: 0 / 5.
- Sign-off 6: 0 / 5.5.
- Frictional 10: 5.5 / 8.5. The log stops before the live run.
- GitHub 10: 0 / 10. Nothing is pushed.
- Quartile 20: about 10 now / 15-17.
- Total: about 51 now, 85-89 after.

2. Deductions, ranked by points at risk
1. GitHub (10). The branch has no remote. README, packet/, CLAIMS, FAILURE, SOURCES, proposals/, approvals/, out/, drills/ and 45 raw files are untracked. agent5/__main__.py, proposal.py, review.py and tests/test_js5_parts.py are modified and uncommitted, so README:82 `recover` does not exist in the posted code. Fix: commit all of it (with her OK), push per PLAN P12, build the zip with git archive, put the hash in Canvas.
2. Frictional (2.5). FRICTIONAL.md ends at line 20, before L1. It has no entry for the terminal fix, the reviews, P7b, the drill, the recovery, the empty Spotify board, the C1 Ashby-text bug or removing C15. SOURCES.md:25 cites a "FRICTIONAL.md, 2026-12-13" entry that does not exist. Lines 16-17 have no test, file or commit. Line 16 should cite test_wrong_version_check_then_use_race. Line 17 should cite evidence/js5/dev-recheck-day2-postings.json. Add an outcome line: Expected said smaller, and the shortlist went 8 to 7 to 2.
3. Code changed during the supervised run, not disclosed (2). review.py was edited at 19:21:53Z, after the commit and before her reviews. `recover` and `without` were added at 19:33:47Z, 20 s after the BLOCKED release and 15 s before they were used, and their test came at about 19:44Z. Also, the eval at 19:00:55Z Dec 12 ran on agent5 code that was only committed Dec 13. README.md:94 ("5 seconds after the code commit") and FAILURE.md:21 ("ran unchanged") imply committed code ran. Fix: state all of this in FAILURE section 7, in README What ran, and in the C13 residual gap ("none known" at CLAIMS.md:21).
4. Attention budget broken and not reported (2). PREDICTIONS.md:33 and APPROVAL.md:121 set about 3 minutes per posting. decisions.jsonl shows 68.2 s for 4 postings and 34.6 s for 3 (about 17 s and 12 s each). All 5 refusals have note "". Fix: report it in packet/gates.md and in the C06 residual gap (CLAIMS.md:14). Add a reason per refusal, labelled as written afterwards.
5. "Closed" is overclaimed (1.5). ced2c220 was in the Dec 7 list (110 postings). On L1 the list was [] and all 20 Spotify lookups answered 404. So a closed job cannot be told apart from Spotify leaving Lever. FAILURE.md:19 ("closed long ago") is false. FAILURE.md:40 hides that the list was empty, which contradicts spotify-empty-board.md:10. Fix: narrow C12, FAILURE.md:19 and :40, and FRICTIONAL.md:17, and add this to FAILURE section 8.
6. No "unsupported" rows (1.5), though the brief requires them. Claims with no record:
   - spotify-empty-board.md:8 (curl at 19:38:26Z);
   - FAILURE.md:52 ("out/ held the same two files before and after"; check_claims only reads releases.jsonl);
   - PLAN.md:460 and FRICTIONAL.md:20 ("25 of 40"; that Claude response is not saved);
   - SOURCES.md:25 (the refused first review);
   - FRICTIONAL.md:25 ("I approved every commit").
   Fix: save the record, or add a row marked unsupported.
7. APPROVAL before gate (1). APPROVAL.md:3,5, REGISTER.md:3,7 and packet/plan.md:5 claim "before any gate code". The first commit is 4b7fc119 (Dec 13 18:10Z), and dev-drill-rehearsal.txt shows propose and triage running Dec 12 18:18Z. Fix: restate what git shows, or cite a transcript timestamp.
8. No explicit with/without pair (1). FAILURE section 4 only asserts. The pair exists: runs/20261213T193140Z-drill-s2/report.json:141 shortlists ced2c220 without the gate, against releases.jsonl BLOCKED with it. Put them side by side. Also point README at the out-of-scope tests: P05/P06 and test_a_host_off_the_allow_list_is_never_fetched.
9. Never-list contradicted (0.75). REGISTER.md:76 says Claude never writes into approvals/. SOURCES.md:23 says Claude ran every release, which writes releases.jsonl, used/ and checks/. Fix: narrow the rule to decisions.jsonl and revocations.
10. Wrong versions (0.5). APPROVAL.md:167-172 promises 5 that "make a test fail". There are only 3 test_wrong_version_* tests, and they compute the wrong logic inline. Fix: add the expiry-from-proposal-time and approver-kind versions, or narrow the text.
11. R11 disagreement written by Claude (0.5). check-sheet.md:46-53; her reply was "Yes, fix all 3". Fix: one line in her words on why her JS3 yes was wrong. Also cite her pre-registered refusal at APPROVAL.md:101, committed 18:10Z and carried out at 19:29:03Z.
12. Small items (about 1 total):
   - REGISTER.md:5, :20, :29, :120 point to the wrong sections (5 should be 7; 8 should be 9).
   - REGISTER.md:66 says a test covers pause for run and release; only release is tested (test_js5_gate.py:172).
   - APPROVAL.md:115 promises the office-rule effect on L1; it was never reported.
   - PLAN.md:473 refers to a link-check script that does not exist.
   - README.md:12 says "Everything else runs offline", but release is a LIVE FETCH.
   - README What ran leaves out the Dec 12 18:17:01Z live recheck, the 18:18Z rehearsal and the 19:38Z curl.
   - dev-drill-rehearsal.txt:1 says ~19:00Z; its own output says 18:18:53Z.
   - evalset/results.md:49, 50, 59, 60 show reasons cut off mid-word.
   - The TTY class never closes its handles (ResourceWarning).

3. Pending items: what each must contain
- audit-note: commit three predicted findings (file locations, reasons, at least one "won't be found") BEFORE the reviewer runs, so the commit time precedes the review time. Then a fresh reviewer with date, commit reviewed, prompt, and raw findings pasted. For each finding: genuine or false positive with evidence, and revise, defend or acknowledge. Score each prediction matched, partly or missed. Gap Account: one unsettled issue, what evidence would help, who is accountable, observed miss versus inherent limit (who typed the approvals, closed versus moved board, Rohan's preferences, same-model blind spot). The upstream guidance adapted, with URL and date (ch15:97). Tested and not tested. Link to SIGNOFF.
- transfer-reflection, in her own words: the decision, applying PLAN.md section 14. Open privacy items in REGISTER section 9 and Ashby list-only rule out Ship, so Narrow or Defer. One task to delegate, one capability to practice, one decision retained, each tied to a record. Who can revisit the decision, and what would change it.
- SIGNOFF.md, in the brief's template:
  - Checked: named tests (test_my_test_1-5, check_claims, MANUAL-01-04).
  - How: say Claude wrote the unittest code from her five lines.
  - Cleared by: per decision id; escalation b614563f still open.
  - Not checked: at least 3 (Ashby liveness, closed versus moved board, pay at release, 17 s reviews, recover untested at use).
  - Not claiming: list it.
  - Withheld or signed, with name and date.
- MANUAL-01 to 04: date and time, exact command, pasted output. 01: shasum on the 4 approved proposals. 02: URL, title and location seen, and that it is later than release. 03: ls out/ (3 files, none from f01fb6f1) checked against out_sha256. 04: recount 16/20, 9/13, 7/7, 14/20.
- Learned / Still open: her words, each tied to a record. Open items: Ashby list-only, the Spotify board, escalation b614563f, terms of use, the trust assumption.
