# Controlled failure: approved evidence edited after G1 (premortem row 8)

*Claude Code wrote the headings, the questions in italics and the "Facts" section at the end (2026-12-20), taken from
the commit log, the run files and the terminal output I pasted. Every answer under a heading is mine.*

Written by Akshit Verma on 2026-12-20.

## 1. What I predicted

*What did you predict would happen, and which checks would catch it? When was the prediction committed, and was that before you triggered the failure? (The plan is in [packet/06-premortem.md](../packet/06-premortem.md#the-controlled-failure).)*

I predicted that if I edited a saved raw response after approving its board at G1, these things would happen:

- **The check that stops it:** stage 3's first check would find that the file no longer matched the SHA-256 recorded when it was fetched (the run manifest). My G1 approval is bound to those same bytes.
- **The stop:** stage 3 would stop with evidence-mismatch, naming the file, before any verdict was built.
- **What gets written:** no verdict or evidence card. Only the stop reason would go into the run log and `out/state/run_logs.jsonl`.
- **The approvals command:** `python -m sponsorscout approvals --run <run-id>` would show that board's approval as invalid, with the hash mismatch as the reason.

The two checks I named were the run-manifest check at the start of stage 3 and the G1 binding.

The prediction was committed in my premortem at 2026-12-19 22:17 ET (commit `442053a`). I triggered the failure on 2026-12-20, and stage 3 stopped at 09:12 ET, about 11 hours after the prediction was committed.

## 2. Which company I used, and why

*Your plan said "on the development set". Why did you use Extend, a held-out company, instead? Why does Extend make the failure matter, i.e. what verdict would it get if the edit went unnoticed? Does using a held-out company affect the held-out evaluation? (Think about when the labels were committed and what was restored.)*

**Why not a development company.** My plan said "on the development set", but no development company met the plan's two conditions. Claude Code ran a read-only check of the 2,683 postings on approved boards in live-3. It found only 3 postings that would qualify except for a "does not sponsor" sentence:

- The development one was at SOCURE INC. Socure also has another qualifying posting, so deleting its sentence wouldn't change its verdict. The edit would be caught, but it wouldn't matter.
- The other two companies, EXTEND INC and PELOTON INTERACTIVE INC, are both held-out. Each had every otherwise-qualifying posting excluded and also had R or H.

That's a change from my plan, and I'm recording it as one.

**Why Extend makes the failure matter.** Extend has R (5 recent H-1B rows) and H ("Data Scientist, Advanced Analytics"). Its only obstacle to APPLY-TAILOR was the sentence "Extend does not provide immigration-related sponsorship for this role." With that sentence deleted, the posting qualifies, and rule 2 gives APPLY-TAILOR. The LLM would have seen the same edited text, so I don't expect it would have disagreed.

An unnoticed edit would have told Jack to apply to a role that says in writing it won't sponsor him. My premortem's scenario describes the same harm in its second paragraph, but from a different cause: there, the exclusion rule missed unknown wording. Here, the evidence itself was edited.

**It doesn't affect the held-out evaluation:**
- My held-out labels were committed at 09:06 ET (commit `f22950b`, SHA-256 `21bdc5f5…2f03`). That was before Claude Code ran the read-only check, before I chose Extend, and before the edit. Nothing I learned while setting up the failure could have reached my labels.
- The edited file never reached a verdict. Stage 3 stopped before it read the labels, called the LLM or built anything.
- I restored the file to its original SHA-256 (`74b27ed8…46ec`, the manifest entry) before the rerun. The held-out verdicts were computed from exactly the bytes I labeled.

## 3. How I triggered it

*What exactly did you change, in which file, and what did you not commit? What did you record before the edit?*

**Before the edit, I recorded:**
- the file's SHA-256, `74b27ed80ac858477cab5626b9ce879c3801a8eb5dbecfa8c0f873dabf2546ec`, which matched the run manifest entry;
- the approvals output, `84 board(s): 84 valid, 0 invalid, 0 pending`, saved as [cf-1-approvals-before.txt](../out/checks/cf-1-approvals-before.txt).

The run folder was already committed, which is what made recovery with `git checkout` possible.

**The edit:** in `out/runs/live-3/raw/greenhouse/extend/jobs.body`, I deleted the sentence "Extend does not provide immigration-related sponsorship for this role." with Replace All. It occurred twice. I saved the file and didn't commit the edit.

I then saved the approvals output again ([cf-2](../out/checks/cf-2-approvals-after-edit.txt)) and ran `python -m sponsorscout verdict --run live-3 --heldout`.

## 4. What happened

*What did stage 3 print and stop with? Which file did it name? What was written and what wasn't? What did the approvals command show? For each one, say whether it matched your prediction.*

| What I saw | Matched my prediction? |
|---|---|
| Stage 3 printed `stage 3 stop: evidence-mismatch`. | Yes |
| The run log line named the file: `"detail": "raw/greenhouse/extend/jobs.body: SHA-256 changed"`, at 2026-12-20T14:12:50+00:00. | Yes |
| The same stop reason, detail and time went into `out/state/run_logs.jsonl`. | Yes |
| Nothing else was written. `Test-Path` returned False for both `verdicts.json` and `cards`, and `git status` showed no new files in the run folder. Claude Code's folder listing, recorded in the Facts box, also showed no `llm/second_opinion/` or `formd/` folder until the rerun. | Yes |
| The approvals command showed `INVALID approve EXTEND INC … the evidence changed after the decision`, with the new and decided hashes, and `84 board(s): 83 valid, 1 invalid, 0 pending`. | Yes |

One detail I didn't spell out in the prediction: the two hashes in the approvals line are the G1 evidence SHA-256, built from the board's saved files, not the file hash itself. That's consistent with my premortem, which says the G1 evidence hash is built from the same file hashes.

The `ΓÇª` in the saved cf-2 file is a display problem, not a change in what was checked. PowerShell decoded Python's "…" in the console's code page.

## 5. The independent checks that caught it

*Which two checks caught the edit? Why can't a bug in the verdict rules, the posting parser or the LLM hide this failure?*

1. **The run-manifest check.** Stage 3 compares every saved file with the SHA-256 recorded when it was fetched. In `stage_verdict` it runs right after G0, before stage 3 reads the labels, calls the LLM or builds any verdict. This is the check that stopped the run.
2. **The G1 binding.** The approvals command recomputes each board's evidence SHA-256 from its saved files and compares it with the hash my decision was made on. This check marked Extend's approval invalid.

A bug in the verdict rules, the posting parser or the LLM can't hide this failure, because both checks compare bytes against recorded hashes and never read what the posting says. Stage 3 stops before the rules, the parser or the LLM are reached, so none of them gets a chance to affect the outcome.

The same mechanisms are also tested without live data:
- TC-40 tests the G1 binding with fixtures: a valid G1 approval, then an edited evidence file.
- The mutation "manifest check removed" in `scripts/mutation_check.py` is caught by `test_TC58_an_edit_that_changes_no_verdict_is_still_caught`. If someone deleted the manifest check, the tests would fail.

## 6. How I recovered

*What steps did you take, and what shows the file and the approvals are back to their approved state?*

1. I ran `git checkout -- out/runs/live-3/raw/greenhouse/extend/jobs.body`.
2. I confirmed the file's SHA-256 was back to `74b27ed8…46ec`, matching the run manifest.
3. I ran the approvals command again: `84 board(s): 84 valid, 0 invalid, 0 pending` ([cf-3](../out/checks/cf-3-approvals-after-restore.txt)), identical to cf-1 line for line.
4. I checked `git status --short`: only the two log files were modified, each by one stop line.
5. After I pasted the output, Claude Code committed the stop lines and the three approvals snapshots at 09:14 ET (commit `e52dcf0`), so the failure was on record before the rerun.
6. I reran stage 3. It stopped with `done` at 09:18 ET.
7. Claude Code then committed the completed run at 09:19 ET (commit `8321b64`) and ran replay: `replay live-3: done (153 verdicts recomputed)`.

The edit wasn't a real change to the board, so I didn't re-decide Extend at G1. Restoring the bytes I approved was the right recovery.

## 7. What I reviewed before the run continued

| Review item (from my premortem) | Result |
|---|---|
| The prediction against what happened | Matched on every point: the stage, the stop reason, the file named, nothing written except the stop lines, and Extend's approval invalid with a hash-mismatch reason. The only thing that differed was the plan, not the prediction: I used a held-out company, for the reasons in section 2. |
| No partial output from the failed stage 3 | Confirmed. `Test-Path` returned False for `verdicts.json` and `cards`, and `git status` showed no new files in the run folder. |
| The run log has exactly one stop for the failed stage 3, naming the file, and the same line is in `out/state/run_logs.jsonl` | Confirmed: one stop line in each, with reason `evidence-mismatch`, detail `raw/greenhouse/extend/jobs.body: SHA-256 changed`, and the same time, 14:12:50 UTC. |
| Every other approval is still valid | Confirmed. After the edit, 83 were valid and only Extend was invalid (cf-2). After the restore, all 84 were valid, identical to before the edit (cf-3 matches cf-1). |
| The working tree: the edited file restored, nothing else changed | Confirmed. The file's SHA-256 is back to `74b27ed8…46ec`. `git status --short` showed only the two log files modified, by one stop line each, plus untracked files that were there before the trigger. |
| The outcome after the rerun: SKIP (or MANUAL-CHECK if the LLM disagreed), never APPLY-TAILOR; replay gives done | Confirmed. EXTEND INC got SKIP under rule 3, with 0 LLM disagreements in the run. PELOTON INTERACTIVE INC also got SKIP under rule 3. Replay gave done, with 153 verdicts recomputed. The rerun stayed within budget: 1,478 of 1,500 requests and 26 of 120 LLM calls. |

## 8. What this does not show

*What kind of failure would these checks not catch? For example: an edit made before stage 1 saved and hashed the file, a board that changed on the live site after the fetch, or a wrong verdict computed from unchanged evidence. What would catch those, if anything?*

These checks prove only one thing: that the bytes stage 3 reads are the bytes saved in stage 1 and approved at G1. They don't catch these:

- **An edit made before stage 1 hashed the file.** The manifest would record the edited bytes as if they were genuine, and both checks would pass. Only my own reading at G1 or while labeling could notice it.
- **A board that changed on the live site after the fetch.** SponsorScout works from the saved snapshot on purpose, so a posting closed or rewritten afterwards is invisible to it. Only a new run would show the change. The warning line on every card says a posting shows a job was open when fetched, not now.
- **A wrong verdict computed from unchanged evidence.** If a rule or the parser is wrong, the hashes still match. That's caught, if at all, by my test cases and mutation checks, by my held-out labels, and by the LLM disagreeing. None of them guarantees it, as my premortem says in "What I could not catch".
- **Someone changing the file, the manifest and the stored G1 decisions together.** Both checks would pass. Only git history would show it, and only for files that were already committed.
- **Other kinds of failure.** This exercised one company, one file and one kind of edit. It says nothing about the canary, budget stops or upstream errors, which have their own tests (TC-52, TC-54, TC-55).

## 9. What I'd do differently

*Anything about the plan, the choice of company or the recovery you would change next time?*

- **Plan the company choice up front.** I'd write the plan as "a development company if one meets both conditions; otherwise a held-out company, chosen only after the held-out labels are committed". Then the change in section 2 would have been part of the plan instead of a change from it. I'd also check for suitable companies earlier, so I'd know beforehand whether the development set had one.
- **Fix the console encoding before piping.** The `ΓÇª` in the snapshots didn't come from Python or from Out-File. Python printed "…" correctly as UTF-8, and PowerShell decoded those bytes in the console's code page before `Out-File -Encoding utf8` wrote them. Next time I'd first run `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` in the terminal.
- **Save the hashes as files too.** I'd save the file's SHA-256 before the edit, after the edit and after the restore as a snapshot file, next to the approvals snapshots. As it was, I relied on terminal output for the file hash.
- **Keep the rest.** The recovery itself I'd keep as it was: restore from git, check the hash and approvals, commit the failure's record, then rerun and replay.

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

**Choosing the company:** a read-only check of the 2,683 postings on approved boards in live-3, run before stage 3 and after the labels were committed, found 3 postings that would qualify except for a "does not sponsor" sentence. Only 2 companies had every such posting excluded and also R or H, and both are held-out: EXTEND INC (5 recent H-1B rows; H: "Data Scientist, Advanced Analytics") and PELOTON INTERACTIVE INC. The third posting was at SOCURE INC (dev), which also has a qualifying posting, so removing its sentence would not change its verdict.

**The edit:** in `out/runs/live-3/raw/greenhouse/extend/jobs.body`, the sentence "Extend does not provide immigration-related sponsorship for this role." was deleted with Replace All (2 occurrences) and the file saved. It was not committed.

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

**Tests that cover the same mechanism:** TC-40 and TC-41 (named in premortem row 8), and the mutation "manifest check removed" in `scripts/mutation_check.py`, which `test_TC58_an_edit_that_changes_no_verdict_is_still_caught` catches.
