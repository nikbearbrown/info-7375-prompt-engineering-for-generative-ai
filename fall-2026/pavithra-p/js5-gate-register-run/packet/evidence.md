# evidence

Pavithra Prasad · INFO 7375 · JS5 · packet written 2026-12-13

What ran, in order, with its label. Times UTC.

- 2026-12-12 19:00:55, the evaluation set (filter and triage only, no network): evalset/results.md.
- 2026-12-13 18:16:49, L1, LIVE FETCH, SEEDED MEMORY: run 20261213T181649Z, the JS4 agent unchanged after the pause check (memory v5 seeded from JS4, v7 after).
- 19:29 and 19:30, my two reviews at my own terminal; 19:30:45 and 19:30:46, both releases with the independent live check.
- 19:30:59, P7b (PLANTED changed copy) and a second release of batch 1.
- 19:31:22, drill stage 1 (REPLAY); 19:31:40 to 19:36:29, drill stage 2 (TRIGGERED ON PURPOSE), the blocked release, the recovery: [FAILURE.md](../FAILURE.md).
- 20:14:50, after the audit, I revoked the unused drill approval in my Terminal; 20:17:10, releasing the drill batch again was refused.
- 22:11:05, my Expected for L2 committed alone (PREDICTIONS.md section 6, d5c4a66e); 22:11:16, L2, LIVE FETCH, run 20261213T221116Z (memory v7 to v9).
- 22:32:31 and 22:35:44, my two L2 reviews at my own terminal; 22:35:59, batch 1 released after the scope recheck and the independent check; 22:36:00, batch 2 refused, nothing approved ([evidence/js5/l2-release.md](../evidence/js5/l2-release.md)).

Each claim the final report makes, by id. Every row is in [CLAIMS.md](../CLAIMS.md) with its record and residual gap, and `python3 -I independent/check_claims.py` recomputes each from the records (28 of 28 check out, including C15 removed and six unsupported):

- C01 The JS4 agent ran unchanged: 158 copied files match JS4 byte for byte (MANIFEST.sha256).
- C02 The evaluation set's expected results were committed before it ran (33030649 at 19:00:52, run at 19:00:55).
- C03 The agent matched 16 of 20 evaluation cases: 9 of 13 real, 7 of 7 planted. It skipped 9 of the 20 (45%), under the brief's half.
- C04 (narrowed) On L1 the filter kept 11 of 462 listed postings before the cap; the 11 is from the agent's own trace.
- C05 Triage held back 1 of 8 shortlisted postings for the candidate (travel) and offered 7 for review.
- C06 Of the 7 L1 postings I reviewed, I approved 2 and refused 5.
- C07 (narrowed) Every decision was entered at /dev/tty by a person listed with the right to approve; this cannot prove a person typed it.
- C08 Both approved L1 postings were open at release: the posting URL and a fresh board list agreed.
- C09 A PLANTED changed copy of an approved batch was refused as STALE, naming the changed field.
- C10 An approval works once: releasing the same batch again was refused.
- C11 Drill stage 1 was EXPIRED before any review.
- C12 In drill stage 2 the Spotify posting, no longer on its board, reached a batch with C1 supported, I approved it on purpose, and release was BLOCKED with nothing written. Whether the job closed or Spotify left Lever, the records cannot tell (FAILURE.md section 5).
- C13 The recovery released only the open posting after my fresh review and a new check.
- C14 The drill did not touch the live memory files.
- C22 After I revoked the unused drill approval (20:14:50), releasing the drill batch again was refused before any live check, and its release record names no output file (20:17:10).
- C16 On L1 Spotify's board answered 200 with an empty list, and no step warned about it ([evidence/js5/spotify-empty-board.md](../evidence/js5/spotify-empty-board.md)).
- C24 L2 started 11 seconds after my L2 Expected was committed alone, and brought back the same 7 postings in the same two batches as L1.
- C25 On L2 I approved 1 of 7 and refused 6, with 432.1 and 135.4 seconds on screen (about 81 seconds a posting, still under my budget).
- C26 (narrowed) L2's one approved posting was released only after the scope recheck found no change and the independent check found it open on both routes; batch 2, with nothing approved, was refused.
- C27 The exact gate code L2 ran is kept in evidence/js5/l2-code/: all 12 files hash to the values recorded just before L2.
- C28 (narrowed) After L2, four gate fixes (PLAN.md A8) pass five offline tests; no run or release used them.

C15 was removed: plan v1.0 said an independent check confirms each posting is open, which no record supports for Ashby (CLAIMS.md, "The removed orphan").

Claims I state with no saved record behind them, marked unsupported where they are stated: C17 (out/ unchanged by the blocked release), C18 (a curl that found Spotify's board still empty), C19 (25 of 40 review points fully in v1.1), C20 (my first review refused by the terminal), C21 (I approved every commit), C23 (the race test failing once before its fix).

What changed during the run, after the code commit: the terminal fix and the recover command (PLAN.md amendment A5).

Tests: 267 pass (`python3 -m unittest discover -s tests`), the 222 inherited from JS4 and 45 new, 5 of them for the fixes made after L2 (PLAN.md A8, C28).

Changed after the audit (PLAN.md A6): release rechecks the scope hashes. L2's release was its first live use and found no change (C26); none of the nine earlier proposals shows a change either (evidence/js5/scope-recheck-2026-12-13.txt). Revoke, pause and unpause need my name at a terminal; no recorded revoke or pause has used that yet. Changed after L2 (PLAN.md A8): the country check on Ashby and Lever, required scope hashes, a last look for pause, revocation, expiry and a changed file after the live check, and one proposal snapshot; tested offline only (C28), and the code L2 ran is kept (C27). The JS4 evidence matrix: [Tool evidence matrix and the checks that ran](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/f7b22a6/fall-2026/pavithra-p/js4-plan-evidence-memory/EVIDENCE.md).
