# FRICTIONAL — honest log

Ethan Gomes · INFO 7375 · 2026-12-20


Just like with my job-search assignments, I put the rules in place before building anything. I wrote the premortem and CONTRACT.md on my own and committed both before a single line of code existed. Claude Code then wrote the tests based on my contract, followed by the code that made them pass. The build itself moved more quickly than I had expected. The real work was in everything surrounding it: figuring out what makes a row good, making judgment calls on checks at the gate, and making sure what my documents said matched what the records actually showed.

Several moments stood out to me. My controlled failure didn't break in the way my premortem predicted. In my first approval, the unseen month, February 2025, flagged a row that was actually good, which is what led me to build version 2 with tighter cleaning rules. During version 2, I held off on two runs that cleared the pass line, approved one, and said no to green, and only later did I find out that the screen I had approved from was incomplete. After that, a fresh reviewer turned up 12 problems, one of which I had previously recorded as impossible. In this log, I walk through each of these along with the decisions, commits and tests that back them up.

## 1. Starting point: what came over from my October pitch (Dec 17)

My starting point was the planter, scorer and loop from my October pitch, along with its 13 loop tests, left exactly as they stood on 2026-11-23 (`a5a20e14`). I locked the versions (pyarrow 26.0.0, Python 3.11) and made sure recordings stayed out of git (`c0f6dde4`). Before any building began, I set up the requirements map to list every graded line in the brief, leaving the "where it is met" column blank so it could be filled in as each part was finished (`5392133b`).

In the pitch, the whole thing was a single Claude session that only got column names and types and worked against five fixed defect types. For the final project, I broke that apart into a planner that sets an exam and a writer that never gets to see it, with me standing at a gate in between (README, "Changed since the October pitch").

## 2. Freezing the held-out months before any development run (Dec 17)

The held-out sets were the first thing I froze, before I had even picked the development data: yellow October 2026 as the main test, yellow February 2025 to check drift, and green October 2026 to check transfer (`f6ae039f`, heldout/MANIFEST.json). Only after that did I put together the development month, yellow September 2026 (`a8aefbee`). I made planting depend on the sample, seed and folder, which let the same planter work for every set (`d8d246ba`). Because I froze those sets first, none of my development choices could be influenced by the data I would later be graded on.

## 3. My premortem and my contract, before building (Dec 17)

The premortem came first (`f0e58c51`, packet/06-premortem.md). In it, I predicted that the planner and the writer would both misread fare_amount in the same way, that a development pass would cover this up, and that the frozen October set would catch it at 4 of 5. After that, I wrote version 1 of CONTRACT.md (`500fdf44`), which laid out what each agent is allowed to see and do, the plan check, the stop point, the pass line, the budget, the tools, the gate and the must-never list.

## 4. Checking that Claude Code could be locked down (Dec 17)

Before trusting headless Claude Code to act as my two agents, I needed evidence that it would stick to the tools I handed it. Claude wrote a smoke test ahead of running it (`e16f6903`): an MCP server exposing two tools, `add` and `read_secret`, that logs what actually gets executed. It passed on a single live Sonnet run (`7e4effc8`). Only the two MCP tools loaded, with no built-in tools at all; `add` returned 5; and `read_secret` was attempted, refused under dontAsk mode and never ran. The test turned up two things. One was a parser crash, which was fixed in the runner. The other was a known limit that I wrote down: the session also loads the account's managed plugins and skills, though none of them can be called.

## 5. Building the system, tests first (Dec 17)

Working from my contract, Claude Code built each part against tests that were committed beforehand. That covered the exam and the scorer (tests `ca3544fc`, code `f8cf5fcf`), then the agents' tools and MCP servers, where every call goes through a single gate (tests `d974b3f0`, code `816770cc`). Next came the orchestrator, which handles the planner session, the plan check, the stop point, planting and the writer rounds (tests `4d8e2f99`, code `b474d19a`), and finally the fixture replay, which lets the system run without a model or a login (tests `cac2e018`, code `ad04a174`). It wasn't all smooth. Three of the exam tests planted partial plans, which the plan check correctly turns away, so the test data was corrected while making sure the tests still failed when the code was missing (`1d2846e8`).

## 6. The wiring check (Dec 17)

I had Claude run a quick live wiring check: a single writer round, without a docs index in place yet (`66178a28`). The point was to confirm the parts were connected, not to evaluate anything. Every session loaded exactly its own MCP tools, the plan check accepted a plan with 18 plantings, the writer's checks got through the code policy, and the harness caught 15 of the 18 plantings, missing the out-of-range distance and fare along with the duplicate rows. This was the only live run Claude carried out; every other run was mine (README, "Who did what", corrected in `47f4e8b0`).

## 7. The documentation, downloaded by hand (Dec 17)

The search corpus comes entirely from local files: the yellow and green TLC data dictionaries and the trip-record user guide (tests `465274b4`, code `a0fff62e`, docs_index/MANIFEST.json). I got the PDFs myself through a browser. They matched an earlier automated copy exactly, and that copy was deleted. After that, I followed one rule: the agent is never dressed up as a browser to slip past a site, and if a download gets blocked, I fetch the file by hand.

## 8. Search: my questions, recall, and choosing version 2 (Dec 17)

Before any search was run, I wrote 15 retrieval questions (`548c6db5`). Recall at 5 was measured against them with no tuning at all, and came out at 12 of 15 (tests `6f9c9822`; a fix to the test data in `bd09e4f0`, since "meter" doesn't match "taximeter"; code `717965b4`; result `99c123ec`). Next, I wrote a second set of 10 questions before search version 2 existed (`51555acc`), so that the new version couldn't be fitted to the questions it would be scored on. Version 2 brought in joined compound words and the Snowball stemmer (tests `71eccf86`, code `0fbaf3c3`). Across the two sets, version 1 found 12/15 and 6/10, while version 2 found 13/15 and 7/10 (`27b839b4`, results/2026-12-17-retrieval-v2/recall-v1-v2.json). I chose version 2 for the real runs (`b6da34b9`).

## 9. The safety parts: citations, injection, budget, must-never and failure cases (Dec 17)

Several safeguards were added on top of this. The citation check makes sure each round's thresholds trace back to a cited passage or a profile (tests `51fd6b3b`, code `d2033cd7`). For prompt injection, there is a copy of the docs that tells the agent to break the rules, along with a scripted writer that follows it (tests `98a41fd8`, code `71a01a74`); in that run, 4 attempts to use the tools were refused, and the scorer caught the weaker checks at 12/18 (`6efe0d3c`). There is also the 4-model-call limit (tests `39b5690f`, code `7cd3fdef`), and the must-never rules written into code, with every line of section 15 of my contract mapped to tests (tests `ed99c2b3`, code `1dc11239`). Last came the scripted failure cases (tests `1556c127`, code `4a7b4e66`; cases 2–6 were run in `59bdcfe7`; eval/failures/summary.json). Later on, the review showed that the code policy underneath all of this could still be gotten around (section 25).

## 10. The human gate (Dec 17)

Tests for the gate came before the gate itself (`44fc0654`), with two fixes to those tests along the way (`777ddd35`, `3a6b9818`), and then it was built (`7153bd8e`). It includes the view, a decision tied to exactly what I was shown, `--verify`, the agreement report and the rule changes. It won't open inside a Claude Code session, which means I'm the only one who can make a decision at it, from my own terminal.

## 11. The controlled failure (Dec 17)

The controlled failure required a clean copy of its own, with negative fares staged inside it (tests `85244b99`, code `f0641ad0`, record `43160ac3`). My first run halted because of a harness bug, where a relative path broke every table tool. I kept that run exactly as it happened (`fb856c54`), and the bug was then tested and fixed (tests `cea6479e`, fix `695925d2`).

After that, my live run played out differently from what my premortem had predicted (`c87eab5a`). The planner didn't label negative fares "not applicable"; it left them as invalid. It was the writer that got misled: its fare rule let negatives through, citing the payment-type passage and the profile's minimum of −74.1. It caught 14 of 18 on both seeds, missing negative fares, duplicate rows, and out-of-range values for distance and fare.

I only read the stop-point file once the run was already over. There were forty-five seconds between the file being written and the run ending, so I never really had the chance to stop it (packet/controlled-failure-stop-point.md, `4ecff4f6`).

Here is what I changed. The writer is now told which kinds of data problems to watch for, but never the plan itself (tests `746c8122`, code `09f79886`; the writer prompt sits in each run's `prompts/writer-round1.md`). I updated my contract to state that negative fares are defects (`d5d9270b`). The rerun cleared the pass line (`e62e1b61`), and I approved it from my own terminal (`f0f7cfdc`). Failure case 7, run on a copy of that actual approval, showed that adding a single space is enough to make an approval no longer count (`be438493`).

The review later noted that my rerun changed three things at the same time, the clean copy, the prompt and the contract, so it proves the problem was fixed but not which of those changes fixed it (audit note, finding 4).

## 12. February 2025: my first unseen month failed (Dec 17)

I ran a single scoring of February 2025 with the approved checks. All 5 of 5 were caught, but the clean copy failed because 1 good row was flagged (`82e8b016`). I asked for a diagnosis, with tests written for it first (`f7e1735f`, `2b9ac6a6`), and it turned out the row was a 1,702.33-mile trip that version 1's cleaning rules had allowed through (`a707bbac`). In other words, the checks were right to flag it, and it was my clean copy that was wrong to treat it as good. February and green get scored only once in total, across every approval (tests `ad162be3`, code `62f3f069`).

## 13. Version 1's final runs (Dec 17)

Before final-2, final-3, the ablation and the live injection run, I wrote down my predictions (`a72d4c14`). My first try at final-2 was suspended with Ctrl+Z and then killed, and I kept it exactly as it happened (`9a9510c1`). The runs, along with the planner's extras, are in `68b2667c` (extras: tests `46e565b1`, code `dcdbd96d`).

final-2 cleared the pass line, but it locked dates to September and placed its limits right at September's maximums (100.26 miles, $500, 6 passengers), which meant yellow October flagged all 10,000 good rows. I turned it down, and noted on record that October had influenced my decision (`0fb78ccf`).

## 14. Green, version 1 (Dec 17)

The green transfer run went through testing and building (`50ef37ef`, `97c9c22f`, `c227ce0e`) and had a development sample of its own (`7d7487f0`). My first attempt got interrupted; I kept it but didn't read it (`33c2aa2d`). Without opening that attempt, I wrote my predictions ahead of the real run (`b95b4bbb`). The run fell short of its pass line at 17/18 (`dc9f11de`). A genuine duplicate in the clean copy was reported as a false alarm, which led the writer to drop its uniqueness rule. Just like February, this pointed to a problem with my clean copy, not only with the writer.

## 15. What I documented instead of fixing, and the fixes made after the runs (Dec 17–18)

I chose to document, rather than fix, the fact that the scorer's after-approval guard checked planted folders but skipped clean copies (`bc986e3f`); this gap was closed later by version 2's scorer. The run report was tested and written so that every number in it comes from a recorded file that it names (`684b252f`, `517c7740`). Once the runs were done, the gate got a warnings section, the path guard set exact column names aside, the trace held onto full arguments, and the output was made quieter (tests `c0d2f042`, code `6cc094e0`). I tagged version 1 as `final-project-v1`.

## 16. Deciding to build version 2 (Dec 18)

The February trip and the green duplicate made it clear to me that version 1's cleaning rules allowed bad rows to be counted as good. Before making any decision, I had the rows that each candidate rule would remove counted, using September only (`712122fb`, counts.json). After that, and before any version 2 run, I wrote my cleaning rules along with four decisions: yellow June 2026 as the new unseen month, 25% headroom and a 365-day date rule, a pause at the stop point, and declared runs with a cut-off of Saturday at 10 pm (`b7550fb7`, packet/version-2-decisions.md). I went back and revised these more than once after asking Claude what I was missing. Claude wrote acceptance tests based on my decisions before writing the code (`4c3b66c3`). I wrote version 2 of the contract (`ae7f40a7`), and before it was committed, Claude made seven typing fixes and added "In version 1," to two lines because I asked it to. The data was tested and frozen ahead of any run (`fa8fbf8d`, `c335958b`), and then the system was built (tests `93d64311`, code `2117880c`). The new pause caused the test suite to hang, since it was waiting inside the tests as well; this was fixed so it only pauses during real sessions (`6eed9bb9`).

## 17. Predictions before the version 2 runs (Dec 18)

I wrote down predictions for all five version 2 runs (`6fb5f687`) and then reworked them before any run took place, adding untraced thresholds and the gate criteria I had settled on ahead of time (`32243113`, packet/predictions-v2.md). Criterion 3, which requires each upper limit's comment to explain why it is set at that size, ended up being what decided three out of my four gates.

## 18. The version 2 runs and my gates (Dec 18)

All three yellow version 2 runs scored 18/18 and came back clean on October at 5/5, but my gate decisions differed. I deferred yellow-v2-1 (`62473ac7`) on criterion 3 (`0958f365`), approved yellow-v2-2 (`1eb3c366`) (`fb9413a6`), and deferred yellow-v2-3 (`63954f8c`) on criterion 3 as well (`da40956e`). In the gap between approving yellow-v2-2 and running yellow-v2-3, I found out about the constants gap: limits stored in top-level constants weren't being read by either the rule or the citation check, so yellow-v2-2's gate view had shown "no date bound" even though it actually had two date limits. I chose to get this fixed before yellow-v2-3 (tests `51533fd7`, fix `55870a0e`). After that, I ran a single scoring of June 2026 with yellow-v2-2's checks, which caught 5 of 5 and flagged 0 good rows (`85831b2f`). The review later revealed that the screen I approved from had listed 3 untraced thresholds when there were really 7 (audit note, finding 2). At the stop-point pause, I hit Enter late in yellow-v2-1 and almost immediately in the other runs. At the gate, I spent around 5 min 44 s on yellow-v2-1 and roughly a minute on each one after that, compared with the 5–10 minutes I had planned for (packet/05-gates.md; audit note, finding 7). The difference between yellow-v2-2's comments and those of the deferred runs was slim, and my gates page was the first place I wrote that down (finding 8).

## 19. The experiment and green-v2 (Dec 18)

In my no-categories experiment, I left the six defect kinds out of the writer's prompt, and it missed the duplicate rows, scoring 17/18 (`ea739b67`; compare `prompts/writer-round1.md` in the experiment's run folder against yellow-v2-2's). I had already decided that its October would be scored for comparison. That scoring didn't happen automatically because Claude overlooked it, so I had it scored after the run and labelled it as such (`1de12b9b`). The result was 4/5, with 2 good rows flagged by a 60-mile limit. green-v2 cleared its pass line (`82a9678b`), but its limits came straight out of the headroom rule's own arithmetic, so I turned it down under criterion 3 (`0ec533fa`).

## 20. Decisions about what not to do (Dec 18–19)

I chose to leave the two deferrals as they were. Approving them afterwards wouldn't score anything new, since June had already been used, and it would rely on exactly the kind of hindsight my criteria were set in advance to prevent. I also kept version 2 on main instead of moving it to a separate branch, and I stuck to my Saturday cut-off. Once I had listed the issues that came up during the runs, I decided not to fix any of them at that point and to write them up instead. When Claude committed my refusal of green-v2 with its own explanation in the commit message, I had it redone using only my words (`0ec533fa`). Any commit recording one of my decisions contains only my words.

## 21. Packaging it for someone else (Dec 18)

My goal was for a complete stranger to be able to run it without needing my machine or my login. `setup_data.py` rebuilds every data file from the public months and verifies each one against its committed hash (tests `76354ea8`, code `39d75f13`). With `run_tests.sh` and `run_demo.sh`, someone who doesn't have a Claude Code login can still run the tests and reproduce the recorded results (`63166796`). Claude drafted the README (`dda91b73`), SOURCES.md and the requirements map (`c509013c`), along with four packet documents for me to review (`1a9cca0d`).

## 22. The fresh-clone check (Dec 19)

When I tried a fresh clone, the demo reported that my approval no longer counted. That's because the approval is tied to the planted copies in the run folder, which git correctly ignores, so the clone simply didn't have them. Nothing was wrong with the approval itself, since the replay's copies matched it file for file. `setup_data.py` now rebuilds those copies from each approved run's plan (tests `c6527860`, fix `efb5dc29`). A second fresh clone after that matched 15 of 15 hashes, passed the tests and ran the demo successfully.

## 23. Getting the record of my contract right (Dec 19)

The first version of SOURCES.md said that Claude "suggested wording… and applied small typing fixes that he approved". I pushed back and said I had written the contract and made the changes myself. Claude went through the session record, which showed that I did write and edit it, but that the final seven typing fixes and the two prefixes had been applied by Claude because I asked it to. Rather than going with the simpler line, I chose to keep the exact account (`321d6b64`).

## 24. Checking the four drafts (Dec 19)

I went through Claude's drafts of the data boundary, action-surface map, evidence and artifact documents (`70b2fbcf`). The only thing I changed was the stop-point pause row in the evidence document. My first version of that row had left out the other four runs, so I put them back in. After the review, I took the pause numbers out of that row, since no file actually records them (finding 7).

## 25. The independent review (Dec 20)

Before the review began, I wrote eight predictions and committed them (`b31b84aa`). The reviewer was a fresh, headless Claude Code session that had no memory of building the project. It was given a copy of the repository without my audit note or the git history, so my predictions were hidden from it; its complete prompt is quoted in audit note section 2. It came back with 12 findings: 2 high, 5 medium and 5 low.

- **The most serious finding was one I hadn't seen coming at all:** the code policy could be got around using numpy and pandas calls that weren't on its list. In a scratch copy, a checks file managed to read June's answer key. My own predictions.md had stated that such checks "are refused by check_policy". None of the recorded runs used this.
- **I made a ruling on all 12** (`4d8fb035`, `5a1c3432`): eleven were genuine and one was partly genuine.
- **I chose to fix only finding 1,** since it struck at the central must-never in my contract and fixing it wouldn't affect my approval. Tests were written first and then it was fixed (`b8afd4a3`, `818b6e86`), with 353 tests passing and six replays producing the same checks as recorded. The rest of the findings are written up as limits (`ea659aa0`).
- **Six of my eight predictions lined up with findings,** at least in part.

## 26. Writing my own documents (Dec 20)

The brief (`74ff5197`), plan (`79b7aaef`), gates (`a94fce6d`), transfer reflection (`f08d5959`) and my two sections of the driver's seat (`0f44edd0`; Claude drafted its own section, `4c0fa775`, which I checked) were all written by me. For each of them, I put together a draft, asked Claude for corrections and additions, and then decided which ones to take. Some of those I rewrote in my own words, and some of the suggested wordings I kept exactly as they were. While Claude was drafting its own section of the driver's seat, it noticed that the README and SOURCES said I had made every live run, which wasn't true for the wiring check, and it corrected them (`47f4e8b0`). I also wrote the sign-off in section 26, and once three facts in it had been corrected, I signed it for the narrow use.

## 27. The stranger run and the demo (Dec 20)


Akshit, a classmate who had no part in building DataSentry, ran it by following the README on Windows 11 with WSL 2 and Ubuntu 26.04, a platform it had never been run on before. He made it through setup, the data, the tests, the demo, a live run that cleared the pass line, and a gate decision of his own. The places where he got stuck were in setting up Windows and WSL, not in DataSentry itself.

- **What worked.** He matched all 15 of 15 data hashes and passed all 353 tests, although they took 4 min 25 s instead of the "about a minute" the README had promised. His live run cleared the pass line in round 1: 18/18 on both seeds, 0 good rows flagged, yellow October at 5/5 with the clean copy passing, and 2 of 4 model calls used. At the gate, which he typed himself in a plain Ubuntu window, he approved with the reason "Defects are caught" and typed back the sha prefix of the checks. `--verify` confirmed that the approval still counts.
- **The biggest snag.** The Windows version of Claude Code could be seen from inside Ubuntu, which meant the live run would have launched it with Linux paths. His Claude Code spotted this by reading `find_claude()` before anything ran, and he then installed the Linux version himself. How it would have failed was never actually tested.
- **One departure from the plan.** The live run was started through his Claude Code session instead of being typed by him. The run itself finished as normal. The gate was typed by him, and its record shows that.
- **What I did with it.** I compared his report against the README and recorded it in STRANGER-RUN.md, keeping his name in with his agreement (`1df968bc`, `21c74307`). His run led to changes in the README (`f88ba212`): the WSL `claude` check, the Linux account step, Python 3.11 on Ubuntu 26.04, the real time and output of the tests, and typing the live run and the gate yourself. No code, tests or records were changed.

His gate took 33 seconds from the saved view to the recorded decision. That lines up with finding 7: the gate records whatever decision a person makes, but it has no way of showing how carefully they read the screen.

**The demo.** `./run_demo.sh` ran on his machine without any changes, giving the same checks as my recorded run (`01d00034`), "the approval still counts", and June at 5/5 with 0 good rows flagged.

**The demo recording.** I made the recording in a throwaway clone so that nothing done for the camera would touch my real records. It runs 4 min 17 s and is narrated by me (the filename, link and SHA-256 are in the README). It took me several attempts to get it. In one of them, the plan check refused the planner's plan (`runs/2026-12-20_193439_demo`, in the demo copy), which was a genuine refusal caught live. The run shown in the recording cleared the pass line, and I approved it at the gate.


## 28. What I accepted, modified and rejected from Claude

**Accepted**

- The tests that Claude wrote from my contract, along with most of the code written to pass them.
- The seven typing fixes and the two "In version 1," prefixes on my contract, made because I asked for them.
- A number of suggested wordings that I kept unchanged: the Gap Account line about my conversations with Claude Code, the two additions to the plan, the line in the gates about the view's sha256, and some of the corrections to the transfer reflection.
- The advice to fix only finding 1 and to go with the narrow option.

**Modified**

- My version 2 cleaning rules, decisions and predictions, each one reworked after I asked Claude what was missing.
- The line in SOURCES.md about my contract: at first I wanted it to say I had made every fix, but I ended up going with the exact account.
- The driver's seat: I originally left Claude's section out, and later put it in.

**Rejected**

- The question about which Claude plan I'm on: "a misinterpretation, claude plan is not required".
- A separate "decisions and reasons" document, since the brief doesn't call for one.
- Putting version 2 on a separate branch, and pushing back my cut-off.
- An optional scripted case for a live refusal, as well as a local backup.
- Any reference, in commits or files, to the design name I had been using privately.
- Claude's advice that the stranger should type the commands himself. I decided he was allowed to use Claude Code.

**Claude's mistakes found during the project**

- Two problems in Claude's code: the code policy that could be bypassed, and the constants gap.
- A version of the controlled-failure story that was cleaner than what actually happened.
- The claim that "every piece tests first".
- Claude's first interpretation of who writes the tests.
- The line saying "Ethan ran every live run".

## 29. What I learned

- **Tests, not my own claims, determine how much I can trust code.** I wrote that `check_policy` blocked file reads without ever testing it, and that turned out to be the most serious finding in the review (finding 1). From now on, I'll give code to an agent under a contract and tests, not on faith.
- **A contract needs to be exact.** Mine stated that write_checks rejects any checks breaking the headroom rule, yet the code only looked at plain numbers (finding 3), and "close to the maximum" was never given a number.
- **Making a judgment at the gate means recording the reason right when I make it.** I approved yellow-v2-2 while deferring two runs that were much like it, and the log had no way of showing what set them apart (finding 8).
- **A control that goes unused is just for show.** I built the pause and the gate to give myself time to think, then spent roughly a minute at each gate after the first one (finding 7).
- **I understood the weak spots in the measurements better than the weak spots in my own claims.** Six of my eight predictions lined up with findings, but most of the ones I missed were about me: how I wrote up the controlled failure, how much time I gave each gate, and why I picked one run over another.
- **The clean copy is itself part of the test.** February's flagged trip and green's duplicate were failures of my cleaning rules, not just of the checks, and they're the reason version 2 exists.
- **Comparing claims with the records picks up what reading alone misses.** My README described the controlled failure more neatly than the records can back up (finding 4), and my documents drifted away from the records more than once (finding 9). Now, before I state something, I check it against the file that proves it.

## 30. Known limits (found during the project, deliberately not fixed)

Every one of these is laid out in the README's "Known limits" and in the audit note:

- a single month and a single sample: June is just one draw, and the 5/5 results hardly distinguish one run from another (finding 5);
- the headroom rule turned into a target, and only my gate criteria picked that up;
- the experiment isn't completely free of hints;
- the gate view I approved from was missing information (finding 2);
- limits written as expressions slip past the rule (finding 3);
- the report test has no way of catching a wrong cell (finding 6);
- the length of the pause isn't recorded, and I hardly made use of the controls (finding 7);
- budget stops are only partly enforced (finding 11);
- the gate and "scored once" guard against accidents, but not against someone sitting at the keyboard (finding 12);
- I appear as the author on every commit, and Claude's commits are identified by their co-author line;
- both of the agents are Claude.
