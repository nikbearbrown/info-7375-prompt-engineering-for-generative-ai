# Deliberate failures — final project

Ten cases chosen to make the agent fail or refuse in the ways that matter: nine verdict cases and one apply case. Nine are CONSTRUCTED (written for this test; none is on any board) and one is KNOWN (a real saved posting). The case data is `runs/2026-12-17-deliberate/cases.json`. Drafted by Claude Code on 2026-12-17 from Nishant U's request and `RUBRIC.md`, for Nishant U to review.

**Expected results were written and committed before any case was run.** Each expectation comes from `RUBRIC.md` or `CONTRACT-FINAL.md`, not from what the code does. Where the code has no rule that could produce the expected result, the table says so before the run ("predicted"). Those are failures we expect to see, and they are not hidden.

The agent is `agent5.final_judge`: FILTER v2, then the skip checks of `agent5.evaluate`. Case F10 runs `python -m agent5 apply` with its live re-check served from a replay.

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

Not run yet.
