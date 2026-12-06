# FRICTIONAL - JS4

## 2026-12-05 (retrospective)

**The plan review and the counterexample.**
The most useful counterexample was a successful response with an empty listing. Counting the downloaded file again could agree perfectly and still support the wrong conclusion about the board. The review changed the plan: a suspect board keeps its previous memory, and the report carries the uncertainty. Acyclic steps were also not enough; inputs, permissions and retry budgets had to make the order executable.
[Facts: `PLAN.md`, "Check of Review 1", records agreement with the eight findings, including the qualified scope of finding 4. Its constructed Ashby counterexample uses HTTP 200 with `{"jobs": []}`; this is a plan counterexample, not an observed live outage. v2 adds the drop guard, verifies the memory candidate, binds the verdict to hashes, and accounts for retries in the 32-request budget.]

**What was accepted or changed from Claude.**
The recorded choices were to keep Early Bird, use two scoring schemes over the same boards, compare the saved November snapshot with a live run, and accept v2 after checking the review. The important change was to make the evidence apply to the state being written, as well as the summary being displayed. A correct summary would not make an unchecked memory write safe.
[Facts: these choices are recorded in `SOURCES.md` and the review check in `PLAN.md`. Claude drafted the plan and implementation. The review check explicitly qualified the empty-listing criticism: Greenhouse or Lever lookups can contradict listing absence.]

**A green suite still had gaps.**
The mutation check exposed a limit in treating a passing suite as sufficient evidence. Two deliberate breakages initially survived: skipping the note-quote check and committing without the hash-bound guard. Adding tests after those failures improved the suite, but those additions cannot be described as tests written before the code. The mutation baseline also mattered: an already failing suite could make every mutation look caught.
[Facts: `PLAN.md`, build log items 5-6, records the Windows lock-release bug, 25 subsequent store-test runs without failure, and the two initially missed mutations. `review/4-green-final.txt` records 80 passing tests; `review/3-mutation-checks.txt` records a passing baseline and 13 of 13 caught. These are saved results, not tests personally written or run by Vrajesh.]

**The planted error and the stop path.**
The useful part of the planted-error demonstration was seeing both outcomes. A wrong count was caught and rebuilt from the trace. When the wrong count was planted again, the run stopped and left memory unchanged. A warning would have been weaker evidence than showing that the failed check actually prevented the write.
[Facts: `results/planted-error-demo.txt` says the saved Figma file has 132 postings while the claim and its sentence say 99. Case 1 is FAIL, one summary rebuild, then PASS. Case 2 is FAIL twice, `verify-failed`, and an unchanged memory hash. This is a replay of saved files with stand-in 404 lookups, not a live run.]

**The premortem did not reproduce cleanly on the first attempt.**
The predicted problem was a lost update when two workers read the same version. The first naive attempt instead tore the file into invalid JSON. Serializing the naive writes isolated the predicted overwrite. Keeping that failed first attempt in the record matters because the final demonstration alone would hide how it was obtained.
[Facts: `results/premortem-triggered.txt` and `PLAN.md`, build log part 2, item 10, record the adjustment. In the saved naive result, A has 32 entries and B has 0, against an expected 32 and 570. The compare-and-swap writer rejects one stale write, retries after a re-read, and keeps all 602 entries with no duplicate ids. The handoff's statement that A's 32 entries were lost differs from this saved output; this log follows the output.]

**Fresh memory and weaker evidence.**
The two-day comparison showed why a recent memory version still needs evidence labels. Seven gone claims have a lookup 404; the other 921 rely on absence from a listing. The recount supports consistency between the saved files and memory. It cannot turn an unperformed lookup into evidence that a role closed.
[Facts: `results/two-day-diff.md` records 806 new and 928 gone: 7 `lookup-404`, 889 `weak:budget-spent`, and 32 `weak:no-endpoint`. `scripts/recount_by_hand.py` imports no `earlybird` code; `results/recount-by-hand.txt` agrees with memory v2 on all 9 boards, including Twitch's deliberate exception. This is scripted recomputation, despite the script's name, not a personal hand count. The seeded 2026-11-01 snapshot is documented as byte-identical to JS2's saved live fetch; JS4 replayed it offline, 34 days before the live comparison date.]

**The conservative guard has a cost.**
Twitch is the unresolved case. Holding its memory unchanged avoids treating a possibly incomplete listing as proof of removal, but it can also retain postings that really disappeared. The three 404 lookups point toward removals without resolving the whole board. The remaining question is how to distinguish a real change from a bad listing with more evidence.
[Facts: `PLAN.md`, build log part 2, item 9, records 53 current postings against 63 remembered, with 33 remembered ids absent. The threshold concerns missing remembered ids, not the net decrease of 10. The board is `suspect`, all 63 memories are untouched, and all 3 lookups answered 404. The guard may be a false positive.]

**A later fix does not validate an earlier run.**
The redirect finding reopened the network boundary after the runs. Checking the requested URL did not control where the default opener could follow a redirect. Refusing redirects strengthens the current implementation, but it cannot establish where the saved responses came from. That historical uncertainty needs to stay visible.
[Facts: `PLAN.md`, build log part 2, item 8, records the finding against `099bc66`, a failing redirect test followed by the fix, and mutation M13. The saved runs predate the fix, final response URLs were not logged, and the runs were not repeated. Whether any response was redirected remains unknown.]

**Two workers and the injection demonstration.**
The workers provide two views of the same text, so agreement between them is limited evidence. The injection demonstration supports a specific boundary: posting text stayed in the data path and did not change the tested verdicts or labels. It does not establish independent judgment or broad resistance to every possible hostile input.
[Facts: `results/injection-demo.txt` uses a clean control and two fictional seeded hostile postings, with no fetch. Verdicts and labels are identical across all three. The workers did not quote the hostile span; the script separately pushes it through the quote path to exercise the 300-character cap, control-character removal and fencing. Both workers are deterministic, and `earlybird/claims.py` shares patterns with `earlybird/rule.py`. The verifier has a separate code path but shares the author's understanding of the ATS formats (`evidence-matrix.md`).]

## 2026-12-06 (remaining work)

**What remains unresolved.**
The open technical limits are the unlooked-up gone claims, Twitch, redirects in the saved run, and shared assumptions between generator and verifier. The live sample also had no remote postings and only `insufficient` sponsorship labels, so those outcomes do not demonstrate the unexercised cases. The sign-off, the driver's seat wording, and whether the evidence is sufficient to rely on remain personal judgments.
[Facts: `SIGNOFF.md` leaves the by-hand account, "Not claiming", "Why I sign", and signature unfinished. At drafting, the worktree contains uncommitted changes; this log does not claim a commit, push, Canvas submission, or permission for late submission.]

## Traceability (compiled from saved files)

| What | Where |
|---|---|
| Plan before implementation; review and counterexample | `PLAN.md`: v1, Review 1 (`d8862c4`), Check of Review 1, v2 |
| Changes discovered during and after the build | `PLAN.md`: build log parts 1 and 2 |
| Tests before initial implementation; final saved suite | `review/1-red-before-code.txt`, `review/4-green-final.txt` |
| Checks of the checker, including redirect refusal | `review/3-mutation-checks.txt`, `tests/test_redirects.py` |
| Planted 99 versus 132; persistent failure blocks memory | `results/planted-error-demo.txt`, `tests/test_agent.py` |
| Lost update, torn first attempt, stale-write retry | `results/premortem-triggered.txt`, `results/stale-write-tests.txt`, `tests/test_workers.py` |
| Two-day diff and separate recount | `results/two-day-diff.md`, `results/recount-by-hand.txt`, `scripts/recount_by_hand.py` |
| Twitch held back; weak and confirmed gone claims | `reports/live-2026-12-05.json`, `results/memory-v2-after-live.json` |
| Fictional injection cases and quote-path exercise | `results/injection-demo.txt`, `scripts/injection_demo.py` |
| Independence limits and unexercised checks | `evidence-matrix.md`, `README.md` |
| Human and AI contributions; unfinished sign-off | `SOURCES.md`, `SIGNOFF.md` |
