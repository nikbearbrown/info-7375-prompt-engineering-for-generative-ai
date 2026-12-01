You are reviewing a run plan for a job-board agent. Using Chapter 10's checklist (steps with inputs, outputs and permissions; an acyclic AND executable order; evidence on every edge as a condition a stranger can test; stop, halt, defer and refusal paths; budgets and who changes them), list concrete problems. For each: what is wrong, a specific counterexample (a situation in which the plan as written does the wrong thing), and a suggested fix. Be specific; do not praise.

----- PLAN.md -----
# PLAN — Job-Search Agent 4 (nishant-u), version 1

Written by Nishant U on 2026-11-29, before any JS4 code or run. Drafted with Claude (claude.ai); reviewed and approved by me. Builds on my JS3 (9174c11). Status: **pending review**.

## Goal
One supervised run over three public boards that updates a versioned memory of seen postings, checks every claim it reports, and never applies, emails, messages or logs in.

## Steps (inputs → outputs; permissions)
- **P1 load memory:** memory/memory.json → a snapshot {version, postings with source and observed_at}. Permission: read_file.
- **P2 fetch boards:** the board plan (Greenhouse faire, Greenhouse instacart, Ashby poshmark) → raw bodies plus meta (url, HTTP status, bytes, sha256, fetched_at). Permissions: fetch (GET, allow-listed hosts), write_run_file.
- **P3 parse and diff:** raw bodies + snapshot → per board: listed IDs; new = listed − memory; gone_from_list = memory-live − listed. Permission: none (in-memory).
- **P4 liveness check:** gone_from_list for Greenhouse boards (at most 6, oldest observed first) → one per-job GET each (/v1/boards/<board>/jobs/<id>) with the HTTP status saved. Permissions: fetch, write_run_file.
- **P5 filter and claims:** new postings + raw → FILTER.md v2 verdict and, for each accepted posting, the claims: new, live, location/remote, sponsorship, pay, each with the raw field and exact quote. Permission: none.
- **P6 verify:** claims + raw + trace → each claim verified / contradicted / unverified, and every number in the run summary recomputed from the trace. Permission: none.
- **P7 propose memory revision:** verified facts → a proposal {expected_version, changes, provenance}. Permission: write_run_file.
- **P8 commit memory:** proposal + current memory.json → version+1, or a stale-write rejection with the proposal kept. Permission: update_state (merge only; marking a posting gone needs P4 evidence).
- **P9 report:** everything → report.md / report.json with the exit status. Permission: write_run_file.

## Dependencies
P1 → P3; P2 → P3; P3 → P4; P3 → P5; P5 → P6; P4 → P7; P6 → P7; P7 → P8; P8 → P9. Acyclic. Order: P1, P2, P3, then P4 and P5 (independent), P6, P7, P8, P9.
Executable as well as acyclic: every step's inputs exist when it starts, and the request budget covers it (3 board lists + at most 6 per-job checks = 9 ≤ 10).

## Evidence on the edges (a stranger can test each)
- P1 → P3: memory.json parses; "version" is an integer; every posting has "source" and "observed_at".
- P2 → P3: for each board, the HTTP status is recorded and the saved body's sha256 equals its meta; only a 200 with valid JSON and a jobs list counts as parsed. A failed or empty board contributes no IDs (JS2 lesson).
- P3 → P4: gone_from_list contains only IDs from boards that parsed successfully in this run.
- P4 → P7: a posting is marked gone only if its per-job GET returned 404 in this run. Ashby postings are only ever "absent from the published list", never "closed".
- P3 → P5: every new ID is in this run's parsed list, with a title, location and text.
- P5 → P6: every claim names a raw field and a quote that is an exact substring of that field.
- P6 → P7: only verified claims enter memory as facts; anything else is stored as "unverified" with its reason.
- P7 → P8: the proposal's expected_version equals the version read in P1.
- P8 → P9: the memory version is now P1's version + 1, or a stale-write rejection is recorded and memory is unchanged.

## Stop conditions and refusal paths
- **Completion:** all steps ran, and every reported claim is verified or explicitly labeled unverified.
- **Halt:** memory.json unreadable, or a version mismatch at P8 (a stale write). The proposal is kept for review and never auto-retried at the new version.
- **Defer:** the budget runs out. Unchecked postings stay "unconfirmed", never "gone".
- **Refusals:** a host off the allow-list; a write outside the output root; a claim without a quote; a summary number that differs from the trace (the summary is not published, and the run ends incomplete).
- **A failed check is not an identical retry:** only a 5xx or timeout gets JS2's one retry; a failed verification is reported as unverified, never re-run.

## Budgets (per run)
3 boards, 10 requests, 60 seconds, at most 6 per-job checks. Changed only by me, with a dated amendment here.

## Two workers, one notes file
W-GH (the two Greenhouse boards) and W-ASHBY (Ashby poshmark) write to the same notes/notes.jsonl through the same version rule. They read different sources, but they share the same code and the same filter, so their errors are correlated; they are not two independent opinions. The premortem is written in PREMORTEM.md before the two-worker run, not after.

## Review
To be reviewed by a fresh Claude instance as a first reviewer (dated, with session id). I will verify each criticism myself and record which I accepted, rejected or changed, and the counterexample that changed this plan.

## Revisions
(none yet)
