# Review 1: a fresh Claude Code subagent, of PLAN.md v1.0

Reviewed version: review/PLAN-v1.0-as-reviewed.md (sha256 prefix 69f2d4cf2eaf004e).
A separate Claude Code subagent with no part in writing the plan was given the plan, the brief, chapters 13 to 15 and read access to my JS1 to JS4 folders, and asked for a strict TA-style review (2026-12-12, returned 2026-12-12T17:55:21.069Z). It shares a model with the Claude Code that drafted the plan, so it is not fully independent.
The text below is its report as returned. My response to each point is in review/RESPONSES.md.

---

**Review of PLAN.md v1.0 (sha256 69f2d4cf2eaf004e…)**

**What I checked against the files.** These claims are correct:
- Posting 7838591 was in the 2026-11-25 Pinterest list, is missing from the 12-05 list, and its lookup answered 404 at 2026-12-05T23:18Z.
- state.v5.json marks 42 postings gone out of 646: 26 on 12-05 and 16 on 12-07.
- The budgets (10 / 20 / 9 / 1060 s) match config/budgets.json and the JS4 PLAN.
- Commit f7b22a6 exists (it is a merge commit), and state.v5 is the Day 2 memory.

**Criticisms**

1. **Must fix. §3, §7, P8: the drill cannot run as written.** JS4 `--replay` reads `trace-A.jsonl` and looks for `S2` rows (js4 agent4/watcher.py:155-168). The Nov 25 run has only a JS3 `trace.jsonl`, whose steps are numbers. The JS4 code, copied unchanged as §3 promises, will crash on it. Change: plan the REPLAY adapter, or a labelled constructed trace file, as new tested code outside the MANIFEST.

2. **Must fix. §7, §8: which check catches the failure is undefined.**
   - If expiry counts 48 h from the Nov 25 fetch, the expiry rule refuses the proposal before the independent check runs (that is P7's order).
   - If expiry counts from replay time, stale data passes with a fresh clock. That is a hole in the gate.
   - The plan should also state the actual mechanism. A REPLAY run makes no lookups (watcher.py:173), so C1 falls back to "in a board list" and reports SUPPORTED.
   - Change: use the source `fetched_at` as the time basis. Order or stage the drill so the independent check is seen catching it. Write the expected C1 result and check output in PREDICTIONS.md.

3. **Must fix. §1, §8: liveness for Ashby.** Ashby has no per-posting URL (JS4 PLAN S5; checks.py:43). Three of the eight Day 2 shortlist postings are Ramp (Ashby). "One request per proposed posting" and "an independent check confirms that each posting is still open" are impossible for them. Re-fetching the list uses the same source the agent used. Change: say so; have the gate defer Ashby items or label them list-only; list it under Not checked. This sentence is also your ready-made orphan claim for Part 4.

4. **Must fix: the live check is not independent yet.** JS4's C1 already GETs the same Greenhouse and Lever posting URLs during the run. If the release check reuses `classify_lookup`, that is the "shared-check dependence" failure in ch15. Change: write it as separate code with no agent4 imports, and add a second route (board-list membership). State that the independence is in time and code, not in source.

5. **Must fix. P6: escalate is never shown.** §5 names it, but P6 allows only approve, refuse or defer, and rubric item 1.3 needs each one shown. Change: name a real escalate case, such as a C4 sponsorship "cannot tell" or an ambiguous "CA" location, and name who it goes to. Rohan is fictional, so the record should say the escalation stays open and who owns it.

6. **Must fix. PREDICTIONS.md is all placeholders.** §7 says the predictions "are in PREDICTIONS.md", which is not true today. Fill it in and commit it alone before P1. Add ch13's dated sentence: what you would see if the gate approved something it should not.

7. **Should fix. §6: the evaluation set and the skip rate.**
   - (a) The "2+ vs 3+ years" pair is not on the filter's boundary. Filter v1.1 has `max_years: 5` (change B), so both versions are kept. Use 4+ vs 5+, or state that the expected result follows your rule, not the filter's.
   - (b) The live skip rate is trivially high. On Day 2 the filter kept 14 of 572, before the cap of 4 per watcher. Report the count the filter kept, not the capped shortlist.
   - (c) Ch13 (around line 236) warns against turning a few constructed cases into a percentage. Report cases by name.
   - (d) Name which component must skip each case. The filter cannot skip a dead posting.
   - (e) Cases picked after watching the agent are accommodation, not evaluation (ch13 line 62). Draw some from your JS3 audit held-out labels.
   - Figma 5802956004 (Support Engineer) is on the live shortlist. Use it as your real refusal.

8. **Should fix. §5: fingerprint content and batches.**
   - Name the fingerprinted fields: key, URL, title, location, score, C1–C6, sha256 of the raw list, filter version, MANIFEST hash, memory version.
   - Bind them to what the terminal actually displays (ch13 line 246).
   - Define per-batch fingerprints, and what gets written when batch 1 is approved and batch 2 is deferred.
   - At release, write from the fingerprinted JSON and read the file back.
   - Show one changed posting invalidating a real L1 approval, not only a unit test (rubric 1.2).

9. **Should fix. §10: the approval claim goes too far.** "Cannot be given on my behalf" is not something a typed name or terminal check can establish (ch13 lines 125 and 215). Say "listed, not authenticated." Log timestamps and review time per batch. Keep the approver list where the agent cannot write.

10. **Should fix: your own tests.** If Claude drafts both the code and the tests, the sign-off's "a test I wrote before reading Claude's code" is empty. Write these predicate tests yourself and commit them before P3:
    - one changed posting;
    - 1 second past expiry;
    - "no" approving;
    - the same approval used twice;
    - a fingerprint over only some fields.

11. **Should fix. P1: the register has no outline.** It is missing:
    - which real policy sets the labels;
    - the `claude -p` data flow to Anthropic (JS4 PLAN line 19), which is also missing from §2's scope;
    - a pause mechanism, tested;
    - a contest route for an affected person;
    - "Rohan is simulated, so no consent";
    - the real people involved (you, the reviewer).

12. **Should fix. P9, P10: packet and audit note.**
    - There is no map of the ten documents to files.
    - JS1 ACTION-SURFACES.md compares three Claude surfaces. It is not this agent's action-surface map.
    - Open every link yourself and record it with a date.
    - P10 leaves out your three predicted findings, written before the review, and the Gap Account. If the reviewer is Claude, record the blind spot it shares with the model that drafted the work.

13. **Should fix. P8: the recovery is unspecified.** Say what changes, show the new proposal going back through the gate, who reviewed it, and how it compares with the failure. Use ch15's 8-item casebook. Show the live memory sha256 unchanged after the drill.

14. **Should fix. P11: submission and time.** There is no step for the zip, the push, the commit hash and Canvas (10 points). Writing FRICTIONAL only at the end weakens traceability. There is no time budget or cut list for about 34 hours.

15. **Minor.**
    - "G1–G4, threshold 4" cites JS3 FILTER.md, but the agent runs filter v1.1.
    - The posting's exact title ends in "(USA)".
    - "Postings close quickly" needs its denominator (42 of 646).
    - §9 treats an independent-check disagreement as a reason to replan, but that disagreement is the gate working.
    - §1 and §5 use present tense for code that is not built yet.

**Verdict: approve with changes.**

**The 3 changes that matter most:**
1. Make the drill runnable, and fix the time basis and ordering so the independent check, built as separate code, is what catches it (items 1, 2, 4).
2. Correct the Ashby liveness claim and use it as the orphan claim (item 3).
3. Add a real escalate case, fill in PREDICTIONS.md, and write the key predicate tests yourself first (items 5, 6, 10).

**Likely deduction as written:**
- Implementation: −9 to −14 of 60. Part 1 about −3, Part 2 about −2, Part 3 −2 to −4 (up to −9 if the drill never runs), Part 4 −2 to −3, Part 6 about −1.
- Frictional and GitHub: −2 to −4.
- Relative Quartile: likely the 10–15 band.
- Total: about 72–80 out of 100.
