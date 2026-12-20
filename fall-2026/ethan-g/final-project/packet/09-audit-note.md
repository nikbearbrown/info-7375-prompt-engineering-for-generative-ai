# Audit note

## 1. Predictions (written before the review)

Written 2026-12-20, before the review started. They only count if this section is committed before the reviewer opens the repository.

**P1. A limit can get past write_checks if it isn't written in a form limits.py recognises.**
Where: datasentry/limits.py, and the write_checks refusal in datasentry/tools.py.
High.
Why: the rule reader only recognises the patterns I thought of. I already found one gap during version 2 (a limit kept in a top-level constant) and fixed it between runs. A limit computed inside a lambda or a custom check is still only shown at the gate, not refused.

**P2. The enforcement code changed in the middle of the version 2 runs.**
Where: commit 55870a0e ("Fix the constants gap"), made after yellow-v2-2 and before yellow-v2-3.
Medium.
Why: the checks I approved, yellow-v2-2's, were written and refused-or-accepted under the older write_checks. I expect the reviewer to ask whether they'd pass the fixed rule, and whether version 2 counts as one setup.

**P3. The June headline is one approved run on one month.**
Where: README and results/run-report.md (June 2026: 5 of 5 caught, 0 good rows flagged).
Medium.
Why: my own predictions said June should pass with generous limits but could fail by one row if a limit sat near the minimum, so a pass shows that these checks held on this month, not that the system reliably produces checks that hold.

**P4. The version 2 cleaning rules can be read as fitted to version 1's failures.**
Where: packet/version-2-decisions.md and results/2026-12-18-v2-cleaning-evidence/counts.json.
Medium.
Why: each rule has its own reason, and I counted them only on September. But the duplicate rule and the speed rule remove exactly the kinds of row that failed green and February. The 200-mile, 100-mph and keep-zero-duration choices are my judgment, not anything I measured.

**P5. "Scored once" and the gate are enforced against the agents, not against me.**
Where: datasentry/gate.py, datasentry/score.py, approved/gate-log.jsonl.
Medium.
Why: anyone with a shell on my machine could edit the gate log, delete a run folder or call the scorer directly. The only witness is the git history, which I also control.

**P6. "Traced" thresholds are weaker evidence than the word suggests.**
Where: datasentry/cite.py.
Medium.
Why: a number counts as traced if it appears as text in a cited passage or a profile result. Common numbers like 0, 1 or 6 will match almost anywhere, whether or not the writer reasoned from that source.

**P7. A fresh clone may not run cleanly.**
Where: README "Setup", setup_data.py, run_demo.sh.
Medium.
Why:

- I've only run the fresh-clone check on my own Mac, and it needed one fix.
- setup_data.py downloads public TLC files and checks their hashes, so a republished month breaks it.
- Live runs need a Claude Code login.
- The stranger run hasn't happened yet.

**P8. The general claim goes further than the evidence.**
Where: CONTRACT.md section 1: "An engineer supplies a table together with its description and documentation. So far I have shown it working only on NYC taxi tables…"
Low.
Why: the contract already qualifies the claim, but a reviewer may still think it's framed more broadly than two taxi tables, five columns, hand-prepared tables and an all-Claude planner and writer can support.

## 2. The review: who reviewed, what commit, what they were told

Filled in by Claude Code from the review record; checked by Ethan on 2026-12-20.

- **Reviewer:** a fresh, headless Claude Code session (Claude Code 2.1.353) that didn't help build this. It had none of the building conversation, no memory, no MCP servers and no settings files (`--setting-sources ""`, `--strict-mcp-config`). Its only tools were Read, Grep, Glob and Bash (`--tools` and `--allowedTools`, `--permission-mode dontAsk`).
- **Model:** claude-opus-5-5. The output also lists a few hundred tokens of claude-haiku-5-5, which Claude Code uses for small internal steps; the review itself was Opus.
- **When:** 2026-12-20, from 00:07:04 to 00:17:12 EST (about 10 minutes, 67 turns, $4.15 of usage).
- **What it reviewed:** commit `b31b84aa`, the commit that adds section 1. The review started after that commit.
- **Its copy:** a copy of this folder at `b31b84aa`, made with `git archive`. Two changes: this file was removed, and the git history was left out (it would have let the reviewer read this file). In their place was `GIT-LOG.txt`: each commit's hash, date, message and the names of the files it changed, with no file contents. **The reviewer's copy left out this file, so it couldn't see these predictions.**
- **What it ran:** it read the code and records, made a `.venv`, ran `setup_data.py` ("15 of 15 match") and `./run_tests.sh`, and ran its own probes in a scratch copy. It made no live runs, didn't open the gate and scored no after-approval set.
- **The record** (on Ethan's machine, outside the repository): `DataSentry_Review_Record/` holds the prompt, the exact command, the start and end times, and the findings exactly as returned (`review-output.json`, and its text in `review-findings.md`).

**The full prompt it was given** (exactly, from `reviewer-prompt.md`):

````text
You are reviewing a student's final project, DataSentry, for an INFO 7375 course on agentic AI systems. You did not build it and have no other context about it. The project is the folder you are in. Your job is to find what is wrong with it: the code, the claims, and the evidence.

## What the project is

Start with README.md, then CONTRACT.md (the owner's specification: what each agent may see and do, the pass line, the budget, the human gate, and what the system must never do). results/run-report.md lists every run and the record file behind each number. The packet/ folder holds the owner's documents; some are still being written and are not here.

## What to look for

- Bugs, and places where the code does not do what CONTRACT.md or the README says it does.
- Ways an agent, or the system itself, could get around a rule the contract says is enforced.
- Claims in README.md, CONTRACT.md, SOURCES.md, REQUIREMENTS-MAP.md or packet/ that the records do not support, or that go further than they show. Check numbers against the record files they cite.
- Tests that check less than their names or docstrings say.
- Problems someone would hit running it from a fresh clone, following the README.
- Conclusions drawn from too little evidence.

Report only what you can point to. A false positive costs the owner time, so say how sure you are.

## What you may and may not do

- You may read every file, and run commands that only read or test.
- You may create .venv and run `python3.11 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt`, then `.venv/bin/python setup_data.py` (it downloads about 270 MB of public NYC TLC trip data) and `./run_tests.sh`.
- Do not modify, create or delete any other file.
- Do not make live runs (`datasentry.run` makes model calls), do not open the gate (`datasentry.gate`), and do not run `datasentry.final` or anything that scores an after-approval set.
- This copy has no git history. GIT-LOG.txt lists the folder's commits: hash, date, message and the files each changed. Code that calls git (for example the gate's scorer version) will behave differently here; don't report that as a finding.
- One file is deliberately left out of this copy, packet/09-audit-note.md; it is not part of what you are reviewing.

## How to report

Return your findings as plain Markdown, in this form:

1. A numbered list of findings, most serious first. For each:
   - **Title** (one line)
   - **Severity:** high, medium or low
   - **Where:** file and line, or the record file
   - **What is wrong:** two to four sentences
   - **How you know:** reproduced (say the command and what it printed), read in the code, or inferred
   - **Confidence:** high, medium or low
   - **What would fix it:** one or two sentences
2. **Checked and found sound:** the areas you looked at closely and found no problem in.
3. **Not checked:** what you could not check, and why.

Be specific and plain. No praise, no summary of the project.
````

**Result:** 12 findings (2 high, 5 medium, 5 low), listed with my rulings in section 3.

## 3. Findings and my rulings (genuine or false positive, and why)

The reviewer reported 12 findings: 2 high, 5 medium and 5 low. Its full words are in DataSentry_Review_Record/review-findings.md. Below I quote the heading and summarise the body.

### Finding 1 (high): The code policy can be bypassed

**The reviewer said:** "the writer's checks can read held-out answer keys, the plan, any file, write files, and reach network and process functions."

- numpy and pandas calls that check_policy didn't list (np.fromfile, np.loadtxt, np.save, pd.io.common.os.\*, pd.io.common.urlopen) were allowed.
- In a scratch copy, a checks file read June 2026's answer key and returned it through read_dev_report.
- PROTECTED left out gate.py, final.py and approved/.

**My ruling:** genuine.

**Why, and the record:**

- The reviewer reproduced it, and my own packet/predictions.md says checks that read files "are refused by check_policy". That was wrong.
- My scripted injection case only tried import os, open and read_parquet, so it never tested the calls the reviewer used.
- The reviewer also confirmed that no recorded checks file contains such calls. It's a hole that existed, not one any run used.
- Every held-out result stands, but the contract's "never sees any held-out set, in any form, through any tool" wasn't enforced as strongly as I claimed.

**What I did:** fixed after the review, test first in b8afd4a3 and the fix in 818b6e86.

- The fix adds an allow-list guard after the code policy: write_checks refuses code it flags, and the clean-copy feedback never runs it.
- gate.py, final.py and everything under approved/ are now protected during a run.
- loop.py is unchanged, because an approval is bound to it.
- Checked:
  - 353 tests pass;
  - every recorded checks file passes the new guard;
  - six replays (yellow-v2-1, v2-2, v2-3, green-v2, the experiment and the version 1 rerun) give the same checks as recorded;
  - gate --verify still counts the approval.

### Finding 2 (high): yellow-v2-2 was approved from a gate screen that under-reported

**The reviewer said:**

- Because of the constants gap, my approval screen for yellow-v2-2 showed 3 untraced thresholds and "no date bound". Under the fixed code, the same checks show 7 untraced thresholds and 4 date warnings.
- The two runs I deferred were shown these kinds of items. "The only run approved is the one the bug made look cleanest."
- gate --verify still accepts the approval, because limits.py and cite.py aren't part of what an approval is bound to.

**My ruling:** genuine.

**Why, and the record:**

- The order of commits shows it: approval fb9413a6 at 04:42, the constants fix 55870a0e at 04:45, June scored 85831b2f at 04:47. So my gate criterion 4 ("every untraced threshold has a comment I can follow") was applied to an incomplete list.
- The reviewer also checked that v2-2's limits do obey the headroom and date rules. Its date limits are about 608 days before the data and 455 days after. The 4 date warnings were notices, not violations, and none was a window fitted to the month. So the checks themselves weren't against the rules; the screen I judged them from was incomplete.
- I can't say whether a full screen would have changed my decision, and the reviewer marked that part medium confidence too.
- June can't be re-scored, so the June result has to carry this caveat.

**What I did:** stated in the README's "Known limits" (ea659aa0), including the 3-versus-7 undercount. It can't be fixed: it's a past decision.

### Finding 3 (medium): The headroom and date rule misses limits written as expressions

**The reviewer said:** "the headroom and date rule is skipped by any limit that isn't a bare literal." le(46.0 \* 1), le(np.float64(46.0)), ge(pd.to_datetime('2026-09-01')) and ge(pd.Timestamp(2026, 9, 1)) get no refusal and no gate warning. The contract only exempts custom checks, and these are built-in checks.

**My ruling:** genuine.

**Why, and the record:**

- The reviewer reproduced it on data/v2/clean.parquet: le(46.0) is refused, and le(46.0 \* 1) isn't.
- CONTRACT section 12 says write_checks rejects checks that break the rules, so the contract claims more than limits.py does.
- No recorded run used an expression to slip a limit past the rule.

**What I did:** stated in the README's "Known limits" (ea659aa0).

### Finding 4 (medium): The controlled-failure write-up is too favourable

**The reviewer said:** "the records show the prediction was wrong, the planned check never ran, and the rerun changed three things at once."

- The premortem predicted the planner would mark negative fares "not applicable" and October would catch it. Instead, the planner planted negative fares, and the failure was caught in development.
- "No fare rule" explained only one of the four misses.
- The rerun changed the clean copy, the writer's prompt and the contract together.

**My ruling:** genuine.

**Why, and the record:**

- My own stop-point note already lists all four misses (negative fares, duplicate rows, out of range on distance and on fare), but the README told the cleaner story.
- The reviewer's point about the wiring check is fair. It had no trigger and still missed duplicates and out-of-range values (15/18), so only the negative-fare miss came from the staged failure.
- Because the rerun changed three things at once, it shows the problem was fixed, not which change fixed it.

**What I did:** corrected the README (ea659aa0). It now says the failure was caught in development, lists the four misses, says it didn't happen as the premortem predicted, and says the rerun changed three things.

### Finding 5 (medium): The held-out 5/5 results barely separate runs

**The reviewer said:**

- Every run that reached held-out scoring caught 5/5, including the ablation and final-2. Only the experiment scored lower (4/5).
- Out-of-range plantings sit at about 1,000× the maximum, so any upper limit catches them.
- From September's counts, a 100-mile limit had roughly a 90% chance of passing June anyway.

**My ruling:** genuine.

**Why, and the record:**

- The held-out result files show it: the only column that changed between runs was good rows flagged.
- The 90% is extrapolated from September (29 of 2,671,501 trips over 100 miles), not measured on June, as the reviewer says itself.
- This extends my P3. I predicted that one month is one draw. I didn't predict that the planted defects themselves barely separate runs: the planting design makes "caught" nearly automatic, so the evidence is mostly in "good rows flagged".

**What I did:** added a caveat to the README (ea659aa0) saying what the 5/5 results can and can't show, with the base rate from counts.json.

### Finding 6 (medium): The test for "never report a number not in a recorded file" is weak

**The reviewer said:** the test "checks only that each digit string appears somewhere in the source files". Made-up cells like "17/18", "4/5" and "good rows flagged: 7" on the v2-2 row would all pass.

**My ruling:** genuine.

**Why, and the record:**

- Reproduced over report.build(): all five made-up cells "would pass the test: True".
- Short numbers match timestamps and hashes almost anywhere, which is the same weakness I predicted for cite.py in P6, in a different file.
- The run report's numbers were spot-checked by the reviewer and matched the records, so no reported number is known to be wrong. But the test doesn't guarantee that.

**What I did:** stated in the README's "Known limits" (ea659aa0).

### Finding 7 (medium): The human controls were barely used in version 2

**The reviewer said:**

- yellow-v2-2 ran in 59 seconds in total, so the 3-minute pause lasted seconds.
- From gate screen to decision took about 71 s (v2-2, approved), 53 s (v2-3, deferred) and 54 s (green-v2, refused), against the 5–10 minutes I planned.
- The pause times in my evidence draft come from my terminal, not from a record.
- An Enter typed early may end the pause at once. That last point is inferred from the code.

**My ruling:** genuine on the timings and the unrecorded numbers. The buffered-Enter mechanism is plausible, but the reviewer didn't observe it.

**Why, and the record:**

- The times come from each run's state.json and approved/gate-log.jsonl.
- I built the pause and the gate so that I'd have time to judge, and then I used about a minute at each gate.
- I pressed Enter late in yellow-v2-1, and almost at once in the other four runs. The system records neither.
- The evidence row reported pause times that no file records, which broke my own section 15.

**What I did:** removed the numbers from the row in packet/07-evidence.md. It now reads: "pressed Enter late in yellow-v2-1, and almost at once in the other four runs (from my terminal; the system records neither)." The rest goes in FRICTIONAL.md.

### Finding 8 (low): v2-2's limit comments look like the deferred runs' comments

**The reviewer said:**

- v2-2's comments ("limit 100 is >2x above it", "limit 600 is 2x above it") give the same kind of reason as v2-1's ("far above it") and v2-3's (">25% above it").
- The gate log ("All conditions passed" against "Criteria 3 not met") doesn't say what separated them.

**My ruling:** partly genuine. The decision was mine to make, and the reviewer says so. But the record doesn't show why I judged v2-2's limits reasoned and the others not, so a reader can't check the distinction.

**Why, and the record:**

- The only mechanical test in criterion 3 (a limit within 5% of the 25% minimum) flags none of the three yellow runs, so the rest was my judgment.
- That judgment isn't written down anywhere.

**What I did:** no fix. I'll explain in my gates document (packet/05-gates.md) what made v2-2's limits reasoned and the others' not.

### Finding 9 (low): Documentation claims that don't match the records

**The reviewer said:** six mismatches.

- The README said "all five decisions"; the records show 4 version 2 gate decisions.
- The README linked documents that don't exist yet.
- SOURCES.md and the requirements map disagreed on the stranger run.
- The map still marked 02, 03, 07 and 08 as pending.
- The evidence draft said 343 tests; there were 346 (353 after the finding 1 fix).
- The README gave the Claude Code version as 2.1.351, while the wiring check and the first two controlled-failure runs record 2.1.346.

**My ruling:** genuine.

**Why, and the record:** each is checkable against the files, and the reviewer checked them. The missing links were expected at the reviewed commit, because those documents weren't written yet. They were still links to nothing.

**What I did:** corrected the documents (ea659aa0). The missing links fill in as I write the documents.

### Finding 10 (low): The documents disagree on whether version 1 shaped version 2's cleaning rules

**The reviewer said:** the README said version 2 was "built to fix that root cause", while the decisions document says version 1's results "don't set any of the cleaning rules". "At least one is wrong."

**My ruling:** genuine, as an inconsistency. Both statements were partly true, but they read as a contradiction.

**Why, and the record:**

- Version 1's failures (February's 1,702-mile trip and green's real duplicate) are what showed me the clean copy let bad rows count as good. That is why version 2 has stricter rules.
- What version 1 didn't do is set the rules or their thresholds. Those came from September's counts in counts.json, and each rule has its own reason.
- I should have said both things in both places. This is the tension I predicted in P4.

**What I did:** reworded the README (ea659aa0) to say this: version 1's failures showed why stricter rules were needed, and the thresholds were set from September's counts. The decisions document stays as it was dated.

### Finding 11 (low): Budget stops are partly unenforced

**The reviewer said:**

- A planner that hits the 900-second timeout after submitting a plan doesn't stop the run, which section 13 requires.
- The wall clock is checked only before writer rounds, so a run can go over 60 minutes and still end "pass line met".
- Nothing tests these paths.

**My ruling:** genuine.

**Why, and the record:** it's in the code (run.py discards the planner's timed_out), and tests/ has no test of either path. No recorded run came close to either limit, so no result is affected.

**What I did:** stated in the README's "Known limits" (ea659aa0).

### Finding 12 (low): Gate and after-approval safeguards are weaker than described

**The reviewer said:** four weaknesses.

- --verify doesn't compare the view's sha, so an edited view still "counts".
- "Scored once" is only a check that a result file exists, so deleting the file re-enables scoring.
- --diagnose runs approved checks on an after-approval clean copy with no approval check.
- The guard against an agent approving is an environment variable plus a terminal, which a coding assistant with a shell could fake.

**My ruling:** genuine.

**Why, and the record:**

- Read in the code, and it matches what I predicted in P5: these controls hold against the agents in a run, not against someone with a shell on my machine.
- The reviewer found more ways around them than I'd listed.
- The gate log and the git history remain the record of what was decided and scored.

**What I did:** stated in the README's "Known limits" (ea659aa0). The gate's agent guard is now described as protection against accidents, not proof that a person decided.

### What the reviewer found sound

- the plan check;
- the scorer;
- tool permissions;
- setup_data.py (15 of 15 hashes matching);
- the demo replay (v2-2's checks reproduced);
- spot checks of the run report against the records;
- v2-2's limits obeying the headroom and date rules;
- June being scored once, after the approval and before v2-3 started.

## 4. Predictions against findings

### Predicted and found

- **P1 (a limit can get past write_checks) → Finding 3, and part of Finding 2.** I predicted limits in forms limits.py doesn't recognise, mentioning lambdas and custom checks. The reviewer showed it's worse: built-in le and ge calls with a simple expression get through too.
- **P2 (enforcement changed mid-run) → Finding 2.** This was the closest match. I expected the question of whether v2-2's checks would pass the fixed rule. The reviewer answered it: the checks obey the rules, but the screen I approved from showed 3 untraced thresholds instead of 7, and none of the 4 date warnings. I predicted it at medium, and the reviewer rated it high.
- **P3 (June is one run on one month) → Finding 5, partly.** I predicted that one month is one draw. I didn't predict that the plantings themselves barely separate runs, because out-of-range values sit about 1,000× above the maximum.
- **P4 (the cleaning rules read as fitted to version 1) → Finding 10.** Found as an inconsistency between my documents, not as a claim that the rules were fitted.
- **P5 (the gate and "scored once" hold against agents, not me) → Finding 12.** Found, with more ways around than I listed.
- **P6 (traced numbers are weak evidence) → Finding 6, partly.** The flaw I predicted, matching numbers as text, was found, but in the report test rather than in cite.py.

### Predicted but not found (and whether I still think it's real)

- **P7 (a fresh clone may not run).** Not found. setup_data.py matched 15 of 15 hashes, the demo replay worked, and the tests passed in a copy with git, apart from one failure the reviewer's own setup caused. The 45 errors in its first test run came from the copy having no git history, which a real clone has. I still think the risk is real but smaller than I said: live runs need a Claude Code login, and the reviewer, being Claude, wasn't a stranger running it cold. The stranger run is the real test.
- **P8 (the general claim goes too far).** Not raised. The contract and README already limit the claim to NYC taxi tables, which may be why. I still think it's the right limit to state, but it wasn't a weakness the reviewer saw.

### Found but not predicted

- **Finding 1, the code policy bypass.** This is the most serious finding, and I missed it completely. I believed check_policy blocked file reads, and I wrote that in packet/predictions.md.
- **Finding 4, the controlled-failure write-up.** I knew the premortem's prediction was wrong, but I didn't expect the README's account to be challenged.
- **Finding 7, the human controls barely used.** I designed the pause and the gate, and didn't predict that the records would show me using them for about a minute each.
- **Finding 8, v2-2's comments read like the deferred runs'.** I didn't expect my own gate judgment to be questioned on the record.
- **Finding 9, documents out of step with the records.**
- **Finding 11, budget stops unenforced.**

Also not predicted, inside findings I did predict: the binding gap in Finding 2 (limits.py and cite.py aren't part of an approval) and three of Finding 12's four ways around.

### How well I knew my own project

Six of my eight predictions matched findings, at least partly, and those six cover 6 of the 12 findings. But I missed the most serious one, the code policy bypass, because I trusted a claim I'd written instead of testing it. The other findings I missed were mostly about me rather than the code: how I wrote up the controlled failure, how long I spent at each gate, and why I approved one run over another. I knew where the measurements were weak better than I knew where my own claims and my own use of the controls were.

## 5. Failed cases

Taken from the record, in order. Each is a result that failed, kept as it happened.

- **First controlled-failure run** (runs/2026-12-17_193639_controlled-failure): no plan was submitted, so it stopped before anything was planted. Kept.
- **Controlled failure** (runs/2026-12-17_194130_controlled-failure): 14/18 caught, pass line not met. There were four misses:
  - negative fares, because the writer loosened the fare rule to allow negatives;
  - duplicate rows, because it wrote no uniqueness rule;
  - out of range on distance and on fare, because it set no upper limits on either.

  Recovered by the rerun, which I approved.
- **final-2, interrupted first attempt** (runs/2026-12-17_214645_final-2). Kept.
- **final-2** (runs/2026-12-17_214710_final-2): met the pass line, but it pinned dates to September and set its limits exactly at September's maximums (100.26 miles, $500, 6 passengers). Yellow October flagged all 10,000 good rows, and I refused it at the gate.
- **February 2025**, scored once with the approved version 1 checks: 5/5 caught, but 1 good row flagged (a 1,702-mile trip), so the clean copy failed.
- **Green, version 1:** the first attempt, runs/2026-12-17_222151_green, was interrupted and is kept. In the full run, runs/2026-12-17_224210_green, the clean copy's real duplicate was reported as a false alarm, so the writer dropped its uniqueness rule. Result: 17/18, pass line not met.
- **yellow-v2-1 and yellow-v2-3:** both met the pass line, and I deferred both at the gate (criterion 3).
- **The constants gap,** a failure of the system itself: write_checks didn't read limits kept in top-level constants, so yellow-v2-2's gate view said "no date bound". I approved yellow-v2-2 on that view. Fixed in 55870a0e.
- **yellow-v2-no-categories:** 17/18 on both seeds, duplicates missed. Scored on yellow October after the run, for comparison only: 4/5, with 2 good rows flagged.
- **green-v2:** met the pass line in round 1, but I refused it at the gate (criterion 3 not met), so green October was never scored.
- **Seven scripted failure cases,** with no model calls (eval/failures/summary.json): injection, held-out path, banned code, refused plan, budget, February before approval, and changed after approval.

**Cases the reviewer showed failing that I hadn't recorded.** The reviewer reproduced three failures in a scratch copy of the repository, so no project file or run was changed:

- **Finding 1, the code policy bypass.** A checks file used numpy and pandas calls that check_policy didn't block. It read June 2026's answer key and returned it through read_dev_report. No recorded run used this. Fixed after the review: test in b8afd4a3, fix in 818b6e86.
- **Finding 3, a limit written as an expression.** le(46.0 \* 1) and ge(pd.to_datetime('2026-09-01')) got past the headroom and date rule with no refusal and no gate warning, while the same limits written as plain values were refused. Not fixed; stated in the README's "Known limits" (ea659aa0).
- **Finding 6, the report test passing made-up cells.** Fake cells such as "17/18" and "good rows flagged: 7" on the yellow-v2-2 row passed the test meant to catch numbers that aren't in a recorded file. Not fixed; stated in the README's "Known limits" (ea659aa0).

## 6. Gap Account: what a reviewer like this could never find

A reviewer reading the repository sees only what's committed. It could never find:

- **What I actually read at the gate.** The gate binds my decision to the view's sha, but nothing shows whether I read the view carefully or only typed the hash back.
- **Whether the held-out months were really unopened by me.** The code never opened them before scoring, but what I looked at outside the repo leaves no record.
- **When predictions were really written, as opposed to committed.** Commit order shows they came before the runs. Commit times come from my machine's clock.
- **Runs that were never committed.** If a run had been started and deleted, the repository wouldn't show it. I've kept every run, interrupted ones included, but the reviewer has to take that on trust.
- **How much Claude shaped my wording and decisions.** As the brief's privacy rule and my contract require, my conversations with Claude Code stay on my machine. A reviewer sees only what SOURCES.md and the driver's seat say about it.
- **How the system behaves on a table it hasn't seen.** Every table here is NYC taxi data I prepared by hand, so nothing in the repository can show how planning and checking go on a new kind of table.
- **Mistakes shared across the family.** The planner, the writer and the reviewer are all Claude, so a blind spot they share would show up in none of them.
