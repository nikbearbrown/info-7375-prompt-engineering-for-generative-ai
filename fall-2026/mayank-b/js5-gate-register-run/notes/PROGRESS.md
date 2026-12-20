# JS5 progress (resume file, kept by Claude Code)

Due **Sun 2026-12-13 23:59 ET**. Folder `fall-2026/mayank-b/js5-gate-register-run/`. Local commits only (JS5-CPn); nothing is pushed until Mayank says so. Python stdlib only (AGENTS.md).

## Done 2026-12-10 (ET)
- 03:30 Local clone fast-forwarded to origin/main 49f73f96.
- Chapter requirements → `notes/CHAPTER-REQUIREMENTS.md` (subagent extract; line numbers approximate).
- JS1–JS4 survey (subagent): JS4 has no shortlist file. Its de facto shortlist is the keep rows in `../js4-plan-evidence-memory/runs/2026-11-30T10-28-55Z-day2-live-p1/W-GH/records.jsonl` (77 Anthropic keeps out of 945). No per-posting content hash exists yet. Live command: `python3 -I js4.py day --label X --mode live`; allow-list in `src/js4/policy.py`.
- Register facts: 0 email addresses in 1,118 saved day-2 records (person names not scanned).
- 03:45 Question sheet → `notes/JS5-QUESTIONS.md` (G1–G9, R1–R5, F1, A1).

- ~04:00 Mayank: `all★`; then Rule 3 "Need Engineer/Scientist" + "Accept all 5" fill-ins (notes/answers-chat-2026-12-10.txt).
- **CP1 58b2c9e4**: APPROVAL.md, REGISTER.md, eval/EVAL_SET.json, notes/F1-PREDICTION.md (locked before code).
- **CP2 15753338**: gate + rules + fresh check + eval runner; 33 offline tests (`python3 -I -m unittest discover -s tests -t .`); `scripts/wrong_versions.py` catches WV1-3. Known gap: textnorm turns 'H-1B' into 'h - 1b' (JS4 inherited; 0 postings affected) -> expectedFailure test.
- **CP3 ea471901**: F1 stale proposal P-20261210T092014Z-replay (REPLAYED Nov 30; 945 eval, 881 skip, 1 escalate (export control), 63 keep -> 10 + 53 queued; fingerprint a2082777892b…). Eval LIVE 09:20Z: 9/10 as locked (K2 failed as predicted), gate 11/11.
  Findings: rule 5 never fired on real data; Notion 'New York, New York' fails JS4 location rule; JS5 rules skip only 13/77 of JS4 keeps; false keeps in queue ('People Research Scientist, Recruiting', 'Recruiting Analytics Data Engineer'); 4613568008 updated 2026-12-01 (after the replay data).

- CP4 0be3c184 (his F1 decision) → F1 execute REFUSED (63/63 changed; 9 dead; 10 approved = timestamp-only) → CP5 828b1880 (H-1B + overlap fix, city names, 'updated' dropped; tests first; 40 OK) → CP6 c1004fc1 (his recovery approval 10:03:33Z) → CP7 5ceb2bf4 (WRITTEN; second use REFUSED) → CP7b cfe2ff31 (consumed marker tracked).
- CP8 **d043da90** = frozen review candidate: CLAIMS.md (12 claims, recompute.txt), packet/ (10 docs), README, SOURCES, SIGNOFF/FRICTIONAL drafts; 158 links + anchors OK.
- CP9: review/review-prompt.md + review/run-review.sh (clean archive copy, option files removed, guards).

## WAITING ON MAYANK
1. Pick 3 audit predictions from notes/AUDIT-PREDICTION-OPTIONS.md (+ genuine/FP expectation) → record verbatim in notes/audit-predictions-mayank.md, commit, THEN `bash review/run-review.sh d043da90`.
2. Optional browser check of https://job-boards.greenhouse.io/anthropic/jobs/5161402008 (CLAIMS row 2, evidence E11).
3. After the review: he judges each finding (genuine/FP, Revise/Defend/Acknowledge); then D/T/F/S from notes/DECISION-OPTIONS.md; then Gap Account; then push OK → rebase, push, zip ~/Desktop/AgenticAI/Bhadrasen_Mayank_INFO7375_JS5.zip, Canvas text.
