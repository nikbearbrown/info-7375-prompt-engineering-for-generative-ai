# SOURCES — Job-Search Agent 4

What I used, what Claude contributed, and what I wrote or decided myself. All dates are 2026-12-06 unless a line says otherwise. Times are UTC, with Eastern time where it helps.

## What I used

| Source | What I took from it | How it was checked |
|---|---|---|
| My JS2 folder `../js2-loop-tools-diff/` (commit `5e876a39`) | the agent: `agent/loop.py`, `policy.py`, `tools.py`, `boards.py`, `resume.py`, `rule.py`, `__init__.py`; `config/boards.json`; the persona; the three raw responses of live run `2026-11-10T215306Z` (Day 1) | byte-identical copies: SHA-256 checked before every run (`js4/common.py`, `check_copies`); Day 1 bodies checked against JS2's run record |
| My JS3 folder `../js3-filter-tool-score/` | `js3/filter.py` (FILTER.md v1.1), `js3/rule.py`, `js3/claude_judge.py`, `js3/__init__.py`, `prompts/baseline-v1.txt` | byte-identical copies, same check |
| My JS1 work (through JS2 and JS3) | the rule R1–R5, the Claude prompt `baseline-v1` and its validator, the fictional persona Aarav Patel | — |
| The JS4 assignment brief | the requirements for the plan, the evidence matrix, the memory, the two workers, the sign-off | — |

Nothing in JS1, JS2 or JS3 was changed: they were only read, when the copies were made.

## Network requests and Claude calls

| When | What | Who ran it | Approved by me |
|---|---|---|---|
| 22:23:27 | the first review of PLAN draft v1: one `claude -p` call, no tools, empty folder (76 s, $0.21; `claude-opus-5-5`, with `claude-haiku-4-5-20251001` also in the usage record) | Claude Code | yes, as part of Phase 2 |
| 23:09:29 (18:09 Eastern) | **S2, the one live Day 2 fetch:** 4 GET requests through JS2's copied loop (Greenhouse `anthropic`, Lever `palantir`, Ashby `linear`, and the deliberately missing Greenhouse board), 3.0 s | Claude Code | **yes, asked and answered just before it ran** |
| 23:16:26–23:17:29 | **S9, Worker B:** 45 `claude -p` calls, no tools, empty folders ($1.88; each record lists `claude-opus-5-5` and `claude-haiku-4-5-20251001`) | Claude Code | yes: P5 and the approved plan |
| 23:25:06 | T2: one `claude -p` call on the constructed injection posting ($0.02; `claude-opus-5-5` and `claude-haiku-4-5-20251001`) | Claude Code | the approved plan, section 9, after my premortem |

Nothing else went to the network. No login, no application, no message, no POST.

## What Claude contributed

Claude Code (`claude-opus-5-5`) in one Claude Code session in VS Code.

| Part | What Claude Code did | What I did |
|---|---|---|
| Explaining JS4 | explained it step by step | set the working rules: step by step, my approval before any live request, my own reflections |
| PLAN.md v1–v5 | drafted every version from my decisions; checked the plan against JS2's code, tests and traces (read-only) | made decisions P1–P6; accepted all 10 review criticisms; asked for the changes in v3, v4 and v5 (my second, third and fourth reviews); **approved v5 at 18:01 Eastern** |
| The first review | ran a fresh Claude reviewer on draft v1 and saved its reply verbatim (`review/`); checked the factual criticisms (#1, #3, #8) against the data and code | read every criticism with the check next to it; chose criticism #2 as the counterexample; **re-ran the #8 count myself** (2,855 `"id":` matches for 677 jobs) |
| Code and tests | wrote `js4/` (S1, S3–S11, the versioned writer, the checker, the separate summary checker, T2) and all tests, **after** the plan was approved; ran a dry run with a stub judge in a scratch copy, which is not kept | — |
| Runs | ran the preflight, then the live fetch after my "go", then the main run | approved the live fetch |
| Documents | drafted README, EVIDENCE, MEMORY, WORKERS, this file and FRICTIONAL's factual lines from the saved files; gave me five premortem questions and topics for the "What I learned" lines (not sentences) | wrote the premortem, the "What I learned" lines and the independence sentence; signed the sign-off |

**Claude responses shown in this folder:**
- the reviewer's 10 criticisms (`review/review-claude-2026-12-06.md`, the `result` field of `review/review-raw.json`, unedited);
- the 45 Worker B replies (`runs/2026-12-06T230929Z/claude/`, raw, with the prompt as sent);
- the T2 reply (`premortem/t2/live/claude-reply.json`, raw), quoted in WORKERS.md.

**Not Claude:** the replies marked STUB in `tests/` and `premortem/t2/stub-*` were written for tests, and say so.

## What I wrote, ran or decided myself

| Part | What |
|---|---|
| P1–P4 (before the review) | JS2's budgets unchanged; "live" = in that day's list; two scoring schemes; a failed check marks the claim not supported and the run goes on |
| P5–P6 (after the review) | Worker B: at most 60 Claude calls and 15 minutes; criticism #2 is the counterexample |
| Plan reviews | my second, third and fourth reviews of the plan, each asking for specific changes (PLAN.md section 10) |
| Approvals | PLAN v5 (18:01 Eastern), the live fetch (18:09 Eastern) |
| The #8 count | re-ran it myself |
| Premortem | my five answers, saved word for word in `premortem/PREDICTION.md` and committed before the failure tests (`451a2f23`) |
| FRICTIONAL "What I learned" lines | all seven, written by me; Claude Code gave topics for each entry, not sentences, and pasted mine in word for word |
| Driver's seat | the "why it stays mine" sentence of the independence row |
| Acceptance | FRICTIONAL entries 5, 6 and 7 accepted; for entry 7, keep the T2 caveat that one Claude response cannot establish whether the MATCH verdict was influenced by the injected instruction |
| Sign-off wording | changed the stale-write bullet to my wording ("The tested stale-write interleavings…") |
| Sign-off | read Claude Code's draft, changed the stale-write bullet to my wording, and signed it: "Signed, Varnika M, 2026-12-06." |
