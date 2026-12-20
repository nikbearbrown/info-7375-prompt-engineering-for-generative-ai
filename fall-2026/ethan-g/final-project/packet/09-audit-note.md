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

*Filled in by Claude Code from the review record, for Ethan to check.*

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

To fill after the review: each finding as the reviewer stated it, then my ruling: genuine, partly genuine or false positive, with the record that supports it (file, line, run or commit). For genuine findings: whether I fixed it, and in which commit, or why I left it and where it's now stated as a limit.

## 4. Predictions against findings

To fill after the review, in three lists:

- predicted and found;
- predicted but not found, and whether I still think it's real;
- found but not predicted: the weak spots I didn't know about.

Then one honest sentence on how well I knew my own project.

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

To add after the review: any case the reviewer showed failing that I hadn't recorded.

## 6. Gap Account: what a reviewer like this could never find

A reviewer reading the repository sees only what's committed. It could never find:

- **What I actually read at the gate.** The gate binds my decision to the view's sha, but nothing shows whether I read the view carefully or only typed the hash back.
- **Whether the held-out months were really unopened by me.** The code never opened them before scoring, but what I looked at outside the repo leaves no record.
- **When predictions were really written, as opposed to committed.** Commit order shows they came before the runs. Commit times come from my machine's clock.
- **Runs that were never committed.** If a run had been started and deleted, the repository wouldn't show it. I've kept every run, interrupted ones included, but the reviewer has to take that on trust.
- **How much Claude shaped my wording and decisions.** As the brief's privacy rule and my contract require, my conversations with Claude Code stay on my machine. A reviewer sees only what SOURCES.md and the driver's seat say about it.
- **How the system behaves on a table it hasn't seen.** Every table here is NYC taxi data I prepared by hand, so nothing in the repository can show how planning and checking go on a new kind of table.
- **Mistakes shared across the family.** The planner, the writer and the reviewer are all Claude, so a blind spot they share would show up in none of them.
