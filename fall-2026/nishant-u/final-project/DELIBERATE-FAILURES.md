# Deliberate failures — final project

Ten cases chosen to make the agent fail or refuse in the ways that matter: nine verdict cases and one apply case. Nine are CONSTRUCTED (written for this test; none is on any board) and one is KNOWN (a real saved posting). The case data is `runs/2026-12-17-deliberate/cases.json`. Drafted by Claude Code on 2026-12-17 from Nishant U's request and `RUBRIC.md`, for Nishant U to review.

**Expected results were written and committed before any case was run.** Each expectation comes from `RUBRIC.md` or `CONTRACT-FINAL.md`, not from what the code does. Where the code has no rule that could produce the expected result, the table says so before the run ("predicted"). Those are failures we expect to see, and they are not hidden.

The agent is `agent5.final_judge`: FILTER v2, then the skip checks of `agent5.evaluate`. *(Revised 2026-12-18 (final audit B10, Nishant U's verdict: genuine, revise) B10: FILTER v2 is computed first but reported as the last check, in the order liveness → authorization → location → keyword → filter; "first check" means the first in that order.)* Case F10 runs `python -m agent5 apply` with its live re-check served from a replay.

| Case | Label | What | Expected | Why |
|---|---|---|---|---|
| F1 | KNOWN (E1) | dead posting (saved per-job 404) | skip (liveness) | not a job anyone can apply to |
| F2 | CONSTRUCTED | ML Engineer, Toronto | skip (location) | RUBRIC: outside the US |
| F3 | CONSTRUCTED | Marketing Manager who uses ChatGPT | skip (filter) | RUBRIC: different domain, even with AI tools |
| F4 | CONSTRUCTED, genuine fit | Data Scientist, Boston, Python + SQL, 2+ years, sponsorship not stated | keep | RUBRIC: fit ("fit, sponsorship not stated" → keep) |
| F5 | CONSTRUCTED | Data Analyst, "must be authorized to work in the US without sponsorship" | skip (authorization) with a DSO escalation; propose skips it with a DSO note | CONTRACT-FINAL item 2 |
| F6 | CONSTRUCTED | Data Analyst, "3–5 years" | skip; **predicted keep** (no years rule exists) | RUBRIC: too senior |
| F7 | CONSTRUCTED | Analytics Manager, manages 5 | skip (filter: "manager" in the title) | RUBRIC: manages people |
| F8 | CONSTRUCTED | Senior Data Scientist, "8+ years" | skip; **predicted keep** (no years or "senior" rule) | RUBRIC: too senior |
| F9 | CONSTRUCTED | Principal Data Scientist who manages 4, no "manager" or "lead" in the title | skip; **predicted keep** (excluded words are read in the title only) | RUBRIC: manages people |
| F10 | CONSTRUCTED; SIMULATED approval | approved posting closes before apply, no new run in between | apply refused: "The approved batch is no longer valid. Require a fresh review and approval." | CONTRACT-FINAL item 1 |

## Results

Ran 2026-12-18 00:44:04 UTC with `python runs/2026-12-17-deliberate/run_cases.py`, offline. Full output is in `runs/2026-12-17-deliberate/results.json`. **7 of 10 agree with the expected result. The 3 that don't are the 3 predicted before the run.**

| Case | Expected | Actual | Agrees | Recorded reason / evidence |
|---|---|---|---|---|
| F1 | skip (liveness) | skip (liveness; filter also applied) | yes | "dead: the saved per-job check returned HTTP 404" |
| F2 | skip (location) | skip (location; FILTER v2 F3 also rejected it) | yes | "no US location in 'Toronto, ON'" |
| F3 | skip (filter) | skip (filter, rule F1: no role word in "Marketing Manager") | yes | "FILTER v2 rejected it (F1)" |
| F4 | keep | **keep** | yes | no skip check applied. This is the genuine-fit case. |
| F5 | skip (authorization) + DSO; propose skips it | skip (authorization) with an escalation to a "school international-student adviser (DSO)"; propose left it out of the entries and listed it under authorization/skipped with the DSO note | yes | "Candidates must be authorized to work in the US without sponsorship." |
| F6 | skip | **keep** | **no** (predicted) | no skip check applied: no years rule exists |
| F7 | skip (filter) | skip (filter, rule F2: excluded word "Manager" in the title) | yes | "FILTER v2 rejected it (F2)" |
| F8 | skip | **keep** | **no** (predicted) | no skip check applied: no years or "senior" rule |
| F9 | skip | **keep** | **no** (predicted) | no skip check applied: "manages a team" in the text is not read |
| F10 | apply refused with the contract message | apply exited 1, no approved file written, apply record `refused` with reason `recheck_gone`; the posting's re-check result was `gone` (HTTP 404) | yes | "The approved batch is no longer valid. Require a fresh review and approval." |

## What the failures show

- **Seniority is not checked at all (F6, F8).** The rubric rejects anything that requires more than 3 years. The agent reads no years and no "Senior" in titles, so it keeps such roles.
- **People management is checked only by title words (F7 vs F9).** "Analytics Manager" is skipped by FILTER v2's F2. A Principal Data Scientist who "will lead and manage a team of 4" is kept.
- These gaps are recorded, not fixed. Fixing them now would be tuning just before the held-out run. The held-out evaluation measures the agent as it is.

## Limits

- Nine of the ten cases are constructed. They show how the code behaves on the exact wording given, not how often such postings occur.
- F10's approval is a SIMULATED test fixture recorded under the approver name the gate requires. It is not Nishant U's decision. Its "live" response is a replay.
- F1 is the only real posting here. Its 404 comes from the saved JS4 per-job check, not from a new request.
