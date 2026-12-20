# PROJECT-BRIEF — OPT Countdown (final project film)

Saloni Mathure · INFO 7375 Fall 2026 · written 2026-11-23. This updates my October pitch brief (`../final-project-film/PROJECT-BRIEF.md`) and is organised in the film's four parts.

## 1. Executive summary

OPT Countdown is an agent for international students on F-1 OPT. You give it your OPT dates and a list of job postings. For each posting it answers **apply**, **network first**, **skip**, or **blocked**, and it shows the evidence behind every answer. It matters because post-completion OPT allows only 90 days without a job, and a job list that is wrong or out of date spends those days. The agent never applies or sends anything, and a person signs off on every answer.

## 2. Introduction: what others have done

I checked these tools on 2026-11-23 (details and links: `evidence/prior-work-2026-11-23.md`).

- **Employer lookups:** USCIS H-1B Employer Data Hub, MyVisaJobs, H1BGrader, h1bdata.info, Interstride, GoinGlobal. They answer "has this company sponsored before?" That question is about the company, not the posting.
- **Posting readers:** Jobright labels postings that say they sponsor. VisaCheck, a LinkedIn extension, flags postings that say they won't.
- **The clock:** SEVIS counts unemployment days, but it is not connected to any job search.

None of the tools I could confirm checks whether a posting is still open, or compares the hiring time with the student's days left. My own runs show why this matters:

- EverQuote has 56 H-1B approvals at 100%, yet its Data Scientist posting says "not eligible for immigration sponsorship" (checked 2026-10-21).
- My only Apply from 2026-10-03, at Formlabs, returned 404 eighteen days later.

## 3. Methods

**The agent.**

| Part | What it is | Status |
|---|---|---|
| Loop | It takes one posting at a time. It observes (fetches dated posting evidence), decides (fixed gates plus the shared scorer), and records each value with its source label. | gates exist in v0.2; the explicit loop is planned |
| Tools + permission policy | Read Greenhouse's public job API and the local H-1B file, and write only to its own output folder. It cannot apply, email or log in, and this is enforced in code. | read-only by construction today; the in-code policy is planned |
| Memory / state | The dated evidence file. Evidence older than 2 days blocks a posting. | exists (v0.2) |
| Stop | The list is done, the request budget is spent, or the clock is out (it then never starts). It never stops because a model said it was done. | clock stop exists (gate G1); budget planned |
| Human gate | I read the report and sign it. The sign-off is bound to a hash of the exact report I saw, so it stops counting if the report changes. | G4 sign-off exists; hash binding planned |

**Data.**

- Postings: Greenhouse public job API (no key).
- Sponsorship history: the 80 Days to Stay H-1B file in the Reallocation Engine. A USCIS Data Hub extract is planned.
- Student: fictional persona.
- Hiring times: my own guesses, labelled `your-input`.
- Fit values: proposed by Claude ahead of time, labelled `model-judgment`, reviewed by me.

**Steps.**

1. Move it into its own repository.
2. Write the contract and the tests before Claude Code writes any code.
3. Build the loop and the permission policy.
4. Add the signed human gate.
5. Add a minimum-experience rule, and flag answers that flip if a hiring guess moves ±15 days.
6. Label the evaluation set.
7. Have a stranger run it from the README.

**Resources.**

- Have: Node 20 on my laptop, the free Greenhouse API, and Claude Code access for building.
- Not needed: no model call at run time, so no token credits.
- Don't have: real time-to-hire data. It stays a labelled guess.

## 4. Evaluation

**The labelled set.** I will hand-label 40 real postings. For each one I record three things: is it still open, does it refuse sponsorship, and what the right answer is. I will use 20 for building. The other 20 are held out: I set them aside before tuning anything and run them only at the end.

**The pass bar (on the 20 held-out postings):**

- **Zero unsafe answers.** It fails if any posting that is closed, or refuses sponsorship, gets Apply or network first.
- **Agreement.** It must match my labels on "still open" and on "refuses sponsorship" at least 18 times out of 20.

If it meets both, it worked. If it misses either, it didn't, and I will report that.

**Deliberate failures.** I will break it on purpose in at least five ways: stale evidence, a closed posting, a posting that refuses sponsorship, a company with no record, and a clock that has run out. One failure is already known: the shared scorer said Apply (0.341) to a role with fit 0 at a strong sponsor (break attempt B6, 2026-10-21). I will trigger it on purpose, show the check that catches it, and show the fix (the experience rule).

**Limits.** Twenty held-out postings from Boston-area Greenhouse boards is a small sample. This will not show that the tool helps anyone get hired. It shows how often the tool is wrong, in a way someone else can check.

---

## Exists today (I can show it)

- opt-countdown v0.2 in the Reallocation Engine. It is on branch `mode/salonimathure20-opt-countdown`, in commits `45bfdb8` (live run on 12 Massachusetts Greenhouse postings, 2026-10-21) and `d9a6a5a` (my G4 sign-off).
- **Re-run 2026-11-23** (offline, from the saved evidence): 20/20 tests pass. The run gave Apply 0 · network first 1 · Skip 9 · refused sponsorship 1 · blocked 1. The independent verifier reported 36 checks, all agreeing. Output: `evidence/rerun-2026-11-23.txt`.
- Six break attempts from 2026-10-21, including the known B6 scorer failure.

## Will exist (planned, not built)

- A standalone repository with the explicit loop, the request budget, an in-code permission policy, and a hash-bound human gate.
- The experience rule and the ±15-day flip flag.
- A 40-posting labelled set (20 dev, 20 held-out) and an evaluation log against the pass bar above.
- At least five deliberate failures, one triggered and recovered on camera, and the stranger run.
