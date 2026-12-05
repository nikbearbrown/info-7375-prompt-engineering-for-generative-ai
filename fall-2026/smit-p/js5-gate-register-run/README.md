# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

**Smit P. · INFO 7375 · Fall 2026 · Chapters 13–15 · the capstone**

## Executive summary

The agent's shortlist is a proposal, and this layer makes a person accountable for acting on it.
Before any gate code existed, the rules were written down: what a "yes" covers, who may give it, how
long it lasts, and when the agent must say no, not yet, or "ask someone else". The "yes" is then
bound to a fingerprint of the exact shortlist.

On 2026-12-03 the agent read four public job boards. It put all 462 postings through the gate and
proposed one; Smit approved it. When the shortlist was changed on purpose after his approval, the
agent refused to act on the old yes, as Smit had predicted before the run. A set of postings built to
fool the agent caught every real trap. But 4 of 6 hand-written fakes got through.

A cold review found 15 problems. Smit judged 5 genuine, and they were fixed. His decision for his own
search is to **narrow** the agent: use it as a dead-posting and location filter, and read every
proposed posting himself.

**What it started from:** Job-Search Agents 1–4 (contract and watch, loop and policy, filter and tool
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
| APPROVAL.md v1.0 | 2026-12-03 20:01 | before any gate code | — | commit `d024d91a` |
| gate code + 19 tests | 20:03 | before any real run | — | `90170b62` |
| failure prediction | 20:06 | before the run | a stale yes | `FAILURE-PREDICTION.md`, `3d3caf64` |
| collection (day 3 of the agent's memory) | 20:06–20:07 | **live**, 4 board GETs + lookups, 1 Claude call ($0.009) | 39 new, 28 gone, 3 Linear correctly "cannot verify"; all run checks pass | `runs/live-20261203/` |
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

## Sign-off — Job-Search Agent 5

> **DRAFT by Claude. Not signed.** Smit must read every line, correct anything that is not true for
> him, and sign or withhold. Withholding is an honest result if the record does not support signing.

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

**How:** By hand, by Smit: the choices in APPROVAL.md and REGISTER.md, the failure prediction, both
approval decisions, the audit predictions, the verdict on each review finding, the Gap Account, the
decision and the transfer choices. With Claude's help: Claude wrote all code, tests and documents and
ran every command. The gate tests were committed before the gate ran on real data, but they were
written by Claude, so none is a test Smit wrote before reading Claude's code. By recomputation: the
claim graph reads every reported number back from its record.

**Cleared by**

| Gate | Cleared by | When (UTC) |
|---|---|---|
| APPROVAL.md written before the gate | Smit's choices (approver, expiry 72 h, attention 10, escalation to a TA) | 2026-12-03 20:01 |
| the run's proposal `cee973cc…` | **Smit P.**, approve | 2026-12-03 20:12:25 |
| the recovery proposal `eb5cbf43…` | **Smit P.**, approve | 2026-12-03 20:13:26 |
| the use of the approval | code (`gate.verify`, with live re-check) | 2026-12-05 03:13:24 |
| budgets (inherited JS4 rule B2) | code; a change needs Smit | each run |
| escalation to a TA | not needed on this run (0 escalations) | — |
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

**Signed or withheld:** ____________ (name, date)

## Driver's seat

| Part | Claude should | Smit should | Why it stays Smit's | Evidence |
|---|---|---|---|---|
| what a "yes" means | write the predicate, enforce it, test it | choose the approver, expiry, budget, escalation | the gate decides what acts in his name | APPROVAL.md provenance |
| approving a shortlist | show every claim with its quote; never approve | approve, refuse or defer | it is his time and his OPT clock | `approval.json`, `recovery/approval.json` |
| the failure to test | trigger it on copies; report even a flawed trigger | predict it **before** the run | a prediction after the fact is not a prediction | `3d3caf64` before the run |
| the review | run a cold reviewer; fix what is judged genuine | predict, then judge each finding | only he decides what he will be held to | `92473146` before the review; the verdicts in 09-audit-note |
| relying on the agent | gather the evidence for and against | ship, narrow, defer or stop | he is the one who would act on it | 10-transfer-reflection: **narrow** |
