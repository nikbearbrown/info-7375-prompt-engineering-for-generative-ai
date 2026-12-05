# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

Smit Patel · INFO 7375 · Fall 2026 · Chapters 13 to 15 · Capstone

## Executive summary

I use this layer to control what happens after the agent produces a shortlist. I chose
who can approve it, how long approval lasts, and how many items one review can cover.
The approval belongs to the exact proposal shown at review time. If the proposal
changes, its fingerprint changes and the old approval no longer counts.

The saved run collected 462 postings from four boards and proposed one. I approved
that proposal. The controlled failure then changed copies of the approved shortlist:
both changed copies were refused, while the unchanged control was allowed. The
failure prediction was recorded before the run.

The evaluation set gives me a reason to limit how I use the agent. It skipped all
seven real traps, but four of six seeded postings still passed. The 99.8% skip rate
also depends heavily on title rejects, so I do not treat it as a quality score.
My decision is to narrow the agent to dead-posting and location filtering and read
each proposed posting myself.

The cold review returned 15 findings. I judged five genuine, and those were fixed.
The audit note preserves all 15 verdicts and identifies factual corrections made even
where my verdict was false positive.

**What it started from:** Job-Search Agents 1 to 4 (contract and watch, loop and policy, filter and tool
server, plan, evidence and memory). JS4's agent, filter, memory (at version 4) and fictional persona
were copied in, with one line changed (`src/agent.py` reads its budgets from `PLAN-from-js4.md`).
Madison was not used: the persona is fictional, so there is no real résumé to verify. Packet:
[packet/00-index.md](packet/00-index.md) <!-- says: "Ten documents" -->.

## Language, toolchain, commands

Python 3 (tested 3.12.7, macOS), **standard library only** (`fcntl`, so macOS or Linux). The
`claude` command line (tested 2.1.323, signed in) is used only by the live run's summary step. Run
everything from this folder.

Run the 24 offline tests:

```bash
python3 -m unittest discover -s tests -v
```

Run the deliberate-bug check, which writes `tests/mutation-log.md`:

```bash
python3 tests/mutation_check.py
```

Re-check the claims in the final report, and every link in the packet (both offline):

```bash
python3 src/claim_graph.py
```

```bash
python3 src/check_links.py
```

Does Smit's approval still count? (Offline; add `--recheck-live` for a live lookup. After 2026-12-06 20:09 UTC it correctly answers "expired".)

```bash
python3 src/gate.py verify --run-id live-20261203
```

The retention rule, as a dry run:

```bash
python3 src/retention.py
```

**Network commands** (not needed to check the above). A new live run, then the gate:

```bash
python3 src/agent.py --run-id live-YYYYMMDD
```

```bash
python3 src/gate.py evaluate --run-id live-YYYYMMDD
```

```bash
python3 src/gate.py propose --run-id live-YYYYMMDD
```

The evaluation set (7 live lookups):

```bash
python3 src/embarrass.py
```

Act on an approval: this refuses unless it counts, and re-checks liveness first:

```bash
python3 src/use.py --run-id live-20261203
```

## What ran

| What | When (UTC) | Kind | Result | Record |
|---|---|---|---|---|
| APPROVAL.md v1.0 | 2026-12-03 20:01 | before any gate code | N/A | commit `d024d91a` |
| gate code + 19 tests | 20:03 | before any real run | N/A | `90170b62` |
| failure prediction | 20:06 | before the run | a stale yes | `FAILURE-PREDICTION.md`, `3d3caf64` |
| collection (day 3 of the agent's memory) | 20:06 to 20:07 | **live**, 4 board GETs + lookups, 1 Claude call ($0.009) | 39 new, 28 gone, 3 Linear correctly "cannot verify"; all run checks pass | `runs/live-20261203/` |
| the gate | 20:08 | **live** lookups | 462 evaluated: 1 propose, 459 refuse, 2 defer, 0 escalate (skip rate 99.8%) | `gate-evaluation.json` |
| evaluation set | 20:08, again 2026-12-05 03:13 | 7 **real** postings (live lookups) + 6 **SEEDED** | 7/7 real skipped; 4/6 seeded got through | `eval/embarrass-results.json` (first run kept as `-before-review-fixes`) |
| Smit's approval | 20:12 | **his decision**, recorded by Claude | approve `cee973cc…` | `approval.json` |
| controlled failure | 20:13 | deliberate, on copies | changed copies refused; unchanged copy allowed | `CONTROLLED-FAILURE.md` |
| recovery | 20:13 | live re-evaluation; **Smit's** review | approve `eb5cbf43…`; old yes does not count on it | `recovery/` |
| claim graph, packet, link check | 2026-12-03/04 | offline | 12 cited claims supported, 1 orphan removed; links confirmed | `CLAIM-GRAPH.md`, `packet/LINK-CHECK.md` |
| cold review | 2026-12-04 | Claude agent, read-only | 15 findings; Smit: 5 genuine (fixed), 10 false positive | `packet/09-audit-note.md` |
| real use after the fixes | 2026-12-05 03:13 | **live** re-check, recorded | allowed; HTTP 200 | `use-log.jsonl`, last line |

The committed times are US Eastern in `git log` (UTC−5).

## Documents

| Required | File |
|---|---|
| APPROVAL.md, gate code and tests | [APPROVAL.md](APPROVAL.md) <!-- says: "The approval predicate" -->, `src/gate.py`, `src/use.py`, `tests/test_gate.py` |
| REGISTER.md | [REGISTER.md](REGISTER.md) <!-- says: "Never" --> |
| the controlled-failure record | [FAILURE-PREDICTION.md](FAILURE-PREDICTION.md) <!-- says: "written before the run" --> → [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) <!-- says: "reviewed" --> |
| the claim-to-evidence graph | [CLAIM-GRAPH.md](CLAIM-GRAPH.md) <!-- says: "UNSUPPORTED" -->, the report it checks: [REPORT.md](REPORT.md) <!-- says: "Removed from the first draft" --> |
| the ten-document packet | [packet/](packet/00-index.md) <!-- says: "Ten documents" --> |
| the audit note with the Gap Account | [packet/09-audit-note.md](packet/09-audit-note.md) <!-- says: "The Gap Account" --> |
| the decision and transfer reflection | [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md) <!-- says: "NARROW" --> |
| SOURCES, FRICTIONAL | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |

## Sign-off: Job-Search Agent 5

> Signed by Smit Patel on 2026-12-04 (see the end of this section). The two recorded shortlist
> approvals remain separate decisions.

**Checked**

| Property | Test or check |
|---|---|
| a yes counts only for Smit, for this exact fingerprint, before expiry, with every item reviewed, within 10 items, for items the gate proposed | `tests/test_gate.py` `Approval` (10 tests) |
| one changed posting breaks the approval; the stored fingerprint is not trusted | `test_one_changed_posting_breaks_the_fingerprint`, `test_stored_fingerprint_is_not_trusted`; the controlled failure |
| refuse / defer / escalate / propose for dead, non-US, no-sponsorship, unclear visa wording, missing years, "level decided later", no lookup | `tests/test_gate.py` `Answers`, `Sentences` |
| the gate on real traps and on fakes | `eval/embarrass-results.json`: 7/7 real skipped, 4/6 seeded got through |
| every claim in the final report is backed by its record | `src/claim_graph.py` (12 supported; orphan D1 removed) |
| every packet link says what it promises | `src/check_links.py` |
| pause is detected | `test_pause_file_is_seen` (detection only; see REGISTER) |
| the tests notice deliberate bugs in the gate and the claim graph | `tests/mutation-log.md`: 12 of 12 caught |

**How:** I chose the rules in APPROVAL.md and REGISTER.md, predicted the stale-approval
failure, and made both shortlist approval decisions. I made the audit predictions,
judged each review finding, selected the Gap Account items, and chose to narrow the
agent's use. The cited files record those decisions.
I ran the 24 offline tests myself on 2026-12-04; all 24 passed.

The implementation record attributes the code, tests, original document drafts, and
command execution to Claude. The gate tests were committed before the gate ran on
real data, but I did not write those tests before reading Claude's code. The claim
graph checks the report by reading each cited value from its saved record. My
responsibility is deciding what that evidence supports and what I will rely on.

**Cleared by**

| Gate | Cleared by | When (UTC) |
|---|---|---|
| APPROVAL.md written before the gate | Smit's choices (approver, expiry 72 h, attention 10, escalation to a TA) | 2026-12-03 20:01 |
| the run's proposal `cee973cc…` | **Smit P.**, approve | 2026-12-03 20:12:25 |
| the recovery proposal `eb5cbf43…` | **Smit P.**, approve | 2026-12-03 20:13:26 |
| the use of the approval | code (`gate.verify`, with live re-check) | 2026-12-05 03:13:24 |
| budgets (inherited JS4 rule B2) | code; a change needs Smit | each run |
| escalation to a TA | not needed on this run (0 escalations) | N/A |
| the review's findings | **Smit P.**, a verdict on each of 15 | 2026-12-04 |

**Not checked**

1. Recall: no one labeled the 462 postings, so how many good jobs the agent missed is unknown.
2. Whether the approved Spotify job is actually worth Aarav's time (pay, team, sponsorship in practice).
3. Whether posting text names real people: it was scanned for emails only, not for names.
4. A posting that goes dead *between* an approval and its use: the re-check exists and ran (HTTP 200), but it never met a dead posting after an approval.
5. A forged approval: anyone with folder access could write `approval.json`. The gate protects against a stale yes, not a forged one.
6. Whether a TA would agree with the escalate and refuse calls on visa wording.

**Not claiming:** that the agent finds good jobs; that the 99.8% skip rate measures the gate (it is
mostly title rejects); that "propose" means a posting is suitable (4 of 6 fakes were proposed); that
the approvals prove Smit read the posting carefully (the record shows what was approved and when,
not how long it was read); that a pause stops collection (it stops the gate and the action).

**Signed:** Smit Patel, 2026-12-04.

I sign this sign-off with the checks, the limits under "Not checked", and the points under "Not
claiming" above. This signature is separate from my two shortlist approvals, which remain as
recorded. (Decision given in the Claude Code session as "sign"; Claude wrote this line.)

## Driver's seat

| Part | Claude should | Smit should | Why it stays Smit's | Evidence |
|---|---|---|---|---|
| what a "yes" means | write the predicate, enforce it, test it | choose the approver, expiry, budget, escalation | the gate decides what acts in his name | APPROVAL.md provenance |
| approving a shortlist | show every claim with its quote; never approve | approve, refuse or defer | it is his time and his OPT clock | `approval.json`, `recovery/approval.json` |
| the failure to test | trigger it on copies; report even a flawed trigger | predict it **before** the run | a prediction after the fact is not a prediction | `3d3caf64` before the run |
| the review | run a cold reviewer; fix what is judged genuine | predict, then judge each finding | only he decides what he will be held to | `92473146` before the review; the verdicts in 09-audit-note |
| relying on the agent | gather the evidence for and against | ship, narrow, defer or stop | he is the one who would act on it | 10-transfer-reflection: **narrow** |
