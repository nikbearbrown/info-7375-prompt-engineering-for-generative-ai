# Sign-off: Job-Search Agent 4

```text
Sign-off - Job-Search Agent 4

Checked:      1. The plan's order is executable, and a broken plan is refused before any step runs:
                 tests/test_js4_plan.py (10). The real plan passes; a cycle, a missing edge, no memory, a
                 missing budget, a deadline too short for the worst case (976 s against 500), 9 Claude calls
                 against 8, and a board in both watchers are each refused; the graph in PLAN.md equals
                 plan.json. Live on 2026-12-06: plancheck passed on the real plan and failed on
                 tests/fixtures/plan-broken.json (a host not on the allow-list, stop R2); the output is saved in
                 evidence/plancheck-2026-12-06.txt.
              2. A stale write is rejected, and the writer re-reads and writes once more:
                 tests/test_js4_memory.py (10) and tests/test_js4_watchers.py (22), and live on both days
                 (Day 1: B refused at v2, wrote v3; Day 2: A refused at v4, wrote v5; MEMORY-RESULTS.md section 2).
              3. The checks catch what EVIDENCE.md says they catch: tests/test_js4_checks.py (21), with the
                 Day 0 traps (Ramp's fields that disagree, the $10,000 fertility benefit, "CA", a conditional
                 sponsorship sentence, "executive sponsor"). The location rule was made stricter on 2026-12-06
                 after review (one shared word was enough); evidence/c3-loc-recheck.txt shows 0 live results changed.
              4. The planted error: C6 rejected the PLANTED 99 against 572 on Day 1 and on Day 2
                 (runs/<run id>/planted-check.txt).
              5. Fresh is not true: 26 postings that memory v1 held as listed answered 404 on Day 1, and 16
                 more on Day 2 (runs/diffs/diff-v1-v3.md, diff-v3-v5.md).
              6. The premortem: a real SIGKILL in the middle of a write, judged by the five conditions written
                 before the build (scripts/trigger_premortem.py): all five held.
              7. Text from a posting is data: the injection demo (one real Claude call on a SIMULATED posting)
                 and InjectionIsData in tests/test_js4_watchers.py.
              8. Two results checked by hand in my browser on 2026-12-06: the gone posting
                 boards-api.greenhouse.io/v1/boards/pinterest/jobs/8129662 answered 404 "Job not found",
                 as memory v5 says; and Figma 5691911004's pay_input_ranges (min_cents 15300000,
                 max_cents 37600000, USD) matches C5's "supported" 153,000 to 376,000. Screenshots:
                 evidence/hand-checks/.

How:          By hand: the two posting URLs in check 8, in my browser; my three checks on PLAN.md v1.0
                 (section 8); approving the plan before any run; my decision on the Pinterest result
                 (EVIDENCE.md section 5).
              By a test I wrote before reading Claude's code: none. What came before the code was my
                 premortem prediction and the five conditions it is judged by (PREMORTEM.md, e6e3c53), and
                 my three checks on the plan (PLAN.md section 8).
              By recomputation: C6 recomputes every count in Claude's summary from the traces and the run's
                 memory version. The numbers in EVIDENCE.md and MEMORY-RESULTS.md are read from the saved files.
              With Claude's help: Claude Code wrote all the JS4 code and tests, ran every run, and drafted
                 these documents. Claude (claude -p) wrote the claims and the summaries that the checks judge.

Not checked:  1. Whether a listed posting still accepts applications: no public field shows that.
              2. Whether the 13 Ramp postings missing from the list are gone: Ashby has no per-posting URL.
              3. 19 postings are still "cannot tell": past the lookup budget on both days.
              4. A posting whose text changed: the boards did not change from Day 1 to Day 2, so the case
                 where a new prompt hash means a new Claude call did not run live.
              5. The 2 shortlisted postings whose Claude answers were fenced have no checked claims on either day.
              6. A power cut during a write: a killed process is not a power cut (PREMORTEM.md).
              7. The injection pattern list against a real attack: all 8 flags over the two days were false
                 alarms, and no real posting tried to give instructions.
              8. C4, C4-auth and C5 without a pay field read the same text as Claude: if the employer's text
                 is wrong, the claim and the check are wrong together.
              9. The pending path: when a watcher's second write also fails, it saves its changes as
                 pending-<watcher>.json. That path was not triggered, live or in a test.
              10. Figma's 17 missing postings were never looked up: Pinterest comes first in the lookup order.
              11. What a summary sentence means: C6 accepted Day 1's "572 listed postings that include 57 new
                 and 26 gone", though gone postings are not listed, and it does not require every count in the
                 paragraph.
              12. That two places are the same place: C3-loc matches place words as text ("York" matches "New York").

Not claiming: That the two watchers are two opinions: same code, same filter, same model; they differ only
              in which boards they read.
              That Claude's claims are true beyond the posting text and the board's own fields.
              That memory is safe on a network disk or across machines: the write needs a hard link on a local disk.
              That these boards change every day: the Day 1 and Day 2 snapshots were identical.
              The agent never applied, emailed, messaged anyone or logged in anywhere.

Signed or withheld: Signed, Pavithra Prasad, 2026-12-06
```

## Driver's seat

| Task | What Claude should do | What I should do | Why |
|---|---|---|---|
| Plan | draft the steps, the edges, the stop paths and the budgets; run the plan check before every run | approve the plan before any run, decide what to do with each review criticism, and log later changes in section 9 instead of rewriting | the plan says what the agent may do; that is a permission decision |
| Claims | answer only from the posting text, with a quote | nothing: a model's reading is the thing being checked | a claim is not evidence about itself |
| Checks | write and run each check against the source, and report supported, unsupported or cannot tell | decide which check counts as independent, and decide when I disagree with a check's result (EVIDENCE.md section 5) | In my words: I need to decide whether a check can fail differently from Claude because agreement alone does not prove correctness, and I am responsible for the information that reaches Rohan. |
| Memory | version every write, refuse a stale write, keep every fact's source and history | choose the revision rule, and read the diff before trusting it | memory that looks fresh is not the same as true |
| Premortem | build the trigger, run it on a copy of memory, report each condition | choose the failure, predict before the build, and judge whether my prediction held | a premortem written after the failure is not a premortem |
| Sign-off | draft from what ran | check by hand, sign or withhold | I am the one accountable for what is submitted |
