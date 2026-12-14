# TA-style review by a Claude subagent, 2026-12-13 (about 22:46Z)

A fresh Claude subagent (same model family as the author, so **not** an independent person) was started by Claude Code at Omkar's request ("do end to end testing … the TA should not find anything to deduct marks"). It was told to grade the folder read-only, against the assignment text and Omkar's earlier TA feedback, and was not shown Claude Code's own conclusions. Its report below is **condensed, not verbatim**: the per-item "Costs:" notes were dropped, item 7's bullet list and some sentences of (b) were shortened, and its side-effect paragraph moved into this header. The findings, figures and score table are as received. Each finding was then verified by Claude Code against the files before anything was changed; what was fixed, and what was left to Omkar, is in `evidence/TIMELINE.md` row 19 and `FRICTIONAL.md` Part 2 row 19.

Side effect it reported: its own offline `js5.gate check` wrote `gate-log/4aae4cb3bfe7fccc-2026-12-13T22-41-48Z-check.json`; that file was deleted because it is not part of the record.

---

**JS5 grading review: omkar-s/js5-gate-register-run (state at 17:41 ET, 2026-12-13)**

**What I checked and what passed**
- The four frozen hashes in TIMELINE match `shasum -a 256` (APPROVAL v0, CF Part A, Claude's audit predictions, Omkar's predictions).
- JS4 copies are byte-identical (`config/` differs only by the new `gate.json`).
- 45 tests OK.
- `claims check`: 14 supported. `packet check`: 84 links, 0 problems. `register check`: awaiting-acceptance, no issues.
- The evalset results recompute to 18/23 then 19/23, controls 5/5.
- `js5/gate.py:146` and `:164` say what they are cited for.

## (a) Fixable in Claude-authored files

1. **K8 arithmetic is wrong.** README "Final report", K8: "skipped 67.9%: 19 of 23". But 19/23 is 82.6%; 67.9% is 19 of 28. `claims.py:100` only compares against hard-coded constants, so the error passes the check. The review (R-4) and APPROVAL §9 repeat it. Fix: "67.9% of all 28 items; 19 of the 23 should-skip items (82.6%)".
2. **K2 counts postings that were never evaluated.** K2 says "900 of 905 it evaluated". `records.jsonl` (G 799 + AL 55) holds 854 postings; HubSpot's 51 (suspect board) were never filtered. Correct figure: 849 of 854 rejected. The rate is still 99.4% by coincidence.
3. **The orphan removal is asserted, not shown.** Both "removed" orphans are hard-coded in `claims.py`. No draft, commit or frozen file shows they ever existed. Also, `claims check` never scans the README "Final report" for sentences missing from its table, so a new orphan would pass.
4. **The §2 audit-prediction hash cannot be verified.** TIMELINE row 16 gives `8a32d644…`. No span of the current `packet/audit-note.md` §2 reproduces it, and the hashing method is not stated.
5. **FRICTIONAL problems:** ":7" "Times are UTC, on 2026-12-12", but half the entries are dated 2026-12-13; the "Suggested prompts" template was left in; row 16 still says the `&amp;` bug is fixed "after his decision"; ":83" cites "row 19", which does not exist.
6. **SOURCES contradictions.** It says "one session on 2026-12-12" and that Claude "ran every run… listed in README 'What ran'", but README now lists Omkar's runs on 12-13. Omkar's own line says he used Claude Code to "run the read-only `js5.review`", which contradicts README and evidence.md ("run by Omkar"). Who ran `omkar_scenarios.py` is also contradictory: the PREDICTIONS header says Claude runs the cases, while the sign-off and evidence.md say Omkar did.
7. **Smaller stale or contradictory lines:** `packet/data-boundary.md:27` "all role inboxes" contradicts the correction below it; `register/register.json` `_comment` says every `accepted_by` is EMPTY; `purpose` says 7 boards, there are 8; REGISTER §1 and `register.json` say retention was "lowered by Omkar", but TIMELINE row 17 says Claude applied it; `CONTROLLED-FAILURE.md:89` still ends "DEFERRED: awaiting Omkar's decision"; README keeps the obsolete "should say DEFERRED (exit 11) with A1" instruction.
8. **The CF "recovery" started before the failure.** Part D says recovery step (a) was the day-5 run at 09:57:52Z, but the plant was triggered at 09:58:36Z. Separately, TIMELINE rows 4 and 5 give gate code and the live run the same timestamp, 09:57:52Z.

## (b) Only the student can resolve

1. **Nothing is committed or pushed.** GitHub 10 is currently 0.
2. **Earlier-feedback pattern: the rules came from Claude.** APPROVAL.md has no [Omkar] text. Its two "[Omkar] confirms or changes it" items (expiry §1, budget §6) were never done. Claude wrote all predictions in APPROVAL §3/§5, CF Part A and audit C-1–C-3, and designed the S1–S10 cases (and ran them once beforehand, FRICTIONAL row 17).
3. **Earlier-feedback pattern: approval came before his own checks.** He approved `4aae…` at 07:44Z; his gate predictions came at 20:30Z, his CF reproduction at 21:50Z, the review at 22:08Z. He should acknowledge this in FRICTIONAL and the sign-off.
4. **Earlier-feedback pattern: Claude triggered the defect.** Omkar's 21:50Z re-run is live-only and no longer isolates the failure (A3 and A4 also fire). He never re-ran the offline check that showed A4 fooled.
5. **The sign-off rests on unrecorded checks.** It cites "fact sheets" that are not a file anywhere, and "opened the 404 URL in my browser" with no record. He wrote no test of his own; Claude typed the register acceptances and ran `release`.
6. **The FRICTIONAL Omkar part is thin.** No entry on the review judgments, the Narrow decision, or the 2:44 AM approval he cites in the Gap Account.
7. **Approved items carry contradicted claims.** Defensible as a reading list, but Memo B "Narrow" made no change to `config`/code, so the narrowing exists only in prose.

## Estimated score now

| Component | Now | Max |
|---|---:|---:|
| Gate | 10 | 14 |
| Register | 8 | 10 |
| Controlled failure | 8.5 | 12 |
| Claim graph, packet, audit note | 9 | 12 |
| Decision and transfer | 5 | 6 |
| Sign-off | 4 | 6 |
| FRICTIONAL | 6 | 10 |
| GitHub posting | 0 | 10 |
| Relative quartile | ~13 | 20 |
| **Total** | **≈ 63.5** | **100** |
