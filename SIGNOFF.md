# Sign-off — Job-Search Agent 4

**Checked:** which properties, by which of my own tests or runs

| Property | Test(s) or evidence |
|---|---|
| No cycles is not enough: each of the five "acyclic but not runnable" cases is refused | `tests/test_js4_plan.py`: a cycle, plus cases 1–5 planted into the real PLAN.md text |
| The permission tokens match PLAN.md §6a; a step can't read or write outside its tokens | `test_js4_tokens_match_plan_6a`, `test_tokens_cover_only_their_roots`, `test_runtime_guard_refuses_ungranted`; the runners check every path before each step |
| The JS4 ceilings match PLAN.md §10 | `test_js4_budgets_match_plan` |
| A stale write is rejected and shown; the worker re-reads and recomputes (not a resend); repeated contention stops | `tests/test_js4_memory.py`; SEEDED premortem, rule on (`out/seeded/premortem/rule_on/memory/writes.jsonl`) |
| Without the rule an update is silently lost, and the rule can't be switched off on the real memory | `test_rule_off_silently_loses_an_update`, `test_rule_off_is_refused_on_the_real_memory`; SEEDED premortem, rule off |
| A worker killed mid-write leaves `notes.json` intact (the old version), the lock held, no log line, and a stray temporary file; the version numbers stay continuous | SEEDED mid-write premortem: my 7 predictions, committed before the trigger (`aef1fa4`), all right (`out/seeded/premortem-midwrite/result.json`) |
| A dead lock holder is reported, not broken; only an approved clear removes it | `test_lock_of_a_dead_process_is_reported_not_broken`; SEEDED stale-lock case |
| Every remembered fact has a source, and memory never stores a bare "live" | `TestProvenance`; `memory.unsourced()` = 0 on the final real memory |
| JS2's retry rule, request counting (hops included) and the deadline rule | `tests/test_js4_collect.py` |
| Lookup URLs come only from the fixed templates | `test_ids_from_posting_text_are_refused` |
| The diff is exact; a first non-empty day is a baseline; a mass change is flagged, not recorded; dropped off is not gone | `tests/test_js4_pipeline.py`; on real data, the S5→S6 edge (every board's sets equal the recount) in `run_B.json` |
| A planted 99 is caught by key and the report is refused | `test_planted_99_is_caught_by_key_and_the_report_is_refused`; SEEDED planted run (99 vs 277) |
| Posting text is stored as data, never looked up when seeded, and escaped and flagged in the report | `test_report_escapes_and_flags_posting_text`; SEEDED injection run with a control (8/8) |
| Remote status: F3's remote reading against Lever's `workplaceType` (C3b, added after the runs) | `TestRemoteCheck`; `out/2026-12-06/c3b_remote.json`: 28 disagreements, 16 in the US, one shortlisted |
| The span checks read the text the filter read; board outcomes are checked | The regression tests written after the dry runs found them |
| The plan's edges hold on the real data | Run B's S0 and edges, `out/2026-12-06/run_B.json` |

**How:**
- **By hand (me):**
  - my decisions: the liveness budget, the premortem prediction, "new", the memory scope, 2a, the 50% (then 80%) threshold, 4a, 4b
    with c, 5a
  - my verdicts on the reviewer's 19 criticisms. I first accepted them after Claude checked the five claims about the repo. Then I
    opened each file and each v0.1 section myself and confirmed all 19, noting what I saw for each in PLAN.md §11. I found one slip:
    #7 cites line 34, but the refusal is on line 35
  - on 2026-12-06 I opened the lookup URLs myself:
    - the Zoox student Data Analyst posting answered `{"ok":false,"error":"Document not found"}`: gone, as recorded
    - Samsara 8141959 is live, titled "Senior Data Engineer" (retitled since Day 1), "Remote - US", base salary $99,365–$167,000, all
      as claimed
    - **reading that posting, I found a work-authorization sentence the C4 omission scan missed:** "All offers of employment are
      contingent upon an individual's ability to secure and maintain the legal right to work…". The scan's words ("sponsor", "work
      authorization", "authorized to work") don't include "right to work". Its `offices` field also says "Remote - SF Bay Area" while
      its location says "Remote - US"
    - the Tel Aviv posting (zoox b237c9f7…) says `"location": "Tel Aviv, IL"` and `"country": "IL"` (hybrid): Israel, which F3 read
      as Illinois, as C3 found. **Its `descriptionPlain` is empty while `description` holds the text**, and the agent reads only
      `descriptionPlain`. Counted afterwards: 40 Lever postings on Day 2 (11 Spotify, 29 Zoox) and 41 on Day 1 were filtered without
      their main description
  - I ran the check behind the review's counterexample (#11) in my own terminal: `323 289 147 46 % gone 113 new`, the same as Claude's
- **By a test written before Claude's code:**
  - each test commit came before the code it tests:
    - memory (`2eec7fc` → `f8d53a9`; one assertion about the saved-version format was changed with the code)
    - network actions and the collector (`52e288e` → `91bee6e`)
    - the workers and the claims (`464c1d4` → `f909e19`)
    - the two dry-run regressions (`f0d417a` → `933452f`, `4a32687` → `373e50b`). The first of these didn't reproduce the bug, and
      its fixture was corrected in the fix commit
  - **not** the plan checker: it and its tests were written in the same sitting (`9ea7c27`)
  - *Claude wrote all of these tests too. What makes them "before" is the commit order.*
- **By recomputation:**
  - every count in the report was recomputed from the raw bytes by a separate parser (C2a)
  - the edges were recomputed from the files in Run B
- **With Claude's help:**
  - all the code and the drafts of every document
  - the dry runs, the real runs and the SEEDED runs
  - checking the reviewer's claims

**Not checked:**
1. **Recovery after a crash.** A killed write leaves no log line and a stray temporary file labeled with the next version number. The
   mid-write premortem showed this gap, but no recovery or cleanup was built or tested.
2. **A real race between the two workers.** In the real runs their writes never overlapped, so the revision rule was exercised only by
   the SEEDED premortem and the tests, on one machine and one disk.
3. **Whether "live" means the job is still open for applications.** A 200 comes from the same ATS that lists the posting, so a job
   closed by the company but still served passes both.
4. **A dropped-off posting that is still live.** None turned up in the 19 looked up, so "list absence is not gone" is designed and
   tested, but not shown on real data.
5. **The 209 genuinely new postings, by hand.** The filter kept none of them, and I haven't labeled any. A miss there would be
   invisible.
6. **Location on Greenhouse (C3), and omissions beyond the 13 shortlisted postings (C4).** The scan's word list is incomplete: my own
   reading found "the legal right to work" in a posting the scan reported clean. The JS3 claim checker's "list of
   alternatives" bug is still unfixed.
7. **Years of experience and skills (C8).** These were checked in JS3 (3 of my 39 hand-checked labels were wrong), not in JS4.
8. **The 40 Lever postings whose description the filter never read** (empty `descriptionPlain`). The JS2 parser has the same gap, so
   JS3's results do too. Not fixed: the parser would change the filter's input after the real runs.
9. **How independent the span checks are:** after the dry-run fix, C4(a) and C5's span check share the filter's text cleaning.

**Not claiming:**
- that the plan is right, only that the checker found it runnable
- that the agent finds every relevant new job, or that a posting it keeps is worth applying to
- that 19 of 31 is a rate of stale memory: the sample was chosen
- that the two workers are two opinions: they share the filter, the diff, the store and the author
- that the review was independent of Claude in every way: it was a fresh session of the same model, and my verification used this
  session's checks

**Signed or withheld:** Withheld. Not yet signed; Ethan will sign after reading the evidence and doing the hand checks above.

---

## Driver's seat

| Part | What Claude should do | What I should do | Why that part stays mine |
|---|---|---|---|
| **The plan** | Draft it from my decisions; make it machine-checkable; check it for runnability; log what it finds | Make each decision; choose the reviewer; rule on every criticism; pick the counterexample | A plan says what I am willing to let run, and with what limits |
| **Budgets and permissions** | Enforce them in code and fail a test when the config drifts from the plan | Set every ceiling and approve every permission change (§6a) | A ceiling is a promise about cost and reach that I answer for |
| **Memory** | Version it, reject stale writes, attach a source to every fact | Decide what memory holds and what "new" means | What counts as new decides what I see |
| **The checks** | Build checks on different signals from the generators, and run them | **Decide which check counts as independent** | See below |
| **Acting on the report** | Never apply; quote posting text as data | Read the report and decide what to apply to | It's my application and my time |

**Why the call on which checks are independent stays with me:** whether a check "fails differently" from the thing it checks comes down
to how the two could break in the same way, and that's not something a test can answer. Claude wrote both the generators and the checks,
so if Claude labels its own check independent, it's marking its own homework. In this assignment, checks that seemed independent
sometimes turned out not to be: the span check looked separate until the dry run showed it reads the filter's own cleaned-up text, and
the two workers look like two opinions but share every single line of the diff. The strongest evidence came from checking things by
hand. When I read postings myself, I found a "legal right to work" sentence the omission scan missed and 40 Lever postings the filter
judged without their description. No check was even looking for either of them. And if I trust the wrong check, I'm the one who pays
for it, not Claude: a posting wrongly marked "live" or "new" means a wasted application, and one wrongly dropped is a job I never get to
see. Choosing which checks count is choosing what I'm prepared to rely on, so that decision has to stay mine.
