# Sign-off: SponsorScout

> Claude Code wrote the headings and the questions in *italics* (2026-12-20). Every answer is written by Akshit
> Verma.

## 1. What I checked

*Which claims did you verify yourself, and against what? For example: replay gives done for 153 verdicts; 97 tests
pass; the mutation check catches 29 of 29; the evaluation rebuilds byte for byte; the controlled failure stopped and
named the file; the labels were committed before stage 3; no email in committed files.*

- Replay of the committed live-3 run gives done, with all 153 verdicts recomputed from the saved files.
- The test suite: all 97 tests pass.
- The mutation check catches 29 of 29 mutations. Every rule's tests fail when that rule is removed.
- The evaluation report rebuilds byte for byte from the committed run and my committed held-out labels.
- The controlled failure: stage 3 stopped with evidence-mismatch, named `raw/greenhouse/extend/jobs.body`, and wrote no verdict or card. After I restored the file, the approvals went back to 84 valid, and the rerun gave Extend SKIP.
- The labels came first. My held-out labels were committed (09:06:17 ET) before stage 3 ran on the held-out set (09:12:50 ET, the controlled-failure stop; 09:18:39 ET, done).
- My email doesn't appear in any committed file.

## 2. How I checked it

*For each item: which command you ran or which file you read, and when. Did you run it yourself, or read output
Claude Code ran? Say which.*

I ran each of these myself in my own terminal on 2026-12-20.

| Claim | How I checked it |
|---|---|
| Replay gives done | `python -m sponsorscout replay --run live-3` printed `replay live-3: done (153 verdicts recomputed)`. |
| 97 tests pass | `python -B -m unittest` printed `Ran 97 tests … OK`. |
| 29 of 29 mutations caught | `python -B scripts/mutation_check.py` printed `29/29 mutations caught`. |
| The evaluation rebuilds byte for byte | I ran `python -B scripts/evaluate.py --run live-3`, then `git status`, which showed `out/eval/live-3/report.md` unchanged. |
| The controlled failure | I ran stage 3 on the edited file and saw `stage 3 stop: evidence-mismatch`. I saved the approvals output before the edit, after the edit and after the restore (cf-1, cf-2, cf-3). I restored the file with `git checkout`, then reran stage 3. All of it is in `experiments/CONTROLLED_FAILURE.md`. |
| The labels came first | `git log` gave the time of the labels commit, f22950b, and I compared it with the stage-3 lines in `out/runs/live-3/run_log.jsonl`. |
| No email in committed files | I searched every committed file for my email address with `git grep`, and it found nothing. |

## 3. What I did not check

*What did you take on trust, or not test at all? Your premortem promises "who's at the keyboard" here: the TTY
check proves only that the terminal was interactive. Also consider the LLM disagreement path (never fired on live
data), the TTY refusal (tested only with fixtures), the zip (not yet searched), live-1's crash cause (not found),
each provider's terms of service (not reviewed), and the stranger run if it isn't done yet.*

- **Who's at the keyboard.** The TTY check proves only that the terminal was interactive, not that I'm the one who typed. That every G0 and G1 decision is mine rests on my word.
- **The commits.** Claude Code made every commit in my git identity, at my request, and commit times can be set by hand. "The labels came first" rests on commit times, not on proof (amendment, 2026-12-20).
- **The LLM disagreement path on real data.** It never fired: 17 second opinions, 0 disagreements. I know it works only from the fixture tests (TC-05, TC-31 to TC-33).
- **The TTY refusal.** It was tested only with fixtures (TC-39). No real attempt to record a decision outside a terminal was ever made.
- **The zip.** I searched the committed files for my email, but not the submission zip itself, which doesn't exist yet.
- **Why live-1 crashed.** It ended during stage 1 without a stop reason. I didn't find the cause.
- **Each provider's terms of service.** I didn't review Greenhouse's, Lever's, Ashby's or the SEC's terms myself before committing their raw responses.
- **The stranger run.** It isn't done yet. The fresh-clone results in the README were produced by Claude Code on my machine, not by Ethan or by me.
- **The code itself.** I didn't read it line by line. I relied on my test cases, the mutation check, replay and the controlled failure to show it does what the contract says.
- **The source data.** I didn't check the DOL or 80 Days data for errors. SponsorScout can show where a claim came from, not whether the source was right.

## 4. What I do not claim

*What must nobody read into SponsorScout's output? For example: that APPLY-TAILOR is right 9 in 10 times (cannot
judge); that any employer will sponsor Jack; that a posting is still open; that "no approved board" means "no
board"; that results transfer beyond one day's snapshot.*

- **That APPLY-TAILOR is right 9 in 10 times.** The held-out set gave 0 APPLY-TAILOR, so the pass line couldn't be judged. Of the 3 APPLY verdicts on development data, HUMAN INC's is wrong: it points to Tel Aviv.
- **That any employer will sponsor Jack, or hire him.** A filing shows a company filed for a role on a date. A posting shows a job was open when it was fetched. Neither is a promise.
- **That a posting is still open.** Every verdict comes from responses saved on the morning of 2026-12-20.
- **That "no approved board" means "no board".** The audit estimates 11 to 42 missed boards among the 69 development companies without one.
- **That coverage means correctness.** 54 of 123 development companies with an approved board says how much SponsorScout could look at, not whether its verdicts are right.
- **That agreement means the verdicts are right.** 29 of 30 company agreement is barely above always guessing NETWORK (27 of 30). The LLM agreeing with the code doesn't make the code right.
- **That the location check guarantees a U.S. job.** It checks only the persona's excluded-location list.
- **That the results transfer.** They don't carry over to another day's snapshot, another persona, or job boards other than Greenhouse, Lever and Ashby.
- **Legal, visa or immigration advice of any kind.**

## 5. Signed or withheld

*Do you sign, and if yes, for what use exactly? It should match your decision in 10 §1. If you withhold, say what
would have to be true for you to sign. Then add your name and the date.*

I sign, for a narrowed use only, matching my decision in 10 §1:

- **The NETWORK list:** recent H-1B filers, each with a dated evidence card I can trace to its filing.
- **A first pass over Greenhouse, Lever and Ashby boards:** saving postings that I then read myself.

I sign this because the evidence chain held. Replay recomputed all 153 verdicts, and the controlled failure was caught before any verdict was built. The tests and the mutation check pass, and the evaluation rebuilds byte for byte.

**What I don't sign for:**

- acting on an APPLY-TAILOR verdict without reading the posting myself;
- any claim about how often APPLY-TAILOR is right.

**What would have to be true for me to sign for wider use:**

- A new held-out run that can judge the pass line, drawn with a new seed outside the 123 and the current 30. It must give at least 10 APPLY-TAILOR verdicts, with at least 9 right against labels I commit before stage 3.
- A U.S.-only location check in place of the exclusion list, tested first on fixtures and development data, so a case like Tel Aviv can't produce an APPLY-TAILOR.
- A completed stranger run, by Ethan or labeled as my own clean-clone run, with the real output and date in STRANGER-RUN.md.

**Signed:** Akshit Verma, 2026-12-20
