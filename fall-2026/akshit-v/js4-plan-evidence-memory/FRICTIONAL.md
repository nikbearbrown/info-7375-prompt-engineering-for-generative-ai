# FRICTIONAL: Job-Search Agent 4

> **How this file was made:** Claude Code drafted the factual log in sections 1, 3 and 4 from our session on 2026-12-06 and checked it against the commits and files it cites. Section 2's reflections are mine, in my own words. Times are ET.

## 1. What I tried and what happened

- **The probes came before the plan.** Before writing PLAN.md, Claude made nine read-only requests to find out what the plan could rest on.
  - Greenhouse and Lever answer per posting (200 or 404). Ashby's per-posting endpoint answers 401.
  - The first Lever probe returned 404 for both postings. One more request showed that the endpoint works and that the posting really had closed. That became the first "fresh is not true" case.
- **The plan, then the review.**
  - I approved v1 as drafted and committed it alone (`d4d934b`).
  - A fresh Claude session reviewed it, seeing only the plan and the assignment's Step 1 list. It returned 8 criticisms, each a counterexample, and its full reply was committed before anything acted on it (`078cb35`).
  - **I verified 5 on the first pass and left C4, C7 and C8 unselected.** Claude pointed out that C8 (no day-1 memory) would block the first run. On a second look I accepted all three.
  - **C1 changed the plan the most.** v1's "write only if still at version N" was check-then-write, so the design meant to prevent my predicted failure would have caused it.
- **C8 mattered immediately.** The first `--run` refused to start: no memory, run S-1 first. S-1 then built memory v1 from the real 11-24 run: 714 entries, 609 live, all source hashes matching.
- **Day 2 was real.**
  - The live run on 12-06 found 109 new postings and 5 reappeared. 10 disappeared postings answered 404 at their own URL, and 72 more could not be checked.
  - Only Snowflake postings were kept (12), so the "live" check on new postings never ran on Greenhouse or Lever.
- **The checks found things.**
  - 8 remote claims failed. Every one was Claude saying "not stated" where the employer's field said remote or onsite: an incomplete reading, not a misreading.
  - Review criticism C4's rule fired on 2 real postings.
  - The planted error (77 changed to 134) was caught twice.
- **A later finding reopened two decisions (R1, R2).**
  - All 12 sponsorship claims were "does not say", and the plan's rule passed those without reading the text. The "no pay" claim was always cannot_check.
  - I chose to reopen and fix both. They were re-checked offline on the same inputs, and a sweep showed both new checks fail on real text.
  - The same sweep exposed that my pre-plan survey had missed Greenhouse pay: Figma uses an em dash. That was logged as a correction, without editing section 0.
- **The premortem and the real run differ.** The forced interleaving lost A's note under the naive write, and the protocol prevented it. In the real run, the workers never collided.
- **Claude's own mistakes, caught and fixed:**
  - A test expected the wrong liveness order. The code was right: ties sort by id.
  - The first premortem writer re-checked the version at write time, which would have hidden the race. It was rewritten as a true blind write before it ran.
  - Two counts in drafts were wrong: "24" recounted keys (actually 23), and a pay search that matched "401" inside "$401,709" during the review check.

## 2. What I checked, changed, or learned, and what is unresolved

**Checked:**
- **By me:** the eight criticisms, and the decisions listed in SOURCES.md.
- **By Claude:**
  - the 23 tests;
  - the second-method diff (identical on all three boards);
  - the recount;
  - every experiment.

**Changed:**
- PLAN.md v1 → v2, after the review;
- R1 and R2, after the run;
- the correction to section 0.

**Unresolved:**
- 72 vanished postings are unchecked.
- No live check of a new posting ran on Greenhouse or Lever.
- No real sponsorship or pay statement was tested.
- No real contention between the workers happened.
- Injection resistance rests on one session.

**What surprised me, and what I learned (my own words):**

____________

**What I would do differently next time (my own words):**

____________

## 3. What I accepted, modified, or rejected from Claude

| Item | Accepted, modified, or rejected | Where |
|---|---|---|
| PLAN.md v1 (sections 1–6) | accepted as drafted | `d4d934b` |
| A fresh Claude session as first reviewer | accepted (my choice of three options) | PLAN.md section 8 |
| Review criticisms C1, C2, C3, C5, C6 | accepted after verifying | PLAN.md section 8 |
| Review criticisms C4, C7, C8 | not selected at first; **accepted on a second pass** after Claude flagged that C8 would block the run | PLAN.md section 8 |
| Claude budget 30 → 31 (from C7) | accepted | PLAN.md section 5 |
| Reopening R1 and R2 | accepted, fix both (my choice of three options) | PLAN.md section 10 |
| Drafts of the documents | ____________ | git diff after this commit |

## 4. Traceability

| Commit | What it fixes in time |
|---|---|
| `d4d934b` | PLAN.md v1 alone, before review and before code |
| `078cb35` | the review, before any criticism was acted on |
| `56c0eb0` | PLAN.md v2, after review, before code |
| `ce42e93` | code + tests, before any run |
| `fbb76f8` | S0's refusal and memory v1 |
| `5464dcb` | the day-2 run, the planted error, the premortem, the injection test |
| `9a069bd` | R1/R2 reopened, and the section 0 correction |

- **Prompts:** `prompts/`, `review/reviewer_system_prompt.md`.
- **Tests:** `tests/`.
- **Raw results:** `out/` (runs, memory, notes, premortem, injection, experiments).
