# SOURCES — Job-Search Agent 5

**Status: draft by Claude, 2026-12-13, for Atharva to check.**

## What I built on
- **My JS4 code, at commit `b9d74894`** (`../js4-plan-evidence-memory/`).
  - **Copied unchanged:** `adapters.py`, `text.py`, `policy.py`, `filter.py` (v1.2, frozen), `snapshot.py`, `diff.py`, `checks.py`, `claims_step.py`, and `tracing.py`. `claims_step.py` is here only because `checks.py` imports its quote matcher; JS5 makes no Claude call.
  - **Copied with one change each:** `tools.py` (its User-Agent) and `loop.py` (a retry's error file gets its own name; README.md, "The one change to inherited code").
  - **Used as evaluation inputs:** JS4's saved raw responses from 2026-11-30 (and the 2026-11-20 baseline for R15), copied into `eval/` by `eval/build_cases.py`.
- **My earlier assignments, linked from the packet:** JS1 (`../js1-contract-and-watch/`: the contract, the persona, the action-surface comparison), JS2 (`../js2-loop-tools-diff/`: the gate, the permissions, the finished wrong answer), JS3 (`../js3-filter-tool-score/`: the filter, the audit, the shortlist), and JS4 (the plan, the evidence, the memory).
- **My JS1 persona:** `../js1-contract-and-watch/persona/resume.json`, Riley Navarro, who is fictional.
- **Not used:** Madison and the Reallocation Engine. Neither was needed: Riley is fictional, and the agent writes no outreach.

## Course materials
- the Job-Search Agent 5 brief, Chapters 13–15
- the Job-Search Agent 4 brief, for the course privacy rule quoted in REGISTER.md
- the course AI policy: [AI Policy for Professor Bear's Courses | Using AI Responsibly in Class](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz)

## Public endpoints
The same three systems as JS2–JS4, read-only, GET and HTTPS only (`policy.py`).

| System | Endpoint |
|---|---|
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true` (job list) |
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{token}` (the board's own name, for identity) |
| Ashby | `https://api.ashbyhq.com/posting-api/job-board/{token}` |
| Lever | `https://api.lever.co/v0/postings/{token}?mode=json` |

- **When they were called:** the live proposal (2026-12-06T22:07:46Z) and the sitting-start re-checks of my three sittings (2026-12-06). Every response is saved under `runs/*/raw/`.

**Python standard library only.** No packages were installed. The review copy and `check_claims.py` also use `git` and `patch`, from macOS.

## What Claude Code contributed
- **When:** I used Claude Code (desktop app, Claude Opus 5.5) in sessions from 2026-12-06 to 2026-12-13.
- **At run time:** the JS5 agent makes no Claude call.
- **The reviewer for the audit note:** a separate fresh Claude agent that hadn't seen our conversation, given the folder at commit `f70af789` and the brief. It's recorded as a model review, not a classmate or TA review.

| Part | Claude Code | Me |
|---|---|---|
| `APPROVAL.md` | Asked the questions with a recommendation for each; wrote it up from my answers; proposed the implementation details in section 8 | Gave the 22 answers; decided section 8 and both section 9 questions; decided v1.3 and v1.4 |
| The evaluation | Built the 22 cases, including the 7 constructed ones I asked for; wrote `evaluate.py` | Wrote and froze the labels; chose "Match the contract"; decided not to fix the four role-fit misses |
| The sittings | Wrote the sitting code. Declined to rewrite the fingerprints in my log when I asked, because a hand-edited log isn't authority. | Ran all three sittings myself and decided all 7 offers |
| `REGISTER.md` | Asked the 20 questions; wrote it up; built the `.gitignore`, `redact.py`, and the pause switch | Gave the answers and three corrections; decided the v1.1 recruiter-tag correction |
| The controlled failure | Wrote `crosscheck.py`, `failure.py`, the replay clock, the fix, and the regression tests | Chose the failure; wrote the prediction; ran the trigger and the recovery; asked for the revision; accepted the fix |
| The claim graph and the packet | Traced the claims; wrote `check_claims.py`, `check_packet.py`, and packet documents 1–8 | Chose the orphan to remove; decided the R1 correction |
| The audit note | Set up the review copy and ran the fresh reviewer | My predictions (before the review), my verdict on each finding, and the Gap Account |
| Code and tests | Wrote every Python file and all 69 tests | — |
| Documents | Drafted README, FINDINGS, FAILURE, CLAIMS, this file, the packet, and most FRICTIONAL entries from what I said | Reviewed them; wrote the answers for the Gap Account, the decision, and the transfer reflection, which Claude copied unchanged; wrote and signed the sign-off

I am responsible for everything submitted here and can explain any part of it.
