# Commit hashes before and after the rebase (2026-12-06)

My JS4 commits were made locally and pushed only on my "push" (2026-12-06). Before the push they were rebased onto
`origin/main`, which had 157 newer commits from the class. A rebase keeps each commit's content and message and
gives it a new hash.

**Where the old hashes stay, and why:**
- `PLAN.md`: S0 hashes it, and editing it would need a new approval.
- `review/claude-review-v0.1.md`, `notes/approval-chat-*.txt`, `notes/decisions-chat-2026-12-06.txt`: verbatim records.
- `review/run-by-mayank*.txt`: my terminal output, with the HEAD at the time I ran it.

Every other document uses the new hashes. To check a pair yourself: `git log --format='%h %s'`, then match the subjects.

| Before (local) | After (pushed) | Subject |
|---|---|---|
| `a514b449` | `6d6fe230` | docs(js4): FRICTIONAL 6A fixed; Mayank's review re-run (all pass) |
| `f2c697c4` | `27fbeb02` | feat(js4): Mayank's hand-check, sign-off, FRICTIONAL and independence choices; day 3 skipp |
| `06ed2b5e` | `e34212d4` | docs(js4): deadline moved to Sun 2026-12-06; day 3 not yet run |
| `e1dbba5b` | `b5c410c1` | feat(js4): checker v0.3 (PLAN §10 change 1), re-approval, offline recheck of saved claims |
| `88a6477e` | `3a2ecf44` | JS4: progress notes (waiting on Mayank: hand-check, E1-E3, sign-off, FRICTIONAL) |
| `83c0212c` | `567cc07e` | JS4-CP9(mayank-b): README, SOURCES, review commands script; SIGNOFF and FRICTIONAL drafted |
| `736c6a82` | `b5e4e10a` | JS4-CP8(mayank-b): STATE.md (versions v0-v4, two stale-write rejections, two-day diff, fre |
| `1944280c` | `e10195eb` | JS4-CP7(mayank-b): EVIDENCE-MATRIX (every claim, its check, what it catches, why it fails  |
| `f8ffe007` | `77d52f77` | JS4-CP6(mayank-b): hand-check sheet (10 saved claims: 6 disagreement kinds + 4 agreements, |
| `1ea8cdce` | `ab5d1e86` | JS4-CP5(mayank-b): day 2 LIVE (2026-11-30) with P1 triggered on purpose (W-AS held; stale  |
| `ada9101e` | `1ccd7472` | JS4-CP4(mayank-b): day 1 = REPLAY of the JS3 2026-11-25 responses (SHA-checked), both watc |
| `0a883a83` | `82342ec8` | JS4-CP3(mayank-b): PLAN v0.2 approved by me in chat ('all ★', 2026-11-30 ~05:20 ET), hashe |
| `98ac101a` | `533f6eb7` | JS4-CP2(mayank-b): PLAN.md v0.2 drafted from the review (C1 sponsorship phrase rules, C2 r |
| `a5477e87` | `400030b8` | JS4-CP1b(mayank-b): independent review of PLAN v0.1 (Claude Opus 5.5, claude -p, read-only |
| `4c430e24` | `7ce4e806` | JS4-CP1(mayank-b): PLAN.md v0.1 drafted before any code or run (steps, DAG, edge evidence, |
