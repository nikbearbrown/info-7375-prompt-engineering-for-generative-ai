# FRICTIONAL — Job-Search Agent 5

The log has two parts:
- **Part 1 is Omkar's**, in his own words.
- **Part 2 is Claude Code's** dated log: what it tried, what it expected, what went wrong, and what it changed.

Each entry points to a file, a test or a timestamp. Times are UTC. Part 2 rows without a date are from 2026-12-12.

**Commits.** Nothing is committed until Omkar says "commit", so commit times cannot show the order of work. `evidence/TIMELINE.md` shows it instead: frozen files with their sha256, and the file list at each step.

## Part 1 — Omkar's own log

*Note by Claude Code (2026-12-13): Omkar wrote these entries on 2026-12-13, between about 20:30 and 23:45 UTC, and Claude Code pasted them in at his request. The first two describe his decision at 07:44:32Z earlier that day, so they are **retrospective**. The others were written soon after the step they describe (TIMELINE rows 13–21).*

### 2026-12-13 — `python3 -m js5.gate decide`, proposal `4aae4cb3bfe7fccc`

- **What:** Recording my terminal decision on proposal `4aae4cb3bfe7fccc` (`python3 -m js5.gate decide`).
- **What happened:** My first attempt was refused by the gate because I accidentally pasted the entire CLI command string into the interactive fingerprint confirmation prompt instead of typing just the 8-character prefix (`4aae4cb3`).
- **What I took from Claude:** Before I ran it, Claude gave me the command and said to type `4aae4cb3` when it asked; I pasted the whole command at the prompt instead, then retried on my own.
- **What I decided:** Re-ran `decide` cleanly at `07:44:32Z` and typed only `4aae4cb3`, keeping `A8` as an intentional speed bump against accidental terminal pastes.

### 2026-12-13 — approving `4aae4cb3bfe7fccc` at 2:44 AM ET, before my own checks

- **What:** Approving proposal `4aae4cb3bfe7fccc` at my terminal (`07:44:32Z`, 2:44 AM ET) before running my own scenario tests or review checks.
- **What happened:** I recorded `approve` on `4aae4cb3bfe7fccc` at 2:44 AM ET after reading the posting details Claude gave me in chat (`evidence/outputs/fact-sheet-4aae-claude-2026-12-13T04-24-45Z.md`), before I had run `tests/omkar_scenarios.py`, reproduced the stale proposal check, or run `js5.review`.
- **What I took from Claude:** Claude put together the fact sheet with the proposal details, expiry window, and caveats (`Android` role, `3+ years`, Toast contradictions) so I could read them before deciding.
- **What I decided:** I approved the batch as a read-only reading list at 2:44 AM ET, and logged the late-night timing honestly as a real attention factor instead of acting like I had finished all my checks beforehand.

### 2026-12-13 — `evidence/PREDICTIONS-omkar-gate.md`, before `tests/omkar_scenarios.py`

- **What:** Writing my 10 gate scenario predictions (`evidence/PREDICTIONS-omkar-gate.md`) before running `tests/omkar_scenarios.py`.
- **What happened:** My first draft had verdicts, but the reasoning copied phrases straight from `APPROVAL.md` with no hesitation or real uncertainty, which wouldn't show where I was actually guessing.
- **What I took from Claude:** Flagged that copying `APPROVAL.md` language with uniform certainty didn't reflect genuine pre-run judgment, and suggested adding my own reasoning and confidence levels (sure / fairly sure / guessing) before freezing the file.
- **What I decided:** Added my own confidence ("Sure" / "Fairly sure") and doubts to every row before freezing `PREDICTIONS-omkar-gate.md`—which paid off when 9 of 10 matched and S6 caught the `R-closed-text` (`js5/gate.py:146`) vs. recheck (`:164`) gap.

### 2026-12-13 — `tests/omkar_scenarios.py`, Case S6

- **What I predicted:** `REFUSED` (I expected `R-closed-text` to fire when the posting ended with `"This position has been filled."`).
- **What happened:** `DEFERRED` (from `A7`).
- **Why:** Nothing actually reads the new text during recheck, so `R-closed-text` never sees `"filled"`, while `A7` spots that the content changed and returns `DEFERRED`.
  - Gate code (`js5/gate.py:146` and `js5/gate.py:164`): `js5/gate.py:146` has `R-closed-text` only read `closed_text` saved at run time, and `js5/gate.py:164` gives `A7` `DEFERRED` when the hash changes.
  - How S6 was set up (`tests/omkar_scenarios.py`, case S6):
    ```python
    elif n == 6:
        j2 = copy.deepcopy(jobs)
        j2[str(fx.jobs[2]["id"])]["content"] += "<p>This position has been filled.</p>"
        get = fake_get(j2)
    ```
- **Evidence:** `evidence/PREDICTIONS-omkar-gate.md` (frozen, sha256 `f26d1143…`), `evidence/outputs/omkar-scenarios-2026-12-13T20-31-48Z.txt`
- **What I took from Claude:** I worked out on my own that `A7` caught it; Claude then pointed out `js5/gate.py:146` and `:164`, which explained why `R-closed-text` didn't fire, and I accepted that explanation.
- **What I decided:** List as a gap, because recheck doesn't re-evaluate closed text on the updated content even though `A7` still holds the release as `DEFERRED`.

### 2026-12-13 — `REGISTER.md` §7, my review of the register

- **What:** Drafting the `[Omkar]` review section in `REGISTER.md` §7.
- **What happened:** A long first-person paragraph draft read smoothly on the surface but had no concrete checks behind it—it didn't name which files or rows I actually inspected.
- **What I took from Claude:** Pushed back on filling §7 with generic prose and kept the focus on verifying specific artifacts (`persona/aarav-patel.example.json`, `APPROVAL.md`, `register/register.json`) before signing off.
- **What I decided:** Rejected the generic paragraph and wrote a tight §7 entry naming the exact files I checked, noting my disagreement on 60-day retention, agreeing with the pushing vs. local `rm` risk while asking to move that warning to the top, and accepting only the owner and pause roles while leaving employer consent empty.

### 2026-12-13 — `packet/audit-note.md` §4, judging the review

- **What:** Judging the 8 findings in `review/REVIEW-2026-12-13T22-08-34Z.md` (`packet/audit-note.md` §4) after running `js5.review` myself.
- **What happened:** After running `python3 -m js5.review`, I had to go through all 8 findings—I didn't want to just agree with all 8 or throw them all out. I had to separate real bugs (`R-1`–`R-5`, `R-8`) from `R-6`'s expiry timing mistake and `R-7` complaining that post-review sections were still empty before the review ran.
- **What I took from Claude:** Claude pulled up the exact passages and file/line facts behind each finding so I could check what the reviewer got right and what it couldn't see without tools.
- **What I decided:** I marked `revise`, `defend`, or `acknowledge` row by row—defending `R-6`'s approval timestamp (`07:44:32Z` before the `10:02Z` expiry) and `R-7`'s post-review order, while revising `packet/artifact.md`, `REGISTER.md`, and the 30-day retention rule where there was a real gap.

### 2026-12-13 — `packet/transfer-reflection.md` Memo B, choosing `Narrow`

- **What:** Choosing `Narrow` in `packet/transfer-reflection.md` Memo B.
- **What happened:** I had to decide whether to `ship`, `narrow`, `defer`, or `stop` for my own job search tomorrow. The liveness checks and read-only guardrails are useful, but the filter still ignores years and stack, four fooling cases are open, Linear is list-only, and I'm not putting my real résumé or work authorization into repo files.
- **What I took from Claude:** Memo A laid out each option against the claims and files without pushing me toward a choice.
- **What I decided:** I picked `Narrow`—using it tomorrow only as a read-only, liveness-checked feed on the `Aarav Patel` persona while I check my own fit by hand, keeping my personal data out of the repo, and reviewing that call on `2027-01-15`.

### 2026-12-13 — still unclear, and my next steps

- **Still unclear / next step (recheck text vs. hash):** It is still unclear whether re-running `R-closed-text` (`js5/gate.py:146`) on live recheck text will catch every mid-cycle closing banner or just exact phrase matches; next step before `2027-01-15` is to wire `R-closed-text` into the live recheck path (`js5/gate.py:164`) and test it on a fresh set of changed postings.
- **Still unclear / next step (filter misses & duplicates):** Because `JS3` ignores years of experience and main stack (`JS3 AUDIT §2`) and duplicate postings under new IDs still slip through (`K9`, `packet/pre-mortem.md` row 4), I don't yet know how much manual screening load remains on a full week of runs; next step is to add a duplicate-similarity check and years-of-experience rule and measure them on an unseen held-out posting set.
- **Still unclear / next step (Ashby liveness & person names):** Ashby (`ashby:linear`) is still verified only by board-list membership rather than a per-posting endpoint (`APPROVAL.md` A7), and raw posting bodies still haven't been scanned for recruiter or hiring-manager names (`REGISTER.md` §1); next step is to run a name-entity scan on the 66 raw files and keep Ashby items labeled list-only.

## Part 2 — Claude Code's log

| # | UTC (about) | What I tried / expected | What went wrong | What I changed | Where |
|---:|---|---|---|---|---|
| 1 | 09:50 | open the Canvas link in the app's browser | the in-app browser is not enabled in this session | asked Omkar to paste the assignment; he did | — |
| 2 | 09:50 | `git switch -c js5-omkar-s` | git 2.15 has no `switch` | `git checkout -b js5-omkar-s origin/main` | — |
| 3 | 09:52 | wrote "about 09:55 UTC" in the APPROVAL.md header | the freeze was at 09:52:05Z; my estimate was wrong | left the frozen text as it was; logged the error in §8 | `APPROVAL.md` §8, TIMELINE row 2 |
| 4 | 09:57 | 26 gate tests, all expected to pass | 2 failed: the lexicon missed "U.S. citizens" (plural); two gate-log writes in one second collided with the no-overwrite rule | regex `citizen(s\|ship)?`; a `-n` suffix on collision | TIMELINE row 4, `tests/test_gate.py` |
| 5 | 09:59 | the controlled failure: predicted Spotify 9899871a live | it was 404: Spotify's whole Lever board answered 200 with 0 postings that day | recorded as a wrong prediction; the recheck cannot tell "closed" from "moved off this board" | `CONTROLLED-FAILURE.md` Part C |
| 6 | 10:00 | `evalset build` choosing 4 location items automatically | all 4 were Senior titles, so the filter would reject them for seniority and location would go untested | deleted `postings.jsonl` before any evaluation and pinned 4 non-senior non-US items by hand | TIMELINE row 7, `js5/evalset.py` REAL |
| 7 | 10:00 | evaluation build on day-5 lookups | KeyError `observed_utc` on deferred lookups | used only live/gone rows that have a time | `js5/evalset.py` `_day5_status` |
| 8 | 10:01 | evaluation run 1 | 64.3% skip, 5 CONSTRUCTED fooled, including the closed-but-200 posting | added the closed-text rule (R-closed-text) and ran again: 67.9%, 4 fooled. **The rule was written from one example** (the posting I constructed), so its 0 hits on 1,515 real postings says it does no harm, not that it works | `APPROVAL.md` §8, `evidence/outputs/closed-text-scan.txt` |
| 9 | 10:02 | keep the 09:58 day-5 proposal `a8be…` | adding `closed_text` to the builder changed what it derives, so A3 (re-derivation) refused the old proposal | kept the refusal as evidence; built `4aae4cb3bfe7fccc` | `evidence/outputs/cf-5-rebuild-after-code-change.txt` |
| 10 | ~10:05 | the register asks who can pause the agent | there was no way except "don't run it" | added R-paused: a `PAUSED` file makes every verdict DEFERRED | `APPROVAL.md` §8, `tests/test_gate.py` |
| 11 | later | `js5.claims check` K12 ("no code to apply, email…") | the code search matched `claims.py` itself, which contains the search words | excluded `claims.py` from its own search | `js5/claims.py` `c_no_send` |
| 12 | later | `js5.packet check` | the brief quoted "Ship, narrow, defer, or stop" with a comma; the target says it without | fixed the quoted phrase | `packet/brief.md` |
| 13 | later | `js5.review` before CLAIMS.md existed | it built the prompt (and crashed) before checking for Omkar's predictions | moved the refusal first | `js5/review.py` |
| 14 | later | 10 mutants, all expected KILLED | 8 of 10: M3 ("a blank approver counts") and M6 ("no objection means approved") **survived**. Both were *equivalent mutants*: a blank name fails the approver list anyway, and the defensive line M6 removed can't be reached because A1 always objects first | replaced them with mutants that change behaviour (M3: the never-list is not consulted; M6: A1 is silent) and added a test where "Claude Code" is wrongly listed as an approver. 10 of 10 killed | `tests/run_mutants.py`, `evidence/test-runs/mutants.txt` |
| 15 | later | README exit codes | I wrote 10 = DEFERRED from memory; the code says 10 = REFUSED, 11 = DEFERRED | fixed the README to match `js5/gate.py` `EXIT` | `README.md` |
| 16 | 2026-12-13 ~03:30 | `js5.proposal show` and `decide` print titles from the board | one title shows `&amp;` instead of `&`: the HTML entity is not decoded for display | **not fixed yet, on purpose**: the title is part of each item's content hash, so changing it now would make A3 refuse proposal `4aae…` before Omkar decides. To fix after his decision. **Re-checked 2026-12-13 after his decision:** every title in all 4 proposals holds a plain `&`, and `show` prints "Conversational Products & Agent Workflows" correctly. The bug did not reproduce; the output that showed it was not saved, so its source is unknown. Nothing changed | `js5/proposal.py` `show` |
| 17 | 2026-12-13 03:35 | Omkar shared his JS2 and JS4 grades: points were lost where Claude Code wrote the predictions, reproduced the defect, or the approval came after the runs | — | added `evidence/PREDICTIONS-omkar-gate.md` (10 gate cases, prediction cells empty for Omkar) and `tests/omkar_scenarios.py`, which refuses to run until every prediction is filled. I ran each case once to check it executes, **without printing its verdict** | `tests/omkar_scenarios.py` |
| 18 | 2026-12-13 21:48 | after Omkar accepted the owner and pause roles, rerun `js5.claims check` | K13 ("no named person has accepted a role yet") still showed **supported**: its check only tested that the status was `awaiting-acceptance`, which stays true because the employers' role is open. The sentence was false and the check could not see it | narrowed K13 to what is now true and made `c_register` test the owner and pause names and dates and that only the employers' role is open | `js5/claims.py` `c_register`, `CLAIMS.md` K13, TIMELINE row 14 |
| 19 | 2026-12-13 22:30–22:52 | end-to-end test at Omkar's request, then a TA-style review by a Claude subagent (`evidence/outputs/ta-review-subagent-2026-12-13T22-46Z.md`), then the README commands again in a clean copy | (a) K2 said "900 of 905" and K8 "19 of 23 = 67.9%": both arithmetic wrong (854 evaluated; 67.9% is 19 of 28). (b) README said orphans were removed but nothing detected them. (c) wording out of date in README, SOURCES, data-boundary, register.json, REGISTER, CONTROLLED-FAILURE row 7. (d) the subagent left a stray gate log, which I deleted. (e) **my mistake:** the clean-copy pass ran `js5.review`, one paid Claude call ($0.284), not Omkar's; its findings showed the packet overstated real-data coverage (gates table), A7's scope (brief success state), and the 404 wording | K2/K8 corrected, old sentences kept as dated orphans in CLAIMS; orphan detection added to `js5/claims.py` with 2 tests (47 OK, 10/10 mutants); wording fixed; gates table now marks CONSTRUCTED evidence and records the S6 gap; brief success state narrowed (a first version wrongly said Ashby items get no content check; `js5/gate.py` ~line 97 compares the list's content hash, so I corrected it on 2026-12-13 after re-reading the code); README warns that `js5.review` is paid. Omkar's own text was not changed | `evidence/test-runs/*-2026-12-13T22-50-05Z.txt`, `evidence/outputs/orphan-check-demo-2026-12-13T22-45-02Z.txt`, `evidence/outputs/review-second-run-claude-2026-12-13T22-47-59Z.md` |
| 20 | 2026-12-14 01:12 | end-to-end test against every line of the assignment text and the course's GitHub-posting and Frictional rubrics, at Omkar's request | README's map cited `gate-demo.txt` 'section 2' and 'section 4', but the fingerprint change is §3 and refuse/defer/escalate is §5; README and SOURCES named 'Lectern' where the assignment names Madison; the toolchain row said 'one session on 2026-12-12'; 'What ran' and SOURCES did not list the TA-style subagent or my mistaken second `js5.review` call; FRICTIONAL Part 1 did not say which entries were retrospective | fixed each; added the rows; a dated note above Part 1. Clean copy: 47 tests OK, 10/10 mutants, every README command, `omkar_scenarios.py` 9 of 10 as before | `README.md`, `SOURCES.md`, `FRICTIONAL.md` Part 1 |
| 21 | 2026-12-14 01:39 | after Omkar pushed `d4cfb7b7`, fix what a second TA-style review (2026-12-14 ~01:20Z) found, at his request ("resolve this") | K5 had no date, and an offline check today refuses by A3/A4, so the sentence was only true for 2026-12-12; `CLAIMS.md` said "the two removed claims" (there were four); REGISTER's 'pushed is permanent' warning was not at the top although Omkar's §7 asked; REGISTER §3 listed Never item 9 as an absent capability though `store.py` refuses it with a test | K5 narrowed to 2026-12-12 and the old sentence kept in CLAIMS as narrowed; wording fixed; warning moved to the top; item 9 reclassified. Omkar's Transfer rows and still-unclear entry inserted word for word; his own test and mutant runs saved from his terminal output; sign-off and README status lines updated to say he ran them | `CLAIMS.md`, `REGISTER.md`, `evidence/test-runs/omkar-*-2026-12-14T01-30Z.txt` |
| 22 | 2026-12-14 02:21 | Omkar asked for the remaining fixable deductions in one final commit ("make the change") | (a) his S6 gap: v1's `R-closed-text` read only run-time text, so closing text added later was only DEFERRED; (b) `packet/artifact.md` cited the 10:02:04Z recheck, not the release recheck at 07:45:16–17Z. A first edit shifted `js5/gate.py` so the lines his text cites (146, 164) would have moved, and they had already drifted by 2 since the pathlib change | (a) v2: the recheck also reads closed text, with a test that fails without the change (checked), 48 tests, 10/10 mutants; redone so lines 146 and 164 again hold what his text says they do; (b) the artifact now cites the release recheck. His O-3 score and the register row checks are his to write and were not changed | `js5/gate.py`, `tests/test_gate.py`, `APPROVAL.md` §8, `evidence/outputs/scenarios-rerun-after-v2-claude-*.txt` |

**What I did not do (updated 2026-12-13):** no person other than Omkar has reviewed this folder. The audit review ran once, by Omkar, after his predictions (`review/`); a second Claude subagent graded it TA-style on 2026-12-13 (row 19). I did not read any classmate's JS5 folder.
