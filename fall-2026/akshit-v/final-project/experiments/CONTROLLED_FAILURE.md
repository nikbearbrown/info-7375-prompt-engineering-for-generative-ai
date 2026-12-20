# Controlled failure: approved evidence changed after I approved it (premortem row 8)

*Claude Code wrote the headings, the questions in italics and the "Facts" section at the end (2026-12-20), taken from
the commit log, the run files and the terminal output I pasted. Every answer under a heading is mine.*

Written by Akshit Verma on 2026-12-20.

## 1. What I predicted

*In your own words, what did you predict would happen, and which checks would catch it? When was the prediction
committed, and was that before you triggered the failure? (The plan is in [packet/06-premortem.md](../packet/06-premortem.md#the-controlled-failure).)*

## 2. Which company I used, and why

*Your plan said "on the development set". Why did you use Extend, a held-out company, instead? Why does Extend make
the failure matter, i.e. what verdict would it get if the edit went unnoticed? Does using a held-out company affect
the held-out evaluation? (Think about when the labels were committed and what was restored.)*

## 3. How I triggered it

*What exactly did you change, in which file, and what did you not commit? What did you record before the edit?*

## 4. What happened

*What did stage 3 print and stop with? Which file did it name? What was written and what wasn't? What did the
approvals command show? For each one, say whether it matched your prediction.*

## 5. The independent checks that caught it

*Which two checks caught the edit? Why can't a bug in the verdict rules, the posting parser or the LLM hide this
failure?*

## 6. How I recovered

*What steps did you take, and what shows the file and the approvals are back to their approved state?*

## 7. What I reviewed before the run continued

*Fill in each result from what you saw. If anything differed from your prediction, say what.*

| Review item (from my premortem) | Result |
|---|---|
| The prediction against what happened | |
| No partial output from the failed stage 3 | |
| The run log has exactly one stop for the failed stage 3, naming the file, and the same line is in `out/state/run_logs.jsonl` | |
| Every other approval is still valid | |
| The working tree: the edited file restored, nothing else changed | |
| The outcome after the rerun: SKIP (or MANUAL-CHECK if the LLM disagreed), never APPLY-TAILOR; replay gives done | |

## 8. What this does not show

*What kind of failure would these checks not catch? For example: an edit made before stage 1 saved and hashed the
file, a board that changed on the live site after the fetch, or a wrong verdict computed from unchanged evidence.
What would catch those, if anything?*

## 9. What I'd do differently

*Anything about the plan, the choice of company or the recovery you would change next time?*

---

## Facts (Claude Code, from the commit log, run files and pasted terminal output)

**Timeline (commit times are U.S. Eastern):**

| When | What | Where |
|---|---|---|
| 2026-12-19 22:17 | Premortem with the prediction committed | commit `442053a` |
| 2026-12-20 09:06 | Held-out labels committed, SHA-256 `21bdc5f5…2f03` | commit `f22950b` |
| 2026-12-20 14:12:50 UTC (09:12 ET) | Stage 3 run on the edited file stops | `out/runs/live-3/run_log.jsonl` |
| 2026-12-20 09:14 | Stop lines and the three approvals snapshots committed after recovery | commit `e52dcf0` |
| 2026-12-20 14:18:39 UTC (09:18 ET) | Stage 3 rerun stops with `done` | `out/runs/live-3/run_log.jsonl` |
| 2026-12-20 09:19 | Completed run committed; replay: done (153 verdicts recomputed) | commit `8321b64` |

**Choosing the company:** a read-only check of the 2,683 postings on approved boards in live-3, run before stage 3 and
after the labels were committed, found 3 postings that would qualify except for a "does not sponsor" sentence. Only 2
companies had every such posting excluded and also R or H, and both are held-out: EXTEND INC (5 recent H-1B rows; H:
"Data Scientist, Advanced Analytics") and PELOTON INTERACTIVE INC. The third posting was at SOCURE INC (dev), which also
has a qualifying posting, so removing its sentence would not change its verdict.

**The edit:** in `out/runs/live-3/raw/greenhouse/extend/jobs.body`, the sentence "Extend does not provide
immigration-related sponsorship for this role." was deleted with Replace All (2 occurrences) and the file saved. It
was not committed.

**Before the edit:**
- File SHA-256 `74b27ed80ac858477cab5626b9ce879c3801a8eb5dbecfa8c0f873dabf2546ec`, the same as the run manifest entry.
- Approvals: `84 board(s): 84 valid, 0 invalid, 0 pending` ([out/checks/cf-1-approvals-before.txt](../out/checks/cf-1-approvals-before.txt)).

**After the edit:**
- Approvals: `INVALID approve EXTEND INC | https://boards.greenhouse.io/extend | the evidence changed after the decision: SHA-256 now d26c6b82724e56c0…, decided on 75cead73cdcc46f7…` and `84 board(s): 83 valid, 1 invalid, 0 pending` ([cf-2](../out/checks/cf-2-approvals-after-edit.txt)). These two hashes are the G1 evidence SHA-256, built from the board's saved files, not the file hash itself. The file shows `ΓÇª` for "…" because PowerShell read Python's output in the console code page.
- `python -m sponsorscout verdict --run live-3 --heldout` printed `stage 3 stop: evidence-mismatch`.
- Run log: `{"t": "2026-12-20T14:12:50+00:00", "stage": "verdict", "kind": "stop", "reason": "evidence-mismatch", "detail": "raw/greenhouse/extend/jobs.body: SHA-256 changed"}`
- State log: `{"run_id": "live-3", "stage": "verdict", "reason": "evidence-mismatch", "detail": "raw/greenhouse/extend/jobs.body: SHA-256 changed", "at": "2026-12-20T14:12:50+00:00"}`
- `Test-Path out\runs\live-3\verdicts.json`: False. `Test-Path out\runs\live-3\cards`: False. No `llm/second_opinion/` or `formd/` folder existed until the rerun.
- In the code, stage 3 checks G0 and then the run manifest before it reads the labels, calls the LLM or builds a verdict ([sponsorscout/stages.py](../sponsorscout/stages.py), `stage_verdict`).

**Recovery:**
- `git checkout -- out/runs/live-3/raw/greenhouse/extend/jobs.body`
- File SHA-256 back to `74b27ed8…46ec`.
- Approvals: `84 board(s): 84 valid, 0 invalid, 0 pending` ([cf-3](../out/checks/cf-3-approvals-after-restore.txt)); identical to cf-1 line for line.
- `git status --short`: only `out/runs/live-3/run_log.jsonl` and `out/state/run_logs.jsonl` modified (one stop line each), plus untracked files that existed before.

**After the rerun:**
- Stage 3: `done`. 17 LLM second opinions, 0 disagreements; 163 SEC requests; budget 1,478/1,500 requests, 26/120 LLM calls.
- EXTEND INC: **SKIP**, rule 3. PELOTON INTERACTIVE INC: SKIP, rule 3.
- `python -m sponsorscout replay --run live-3`: `replay live-3: done (153 verdicts recomputed)`.

**Tests that cover the same mechanism:** TC-40 and TC-41 (named in premortem row 8), and the mutation "manifest check
removed" in `scripts/mutation_check.py`, which `test_TC58_an_edit_that_changes_no_verdict_is_still_caught` catches.
