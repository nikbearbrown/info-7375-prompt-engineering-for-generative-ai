# Grading pass 2: a fresh Claude Code subagent acting as a strict TA

Run on 2026-12-13, returned at 20:34:27 UTC, after the audit, my judgment of it, the revoke test and all ten packet pages, before the sign-off line and before the final commit. It was asked to grade this folder against the brief and the TA's earlier remarks, read only. It shares a model with the Claude Code that built this, and its scores are estimates, not the TA's grade.

The text below is its report as returned; only bold marks were removed.

---

JS5 strict TA pass (read-only; nothing edited)

What I ran: 260 tests pass. One test prints a stray "PAUSED" line to stdout, which does no harm. check_claims.py: 22 of 22, exit 0. All 9 proposal files hash to their own names. Relative links: 0 broken, and the 7 f7b22a6 targets exist. No em dashes or bold in her documents (only in out/ posting text and review/).

I spot-checked these against the records and they match: 158 files; 462/11/451 (97.6%); 8 shortlisted, 7 reviewed, 2 approved; 68.2, 34.6, 49.1 and 49.8 s; 16 of 20 (9/13, 7/7); 222+38 tests; release times 19:30:45, :46, :59, 19:33:27, 19:34:02, 19:36:29, 20:14:50, 20:17:10; Dec 7 Spotify list of 110 includes ced2c220; stage-1 expiry 2026-11-27T20:41:44Z; Spotify sha 84dbde236f7b1eb0. One mismatch, item 11 below.

(1) Scores
- Gate 12/14. Fingerprint, expiry, refuse/defer/escalate and skip rate are all shown. But the gate code ran (Dec 12, 18:17Z) before APPROVAL.md was committed (Dec 13), and scope is not enforced.
- Register 9/10. Complete, but several stops are rules she follows, not code. The never-list was narrowed after the runs (disclosed).
- Controlled failure 10/12. Not blind, and the predicted posting was swapped. The recover code was written 15 s before use and not reviewed.
- Graph, packet, audit note 10/12. The audit prediction has no artifact locations or reasons. Overclaims remain (items 2, 3, 6).
- Decision 5/6. It does not address her own pre-set Stop criterion.
- Sign-off 5/6. Three "Checked/How/Cleared by" lines overstate.
- Implementation: 51/60.
- Frictional 8.5/10. Dec 12 entries are not marked as written later. Thin record of anything rejected from Claude.
- GitHub: 0 now (not posted), 9–10 once posted as in item 1.
- Quartile: 16/20.
- Total: 75.5 now, about 85 after the push, about 89 with the fixes below.

(2) Deductions, ranked by points at risk
1. (10) Not posted. Branch is pavithra-p/js5-gate-register-run, 6 commits ahead of origin/main, 81 entries uncommitted.
   - Modified files to commit: APPROVAL, FRICTIONAL, PLAN, REGISTER; agent5/__main__.py, proposal.py, review.py; evidence/js5/dev-drill-rehearsal.txt; tests/test_js5_gate.py, test_js5_parts.py.
   - Untracked to add: CLAIMS, FAILURE, README, SIGNOFF, SOURCES; approvals/, claims/, drills/, out/, packet/, proposals/; audit/claude-audit-2026-12-13.md; the evidence/js5 new files and 2 PNGs; evidence/raw/20261213T181649Z-*; independent/check_claims.py; memory/drill-s1/, memory/drill-s2/, memory/state.json, v6, v7; all three runs/20261213T* folders.
   - Then push to main, put the hash in Canvas, and build the zip with git archive from that hash. README:109 ("in the final commit") is only true if the agent5 files are included. Caches are ignored; no secrets or real résumé found.
2. (1.5) "committed before any code" cannot be shown (audit finding 11 was not applied). It appears at README.md:22, packet/plan.md:7, packet/pre-mortem.md:7, FAILURE.md:9, FRICTIONAL.md:9, SIGNOFF.md:40, SOURCES.md:32. Replace with: "committed alone (9b1993f6, 18:05Z Dec 12), 11 minutes before the first agent5 run (evidence/js5/dev-recheck-day2-postings.json, 18:17:01Z); git cannot show drafting order."
3. (1) The Claude-drafted expected results are credited as hers: SIGNOFF.md:49 and SOURCES.md:34 (audit finding 6 flagged this). Change to "confirmed by me in two replies ('All OK, take suggestions'; 'Yes, fix all 3'), evalset/check-sheet.md", and move the SOURCES line out of "What I made".
4. (1–2) APPROVAL written after the gate code. At APPROVAL.md:5, cite the mitigating record: plan v1.0 "The gate, in short" (review/PLAN-v1.0-as-reviewed.md:55) was reviewed at 17:54–17:55Z, before the first gate run.
5. (1) Decision vs her own criteria. packet/transfer-reflection.md:11 quotes Ship and Narrow but skips PLAN.md:354, "Stop: an approval can be bypassed", which audit finding 1 arguably meets. She should add, in her own words: why this is Narrow and not Stop, who can revisit the decision, and what would change it.
6. (1) SIGNOFF.md:17 still says "inside its scope", which audit finding 3 refutes. Change to "for the fingerprinted proposal; scope hashes recorded, not recomputed".
7. (1) No deliberate disagreement of her own. The R11 flip (check-sheet.md:52) was Claude's suggestion. Add a FRICTIONAL entry in her words overruling her JS3 "yes", citing decision d-bd94ed3e8b5d (where she refused ramp 4859cd5e) and cases.json R11.
8. (1) audit/prediction.md:7-10 has no artifact locations or reasons. It cannot be fixed honestly; keep the admission at audit-note.md:7.
9. (1) Frictional:
   - FRICTIONAL.md:15-19: Dec 12 entries were first committed Dec 13 (afc0c93a). Label them retrospective.
   - FRICTIONAL.md:30: name the three tests and mark the grading pass "no saved report".
   - FRICTIONAL.md:52: add a next step.
10. (1) The unreviewed recover code is disclosed; nothing to fix.
11. (0.5) Count mismatch: packet/gates.md:20 and SIGNOFF.md:78 say "two false rejects", but evalset/results.md:36 lists only R12. Change to "one false reject (R12), one missed escalation (R13)".
12. (0.5) packet/audit-note.md:56: add the GitHub URL at a8629ce1, and link FAILURE.md in section 7 (Chapter 15 wants the casebook in the audit note).
13. (0.5) README.md:41: also cite tests/test_policy.py:41 (the agent's own fetcher). The cited test only covers the independent checker.
14. (0.5) README: add one line crediting Claude Code for all code, tests and drafts.
15. (0.5) README "What ran": say out/shortlist-20261213T193140Z-drill-s2-b1.md is from REPLAY data; its header does not say so.
16. (0.25 each):
    - REGISTER.md:34 lists approvals/pauses.jsonl, which does not exist.
    - packet/brief.md:9: make the plain-text path a link.
    - SOURCES does not cite the AI-policy film.
    - No licence or style guide stated (Chapter 15).
    - The drill-s2 batch 2 proposal (e4c18b7e) was never reviewed and is not mentioned.

(3) Lines that make signing unsupported by the record
- SIGNOFF.md:17 ("inside its scope")
- SIGNOFF.md:40 ("committed before any code")
- SIGNOFF.md:49 (expected results "cleared by me")

Fix these three and the rest of the sign-off is supported. Not checked lists 8 real items. C07 is narrowed and C21 marked unsupported, both correctly. The "Signed or withheld" line must be in her own words.
