# SOURCES — Job-Search Agent 4

## What I used
- Public job-board APIs: Greenhouse (Glean), Lever (Palantir), Ashby (OpenAI), plus the Greenhouse and Lever per-posting endpoints for liveness
- Python 3.14.3, httpx 0.28.1, pytest 9.2.0
- Claude Code (desktop app) and Claude (claude.ai chat)
- Starting point: my own JS3 (`../js3-filter-tool-score` at `94eb1526`). I did not use the Reallocation Engine, Lectern, or other students' work, though their folders appear in the class repo.

## What I wrote or did myself
- PLAN.md (and both revisions), PREMORTEM.md, EVIDENCE.md, and the accept/reject decision on every review criticism
- Every assert in tests/test_memory.py, tests/test_notes.py and tests/test_checks.py, before the code
- Every live run (Nov 29 17:55, Nov 29 23:48, Nov 30 15:19), the endpoint validation, the SEEDED replay and all demos; reading their output
- The decision about which checks count as independent, the "Not checked" list, and the sign-off

## What Claude Code contributed
- agent/memory.py, agent/notes.py, agent/checks.py, agent/run_js4.py, agent/watchers.py (`e3bed2f2`)
- scripts/validate_liveness_endpoint.py, planted_report_error.py, race_demo.py, injection_demo.py, _evidence.py
- Found that agent/net.py does not allow Lever, so liveness uses policy.make_client (logged as an EVIDENCE.md revision)

## What Claude (chat) contributed (claude.ai, Nov 28–30, 2026)
- A plain-language breakdown and day plan; review of PLAN.md (R1–R11 plus a second pass, including R5, the counterexample) and EVIDENCE.md (4 changes, applied to my text at my request)
- Test skeletons with TODOs, the Claude Code prompt, scripts/stale_write_demo.py, the gone-count and two-day-diff scripts, and drafts of README.md, SOURCES.md and most FRICTIONAL wording, all from my results
- Mistakes it made that I caught or fixed: placeholders in a validation command, a script missing sys.path, a diff script reading the wrong keys (0/0 contradicting the report), a miscount of grep lines, and an initial worst-case line naming the wrong maximum
