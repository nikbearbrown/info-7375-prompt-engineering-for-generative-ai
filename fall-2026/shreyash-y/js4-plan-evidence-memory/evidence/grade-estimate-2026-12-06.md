# A grade estimate of commit 13ed797, by a Claude Code helper agent (2026-12-06)

Shreyash asked for his work to be graded while he wrote his Frictional entries. Claude Code launched a
helper agent (a subagent, `claude-opus-5-5`) to grade the folder as the TA would. It was given the brief,
the rubric, and the TA's JS2 feedback for calibration, and it worked on copies in the session's
scratchpad. It ran for 1,365 s and finished on 2026-12-06 in the evening (EST). This is an estimate by
Claude, not the TA's grade. The report is copied below unedited. What was done about it is in
FRICTIONAL.md, Part 2, entry 19.

---

**JS4 grade estimate at 13ed797: 96/100.** Everything below was run on copies in the scratchpad. The repo is untouched (`git status` is clean).

**What I checked**
- **Commit order holds.** PLAN v1 `ef600c7` (15:21:20) came before the first tests (`0970d5f`, 17:09), the first js4/ code (`ba5fa43`, 17:12) and Day 1 (`0eed65b`, 17:28). `plan/PLAN-v1.md` has the same sha256 as ef600c7's PLAN.md. The Day 3 predictions (`a63b7d5`, 19:22:28 EST) came before the Day 3 trace starts (00:22:35Z, which is 19:22:35 EST).
- **Notes and plan pass.** `notes verify` says "7 versions … chain and labels OK". `notes diff 2 4` and `notes diff 4 6` are byte-identical to the evidence files. `check-plan` reports ok and acyclic.
- **Planted errors fail as documented.**
  - Day 1, 178→99: exit 1, with 2 findings for the JSON copy and 1 for the Markdown copy.
  - Day 2, pay changed to $99,000: exit 1.
  - The real reports: exit 0.
  - A pay number planted in `report.md` alone is also caught.
- **The suite is flaky.** It printed 274 tests, OK in 15 of 17 runs. Two runs FAILED on `test_js4_store.Race.test_T3_…` after a 30 s hang. Running only `tests.test_js4_store` also failed 2 of 12 times.
- **The zip matches.** It equals `git archive` of the folder at 13ed797; its zip comment is 13ed797e…, and `diff -rq` is clean. The fork branch and PR 74 both point at 13ed797. All 488 PR files are inside the folder.

| Component | Score | Evidence | To earn the full points |
|---|---|---|---|
| Plan | **13.5/14** | Written before any code or run. Acyclic and runnable in both modes. F1 reproduces on the frozen v1. E1–E11 each have a test command (PLAN.md:258–270). R1–R8 cover stops and refusals (:286–317). v2.2 logs the decision a later finding reopened (:573). **Deduction:** 10 of 12 criticisms were checked only by Claude Code (:530–538). Your four review decisions were the "(Recommended)" options. The readings of your F1 and F2 runs are Claude Code's ("he has not yet added a sentence of his own", commands file, run 2). Your v2.2 approval reason, "do not change how the watchers run" (:23), is contradicted by the note beneath it: 469f417 changed the watcher code. | To earn the full 14: a dated line in your own words for F1, F2 and one more finding you check yourself, saying what you ran and what it showed; and a true reason for approving v2.2. |
| Tool evidence matrix | **14/14** | EVIDENCE.md:16–23 covers all five claims plus the counts. Each row says what the check catches, why it fails differently from the producer, and what a pass does not establish. Checks ran on three days, and both planted errors were caught. §5 says plainly that the checks share the source, the bytes and the author with the producers. | — |
| Memory | **14/14** | Seven hash-chained versions. Two stale writes were rejected: one forced on Day 1, one natural on Day 3 (`attempts/*rejected-stale.json`, base 0 against existing 1, and base 4 against existing 5). The two-day diffs are present. 13 fresh-is-not-true 404s on Day 2, one of which you re-asked yourself a day later (run 11). Every fact is labeled (MEMORY.md:76–102). No deduction, but Day 3's "15 more" counts `lever:palantir:91117724`, which v0004 held as not-listed (Day 3 report.md:76, under the heading "the notes said listed"). It is 14. | — |
| Two workers and premortem | **11.5/12** | The premortem is in your words in v1, before any code. It was then triggered three ways: T1 on the real notes (one rejection, and v0002 holds all 637 postings), T2 against the wrong store (302 postings lost, E9 halted), and T3 (the duplicate watcher withdrew). Your "Not independent" came before Claude Code's analysis, and the timing is disclosed (WATCHERS.md:16–24). The planted injection, run against a control, changed only itself. **Deduction:** the T3 test is flaky. Both workers are named A, so their barrier files, `ready-A-<monotonic_ns>` (tests/js4_race_worker.py:34; js4/watcher.py:268 has the same pattern), can end up with the same name. Both then wait 30 s and exit 3. This happened in 10 of 48 standalone races. README promises "274 tests, OK". | To earn the full 12: make the file name unique per process (add `os.getpid()`), and log the fix. With that change, 0 of 30 races failed. |
| Sign-off and driver's seat | **5.5/6** | Six real Not-checked items (README:264–272). Your own checks are kept separate from Claude Code's tests. You signed only after running your checks (:275–282). **Deduction:** the driver's seat makes deciding which checks are independent your job, and points to "EVIDENCE.md; the 'establishes' column" (:290) as the evidence. Claude Code drafted that file (EVIDENCE.md:3). No file records you making that call for any claim, and your paragraph (:297) names no check. | To earn the full 6: for each of the five claims, one line in your words saying which check you count as independent of its producer and why, or why not (location and sponsorship read the same text). Point the table at those lines. |
| Frictional: specific, honest accounts | **2.5/3** | Your own words are four general sentences (FRICTIONAL.md:18). The specific, timed account of your checks (lines 20–41) is Claude Code's, written in the third person. | To earn the full 10: dated entries in your own words, each with your attempt and expectation, the result (run number or commit), what you accepted, changed or rejected from Claude, and what is still open. This is the same feedback as on JS2. |
| Frictional: checked, learned, unresolved | **2.5/3** | Your unresolved question is real. What you checked is not described in your words. | (as above) |
| Frictional: accepted, modified, rejected | **1.5/2** | One sentence. Nothing on accepting all 12 findings, on Claude Code's one-liner that failed twice, or on the Day 3 prediction that missed. | (as above) |
| Frictional: traceability | **2/2** | Runs, commits and files are linked throughout. | — |
| GitHub posting | **10/10** (4/3/3) | The correct folder, PR 74 and no caches. Canvas: I cannot see it, so the 3 assumes your one comment names 13ed797, the folder link and PR 74. What you submit matches what is posted. | — |
| Relative Quartile | **19/20**, top 25% | Specificity 5. Real improvement 5. Understanding 4: the mechanisms are explained well, but almost entirely in Claude Code's words, and the v2.2 approval reason is wrong. Evidence 5. Honesty about verification 5: every check says who ran it. Usability 4: the start-here block is stale (it says "five versions"; there are seven), the run table is out of time order, and the folder is 85 MB in 488 files. | Explain one mechanism in your own words (for example, why F1's plan was acyclic but could not run). Fix the stale lines. |

**Total: 58.5 + 8.5 + 10 + 19 = 96.**

**Overall (TA voice):** What worked: this is about as thoroughly evidenced as a JS4 gets. The plan was written, reviewed by a fresh session and committed before any code. The counterexample is a test run on the frozen v1, and every edge has a command. The memory shows two stale writes rejected, one forced and one natural, and every fact can be traced to its bytes. Your premortem and your Day 3 predictions were committed before the runs, and you re-checked the key results yourself, including two endpoints by curl. What holds the score back is the same as on JS2: little of the text is yours. You verified 2 of the 12 review findings and wrote no conclusion of your own. The decision of which checks count as independent is claimed as yours but never recorded. Your Frictional is four sentences. One test also fails intermittently.

**What the 3–4 Frictional entries should change**
- **Frictional:** likely 8.5 → 9.5, or 10 if every entry has all five parts with links.
- **Plan:** if one entry gives your own conclusions on F1 and F2, and PLAN.md §12 points to it, the plan's 0.5 comes back.
- **Relative Quartile:** if an entry explains a mechanism in your words (for example, why prediction 3 missed), understanding can go 4 → 5, and the score to 20.
- **Retrospective entries:** an entry written on 12-06 about an earlier day should say when it was written.
- **The final hash will change.** Rebuild the zip from the new commit, push it, and put the new hash in the single Canvas comment. Otherwise GitHub's 3 + 3 are at risk.

**The three changes worth the most, in order**
1. **The Frictional entries: +1 to +1.5.** They must be in his words. Claude Code can only add the links he names.
2. **His own verification and independence calls: +1 (0.5 on the plan, 0.5 on the driver's seat).**
   - Dated lines for F1, F2 and one finding he checks himself. For example, F8: change one byte of a saved 11-25 file in a scratch copy, then run `check-plan --seeded`.
   - A true reason for approving v2.2.
   - The five per-claim independence lines.

   These need his words and actions. Claude Code can prepare the commands, not the conclusions.
3. **Claude Code's fixes: +0.5, and they protect the usability score.**
   - Add `os.getpid()` to the barrier file name in both files.
   - Correct the stale lines: "seven versions"; 14, not 15; SOURCES.md's missing Day 3 lookups; inputs row 15.
   - Log the fixes in Part 2.

   Then he should re-run the suite himself on the new commit, because his record says he checked the final code. Any change to the sign-off text, such as its now-stale "not yet re-run by Shreyash", needs him to re-sign.

My test logs and scripts are in /private/tmp/claude-501/-Users-shreyashyadav-Github/99bb9348-850a-456f-82cf-45aa54dca089/scratchpad/grade/ (for example, suite-loop-1.txt holds the T3 failure).
