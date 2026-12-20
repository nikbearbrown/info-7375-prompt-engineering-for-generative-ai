# Controlled failure: approved evidence changed after I approved it (premortem row 8)

*Written by Akshit Verma on 2026-12-20. Claude Code added the headings, the questions in italics and the facts marked [Claude Code] (2026-12-20), taken from the commands' output and the commit log. Every answer is mine.*

---

## 1. What I predicted, before triggering it

*In your own words: what failure did you choose, what did you predict would happen, and why does this failure matter for Jack?*



[Claude Code] The prediction is in [packet/06-premortem.md](../packet/06-premortem.md#the-controlled-failure), committed in 442053a on 2026-12-19 at 22:17 ET, before the live run and before the failure was triggered.

## 2. The company I chose, and the change from my plan

*Why this company? The plan said a development company. Why did you use a held-out one, and does that weaken the experiment or the evaluation?*



[Claude Code] Facts:
- A read-only scan of the 2,683 postings on approved boards in live-3 found only two companies with a posting that would qualify except for the sponsorship rule, and with R or H: Extend and Peloton. Both are held-out companies; no development company met the plan's criteria.
- My held-out labels were committed (f22950b) before the scan.
- Extend: 3 recent H-1B filings on its card; H entry "Data Scientist, Advanced Analytics"; the posting "Data Scientist, Revenue & Risk Analytics" was excluded only by the sentence "Extend does not provide immigration-related sponsorship for this role."
- Without that sentence the posting would qualify, and with R the verdict would become APPLY-TAILOR instead of SKIP.

## 3. How I triggered it

*What exactly did you change, and what did you make sure not to do?*



[Claude Code] Facts:
- File: `out/runs/live-3/raw/greenhouse/extend/jobs.body`, SHA-256 before the edit `74b27ed80ac858477cab5626b9ce879c3801a8eb5dbecfa8c0f873dabf2546ec`, the same as in the run manifest.
- Edit: the sentence above deleted with Replace All (2 occurrences in the file), saved, not committed.
- Command: `python -m sponsorscout verdict --run live-3 --heldout`, 2026-12-20 at 14:12:50 UTC.

## 4. What happened, compared with my prediction

*Did each part of the prediction happen? Was anything different, even slightly?*



[Claude Code] Output:
- Approvals after the edit (`out/checks/cf-2-approvals-after-edit.txt`):
  `INVALID approve EXTEND INC | https://boards.greenhouse.io/extend | the evidence changed after the decision: SHA-256 now d26c6b82724e56c0…, decided on 75cead73cdcc46f7…`
  `84 board(s): 83 valid, 1 invalid, 0 pending`
- Stage 3: `stage 3 stop: evidence-mismatch`
- Run log: `{"t": "2026-12-20T14:12:50+00:00", "stage": "verdict", "kind": "stop", "reason": "evidence-mismatch", "detail": "raw/greenhouse/extend/jobs.body: SHA-256 changed"}`
- State log: the same stop, in `out/state/run_logs.jsonl`.
- `verdicts.json` and `cards/` did not exist afterwards (`Test-Path` gave False, False). No LLM or Form D file was written.

## 5. The independent checks that caught it

*Which checks caught it, and why can a bug in the verdict rules, the posting parser or the LLM not hide this failure?*



[Claude Code] The checks: the run-manifest SHA-256 check at the start of stage 3 (`sponsorscout/stages.py`, `stage_verdict`, before any verdict is built), and the G1 binding (`sponsorscout/gates.py`, `valid_decisions`), which recomputes the board's evidence SHA-256 from the saved files.

## 6. Recovery

*How did you recover, and what would you have done if the file had changed for a real reason, such as a re-fetch?*



[Claude Code] Facts:
- `git checkout -- out/runs/live-3/raw/greenhouse/extend/jobs.body`
- SHA-256 afterwards: `74b27ed80ac858477cab5626b9ce879c3801a8eb5dbecfa8c0f873dabf2546ec`, matching the manifest again.
- Approvals afterwards (`out/checks/cf-3-approvals-after-restore.txt`): `84 board(s): 84 valid, 0 invalid, 0 pending`, identical to the snapshot before the edit (`cf-1-approvals-before.txt`).
- The stop lines and the three snapshots were committed in e52dcf0.

## 7. My review before the run continued

*For each item in your premortem checklist, did it hold? Fill in the last column in your own words.*

| Checklist item (premortem) | Result [Claude Code] | My check |
|---|---|---|
| The prediction against what happened | Stop reason, file named and what was written all as predicted (section 4) | |
| No partial output | No `verdicts.json`, no `cards/` | |
| The run log | Exactly one stage-3 stop, evidence-mismatch, naming the file; the same line in `out/state/run_logs.jsonl` | |
| Every other approval | 84 of 84 valid after the restore | |
| The working tree | `git status`: only `run_log.jsonl` and `out/state/run_logs.jsonl` changed (the stop lines) | |
| The outcome after the rerun | Extend: SKIP, rule 3; never APPLY-TAILOR | |
| Replay of the completed run | `replay live-3: done (153 verdicts recomputed)` | |

## 8. The rerun

*What did the completed stage 3 show, and is there anything in it you'd question?*



[Claude Code] Facts: stage 3 rerun stopped with done at 14:18:39 UTC (17 LLM second opinions, 163 SEC requests; budget 1,478/1,500 requests). Committed in 8321b64.

## 9. What I learned

*What did this failure show you about SponsorScout that a passing test didn't? What would you change, and what does it not prove?*


