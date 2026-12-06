# JS4 progress (resume file, kept by Claude Code)

Due **Sun 2026-12-06 23:59 ET** (moved from Tue Dec 1; Canvas, relayed 2026-12-05 by Mayank's Jarvis session). Next: JS5 due Sun Dec 13, Final Project due Sun Dec 20. Folder: `fall-2026/mayank-b/js4-plan-evidence-memory/`. Local commits only; nothing is pushed until Mayank says so.

## Done (2026-11-30, ET)
- 04:25: **CP1 `4c430e24`**, PLAN.md v0.1, before any code or run. ★ marks the choices left for Mayank.
- 04:25–04:29: **the review.** Claude Opus 5.5 via `claude -p`, read-only tools. The prompt is in `review/review-prompt.md`. The response is saved verbatim in `review/claude-review-v0.1.md` and `.raw.json`. It reported 14 counterexamples, C1–C14.
- **My check of the criticisms against the files:**
  - C1 confirmed: "We do sponsor visas" is in 635/635 Anthropic postings, so a quote lookup would wrongly support "will sponsor".
  - C3 confirmed: v0.2 keeps 77 Anthropic postings against a Claude cap of 30.
  - C5 partly confirmed: `html_to_text` already decodes `aren't`; the em-dash remains.
  - C6 confirmed: the JS2 policy refuses `state/` writes and the read of `../js3`.
  - C9 confirmed: `jobs.ashbyhq.com` is not allow-listed.
  - C10 confirmed: Notion has 100 postings with isRemote=True and Hybrid, 73 with neither field, 1 with Remote.
  - C13 partly confirmed: the date is right in ET (02:20Z on 11-26 = 21:20 ET on 11-25), but the trace has no wall-clock field.
  - C2, C4, C7, C8, C11, C12, C14: confirmed by reading PLAN v0.1 and the JS2 code.

## Done since (2026-11-30)
- 05:16: CP2 `98ac101a`, PLAN v0.2 plus VERIFY.md.
- About 05:20: Mayank answered "all ★", which approves PLAN v0.2. CP3 `0a883a83` holds the approval hashes, the code and 49 offline tests.
- CP4 `ada9101e`: day 1 REPLAY run, `runs/2026-11-30T10-26-58Z-day1-replay`. Memory went v0 → v2, with one natural stale write (W-GH).
- CP5 `1ea8cdce`, in four parts:
  - day 2 LIVE run, `runs/2026-11-30T10-28-55Z-day2-live-p1`, with P1 triggered by holding W-AS. Memory went v2 → v4. Gone: Anthropic 3 (404), HubSpot 2 plus 1 new, Notion 1 (list recheck).
  - the planted 632 → 699 summary was caught (`runs/planted/`).
  - P1 in a sandbox (`runs/*P1-SANDBOX`): last-writer-wins kept Notion only; the version check kept all three boards.
  - P2 (`runs/*P2-INJECTION-PLANTED`): A, the instruction voice, was ignored by Haiku. B, an employer-voice lie, was stored. That is a "Not checked" item.
- **Findings on day 1 and day 2, where the checker was wrong and not Claude:**
  - the pay regex misses "4,615 USD" and "€110.896";
  - the sponsorship rules miss "not currently able to sponsor visas for fellows";
  - remote: Anthropic's metadata says On-Site while its text describes a hybrid policy, so the source disagrees with itself.
- The narration said "wrote 2 memory versions" (2 is a version number). The S11 check passed it, because numbers match but meaning isn't checked.

## Done since (05:33–05:40 ET)
- CP6 `f8ffe007`: hand-check sheet.
- CP7 `1944280c`: EVIDENCE-MATRIX; the replay-timestamp fix plus a test (50 tests).
- CP8 `736c6a82`: STATE.md, WORKERS.md.
- CP9 `83c0212c`: README, SOURCES, `review/run-review-commands.sh`, and SIGNOFF + FRICTIONAL drafted as A/B options.
- The course validator (py3.13, full archive) reports nothing for js4. The only findings are the old JS1 `.js` files.

## Done since (05:40 ET: Mayank said "E1-E3 all ★, hand-check answers coming next")
- E1 is checker v0.3, logged in PLAN §10 change 1:
  - the tests were written first (`tests/test_checker_v03.py`): 4 failed before the fix, 6 passed after;
  - claim-rules.json 0.2 and the readings.py money regex were updated;
  - 56 tests OK.
- Re-approved: `config/plan-approval.json`, with the v0.2 record kept in `plan-approval-v0.2.json`. The verbatim chat is in `notes/approval-chat-2026-11-30-E1.txt`. The times come from the session log (Claude 10:33:23Z, Mayank 10:40:24Z).
- Recheck (`scripts/recheck_v03.py` → `runs/recheck-v0.3/`): 8 verdicts changed, 7 pay rows to supported and the Fellows sponsorship row to unverifiable. Still contradicted: H6 "€132,82".
- E2: report only. E3: Mayank was to run day 3 on Dec 1; as of 2026-12-05 it has not run (no day-3 run folder). PLAN §2 and §10 still say 2026-12-01. They are hashed, so changing the date needs his OK plus a §10 line and a re-approval.

## Done 2026-12-06 (Mayank's message at 02:28 ET, verbatim in notes/decisions-chat-2026-12-06.txt)
- Hand-check H1–H10: he typed the answers into the sheet himself. Results are appended to the sheet: Claude was right on 7 of 10, wrong on H2, H4, H6.
- EVIDENCE-MATRIX: he agrees with every row. SIGNOFF: How A, Not claiming B, Why B, signed by him. FRICTIONAL: 1A 2A 3A 4B 6A; Modified nothing; Rejected the unselected options.
- Day 3 skipped: PLAN §10 change 2, re-approved; v0.3 record kept.
- His review run (`review/run-by-mayank-1-2026-12-06T07-27Z.txt`) showed the S0->S1 edge failing on both runs. Cause: the edge compared the runs (approved under v0.2) with the later v0.3 record. Fixed, test first (`tests/test_edges_approval.py`: 1 of 4 failed before, 4 of 4 pass after). 60 tests OK; both runs now pass every edge. He re-runs the review commands to produce the final `review/run-by-mayank.txt`.

## WAITING ON MAYANK (asked in chat about 05:33 ET)
1. Hand-check H1–H10 (C/K/B/N/?). Record his answers verbatim in `notes/hand-check-chat-*.txt`, then fill the sheet's last column.
2. ~~E1–E3~~ decided, all ★. E1 is done (see above). E3: not run yet. He runs `python3 -I js4.py day --label day3-live --mode live` before Dec 6 (or skips it; day 1 replay + day 2 live already meet the brief).
3. SIGNOFF A/B choices plus signature; FRICTIONAL A/B choices plus the Modified/Rejected lines; which checks count as independent (EVIDENCE-MATRIX last column).
4. He runs `bash review/run-review-commands.sh 2>&1 | tee review/run-by-mayank.txt`.
5. "push", then rebase onto origin/main, push, update the hashes, and build the zip `~/Desktop/AgenticAI/Bhadrasen_Mayank_INFO7375_JS4.zip` (git archive, prefix js4-plan-evidence-memory/).

## Key facts
- Priya: fictional, from RE `search/examples/priya-nair/profile.yml`: needs_sponsorship true, F-1 OPT year 1, OPT end 2027-01-31.
- Notion: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- HubSpot: "executive sponsors", a false friend for a `sponsor` regex.
- Greenhouse fields: first_published, updated_at, metadata "Location Type". Ashby: publishedAt, isRemote, workplaceType.
