# JS4 — The Plan, the Evidence, and the Memory (Siddi Kommuri)

One reviewed, planned watch run of the job-search agent for the fictional persona Jordan Lee:
- it **plans before it acts** ([PLAN.md](PLAN.md), reviewed, v1 → v2);
- it **checks what it claims** against the source ([EVIDENCE-MATRIX.md](EVIDENCE-MATRIX.md));
- it **remembers across days** without trusting stale memory ([MEMORY.md](MEMORY.md)).

Two workers share one notes file under a versioned write, and the premortem's predicted failure was triggered on purpose ([WORKERS.md](WORKERS.md)).

**Started from my own JS3**, plus JS1 and JS2 ([SOURCES.md](SOURCES.md)):
- JS3's filter v1.1, collector and Claude judge port, copied unchanged;
- JS3's real Nov 26 collection as day 1;
- JS1's `judge_v1` prompt;
- JS2's boards and fetch rules.

## Language, toolchain, commands

- **Python 3.13.2**, standard library only. Windows 11, Git Bash.
- **Claude Code CLI 2.1.330**, model `claude-sonnet-5-5`, found through `CLAUDE_BIN`. Every call runs in a new empty temp directory with built-in tools off and no session saved.
- **Network:** only `boards-api.greenhouse.io`, `api.ashbyhq.com` and `api.smartrecruiters.com`, GET only, no redirects ([js4/policy.py](js4/policy.py)).

```bash
python tools/review_plan.py                           # fresh-Claude review of PLAN.md (needs CLAUDE_BIN)
python -m js4 run                                     # one watch run, PLAN v2: S1 S0 S2 S3 S5|S6 S4 S7 S8 S9
python -m unittest discover -s tests -v               # 13 tests, no network, no Claude
python tools/premortem.py 2026-12-07T01-38-45Z        # trigger the predicted lost update, 20 + 20 trials, in demo/
python tools/stale_write_demo.py                      # a stale write against the real memory (must be rejected)
python tools/injection.py                             # the PLANTED injection posting through both workers (needs CLAUDE_BIN)
python tools/canva_supplement.py 2026-12-07T01-38-45Z # SUPPLEMENTARY 2-request lookup (outside the run)
python tools/matrix_results.py 2026-12-07T01-38-45Z   # evidence/CHECK-RESULTS.md from the run's own files
```

## What ran (2026-12-06 ET; run ids are UTC)

| ET | What | Evidence |
|---|---|---|
| ~20:15 | Probe: since Nov 26, 91 postings gone and 79 new. Canva's API still calls a removed posting `active: true`. The Claude CLI's login had expired. | memory note; PLAN §2 |
| ~20:23 | **PLAN v1**: Claude drafted it; Siddi set the budgets and the "list AND lookup" rule, approved, and it was committed before any agent code | `c0e8aaf9` |
| 20:28 | Store and notes built. The predicted lost update was triggered in tests; the naive store also **corrupted** the file, which was not predicted | `2a3d2cb8` (said "6 tests pass" wrongly), corrected `1f312abd` |
| 20:30 | CLI signed in again by Siddi through the app's terminal tab; verified with a real call | PLAN §8 |
| 20:30 | **Fresh-Claude review** of v1: 8 criticisms, all true of the plan's text; saved before Siddi judged them | `3bfa8cae` |
| 20:35 | **PLAN v2**: Siddi accepted #1 (the counterexample that changed the plan) and #5, approved | `bf1c0211` |
| 20:38–20:41 | **Live day-2 run** `2026-12-07T01-38-45Z`: 79 new, 91 not listed; rules kept 2, Claude 0; 8 live, 30 gone, 3 unknown; planted error caught; memory v1 → v2 | `1699fd17` |
| 20:42–20:43 | Premortem trials (naive: 3 silent lost updates, 6 crashes, 11 corrupt; versioned: 20/20). Stale write rejected. Planted injection ignored. | `1dbae928` |
| ~20:47 | Siddi's FRICTIONAL, driver's-seat reason, provisional verdict and sign-off status, saved verbatim | `8f60c723` |
| 20:48 | **Supplementary** Canva lookup (2 requests, outside the run): both removed Canva postings come back `conflicting`; one reveals a third state the plan didn't foresee | PLAN §8; `evidence/canva-supplement/` |
| ~20:53 | **Siddi's adjudication** after reading the evidence: both disputed postings not relevant (siding with Claude); the six failed checks are 3 gone and 3 unknown, "I would not combine unknown with gone"; "found but inactive" counts as gone, which becomes **PLAN v3** and is re-evaluated from saved responses | `labels/ADJUDICATION.md`; PLAN §6, §8 |

## Deliverables

| The brief asks for | Where |
|---|---|
| PLAN.md with the review | [PLAN.md](PLAN.md) §9; the reviewer's raw reply in [evidence/review/](evidence/review/) |
| Code and tests | `js4/`, `tools/`, `tests/` |
| Tool evidence matrix and the output of the checks | [EVIDENCE-MATRIX.md](EVIDENCE-MATRIX.md), [evidence/CHECK-RESULTS.md](evidence/CHECK-RESULTS.md), `runs/…/checks/` |
| State file versions, stale-write rejection, two-day diff | [MEMORY.md](MEMORY.md), `state/versions/memory/`, `state/memory.rejections.jsonl`, `runs/…/diff.json` |
| Premortem and the failure triggered | [WORKERS.md](WORKERS.md), [evidence/premortem/](evidence/premortem/); the prediction is in PLAN §7 (`c0e8aaf9`) |
| Sign-off and driver's seat | below |
| SOURCES, FRICTIONAL | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |

## Sign-off — Job-Search Agent 4

> **Siddi's status, verbatim** ([labels/SIDDI.md](labels/SIDDI.md)), written about 20:47 ET: "I have not yet independently reviewed the six failed claim checks or adjudicated the two worker disagreements. **Status: Pending my final review and approval.** No push authorization is granted by this sign-off draft."
>
> Since then (about 20:53 ET), Siddi reviewed the six failed checks and adjudicated both disagreements ([labels/ADJUDICATION.md](labels/ADJUDICATION.md)). Signing or withholding is still Siddi's decision. Everything below is Claude's draft, updated for that review, for Siddi to accept or change.

```text
Sign-off — Job-Search Agent 4
Checked:      the revision rule: a stale write is rejected and changes nothing
              (tests/test_store_notes.py; tools/stale_write_demo.py on the real memory, sha256 unchanged);
              the premortem's lost update, prevented (versioned store 20/20 in tools/premortem.py) and real
              (naive store 3/20 silent, plus 6 crashes, 11 corrupt);
              the planted summary error caught (checks/planted_error.jsonl: 99 vs 79);
              liveness by source lookup under my rule (checks/liveness.jsonl; tests/test_checks_diff.py);
              the two-day diff's edge conditions (diff.json edge_checks, all true);
              the injection planted in a posting treated as data (tools/injection.py).
How:          by hand: my PLAN decisions (budgets, the liveness rule and its v3 change), my verdict on
              each review criticism, my review of the six failed checks, and my adjudication of the two
              disputed postings from their full text (both not relevant; labels/ADJUDICATION.md).
              by recomputation: every summary number recounted from raw files; the supplement's saved
              responses re-evaluated under v3.
              with Claude's help: all code, tests, demos, the claim extraction and the review were Claude's;
              none was written by me before reading Claude's code.
Not checked:  1. The 77 new postings both workers rejected: I did not read them, so a miss they share
                 would not show up as a disagreement.
              2. Liveness for any Notion posting (Ashby has no per-posting lookup).
              3. The five review criticisms I judged out of scope (#2, #3, #4, #7, #8), e.g. a Claude
                 outage mid-run, or a stale write during S9 of a real run.
              4. The sponsorship and pay checks' quote mode on a real posting that states them.
              5. A full run under PLAN v3: the run used v2; v3 was applied only to the 2 saved
                 supplementary responses.
Not claiming: that the two workers are independent (same text, same goals);
              that the injection could never work (one wording, one model, one day);
              that memory's "live" is true beyond the moment of the lookup.
Signed or withheld: Pending (Siddi Kommuri, 2026-12-06): not signed yet.
```

## Driver's seat

| Part | Claude should | Siddi should | Why it stays Siddi's | Evidence |
|---|---|---|---|---|
| The plan | Draft it; build the reviewer; check each criticism against the text | Set budgets and the liveness rule; accept or reject each criticism | A plan encodes what Siddi is willing to rely on; a reviewer's criticism is advice | PLAN §8, §9 |
| Which check counts as independent | Say what each check reads and why it fails differently; flag where two checks share an input | Decide whether two checks are separate enough that their agreement adds confidence | **Siddi, verbatim:** "I need to decide what counts as an independent check because independence is part of the evidence, not something a system can establish by agreeing with itself or another worker. I am responsible for deciding whether the checks use genuinely separate evidence and methods before treating their agreement as increased confidence." | EVIDENCE-MATRIX.md; [labels/SIDDI.md](labels/SIDDI.md) |
| Worker disagreements | Show both workers' reasons and the posting's own text; never change a worker's output | Adjudicate, separately from the workers' outputs | Siddi's verdict is the label; the workers are the things being tested | WORKERS.md |
| Memory | Version it; reject stale writes; label every fact's source | Decide what "live" means | "Fresh" is a timestamp; whether it is true is a rule Siddi chose | MEMORY.md |
