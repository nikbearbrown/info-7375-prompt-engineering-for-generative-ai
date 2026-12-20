# SOURCES — Job-Search Agent 5

## What I used
- Public job-board APIs: Greenhouse (Glean), Lever (Palantir), Ashby (OpenAI), and the Greenhouse/Lever per-posting endpoints for liveness
- Python 3.14.3, httpx 0.28.1, pytest 9.2.0
- Claude Code (desktop app) and Claude (claude.ai chat)
- My own JS1–JS4 work (JS4 final commit `10292a07`), including JS3 audit/held-out keys for the embarrassment set (read-only)
- Not used: Reallocation Engine, Madison, other students' work (their folders appear in the class repo; I did not open them)

## What I did myself
- Decisions in APPROVAL.md and REGISTER.md (proposal, expiry, approver, verdicts, sponsorship assumption, retention, deferral case)
- Every assert in tests/test_gate.py, before the gate existed (`2bbf6808` before `355ed620`)
- The controlled-failure prediction, the independent-check procedure, the trigger and recovery runs, and the review of the result
- Every live run and validation, and reading their output
- Judging each claim in CLAIMS.md, each audit finding (F1–F9), the Gap Account, the decision (Narrow), and the sign-off

## What Claude Code contributed
- agent/gate.py, scripts/gate_report.py, scripts/eval_embarrassment.py, scripts/_gate_evidence.py (`355ed620`)
- Inserted my text into packet files 01–08 and added extra links (`0077c385`)
- Inherited from JS4: memory, notes, checks, run_js4, watchers and demo scripts

## What Claude (chat) contributed (Dec 9–13, 2026)
- A plan and plain-language breakdown of the assignment; step-by-step commands
- Review as first reviewer of APPROVAL.md (G1–G9, R1–R5), REGISTER.md (7 points), PREDICTION.md, and the audit review (F1–F9)
- The gate test skeleton (I wrote the asserts), the Claude Code prompt, scripts/check_liveness_claim.py (from my procedure), and helper scripts for the embarrassment candidates, claim check, packet skeletons and link check
- The factual sections of README.md and this file, from my records
- Mistakes it made that I caught: a wrong claim that `a7024fcc` was not a real commit; the claim-check script's false "found" match on C11; an overclaim in a FRICTIONAL sentence about the packet

