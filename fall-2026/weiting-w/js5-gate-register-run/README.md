# JS5 — The Gate, the Register, and the Supervised Run

Weiting Wang · INFO 7375, Fall 2026 · `fall-2026/weiting-w/js5-gate-register-run`

The agent built in JS1–JS4 reads public job boards and produces a shortlist. Until now
the shortlist was the end of the line. JS5 makes it a **proposal** that does nothing
until a named person approves that exact proposal, and then asks whether the proposal
deserved approval.

**It did not.** Two of the four shortlisted postings are in Stockholm and London, and
the persona's allowed locations are entirely in the United States. The filter has a
location gate. For all four postings, it never ran.

## The finding

`inherited_rule.judge` stops at the first failing gate, in the order G1, G2, G3, G4.
JS3's amendment A1 then overrides the whole verdict whenever the failing gate is
`G3_job_family`:

```python
verdict = inherited_rule.judge(posting.for_rule(), persona)
if verdict["verdict"] != "relevant" and verdict["gate_failed"] != "G3_job_family":
    return Decision(..., bucket=GATED, ...)
```

So any posting whose job family is outside the allow-list A1 removed is passed to
scoring **with its location never examined**. All four shortlisted postings carry an
empty `gate_evidence`. A seeded Berlin posting scored 10 and was shortlisted the same
way. `G4_location` stopped 2 postings out of 452 in JS4, a number I read as a statistic
and should have read as a symptom.

A1 was written to stop an allow-list of three job families from dropping good postings.
It did that, and it silently removed the location check from the path for every posting
it rescued. Nothing in JS3's tests caught it, because the tests checked that A1's
intended postings got through and not what else came with them.

## What is here

| | |
|---|---|
| [`APPROVAL.md`](APPROVAL.md) | the proposal, the eight-predicate approval, the fingerprint, refusal/deferral/escalation, the evaluation set, the attention budget — **committed alone, before any gate code** |
| [`REGISTER.md`](REGISTER.md) | data labels and retention, owners, the never-list split into what code enforces and what is only my rule, and the case where the only responsible output is to stop and ask a person |
| [`failure/PREDICTION.md`](failure/PREDICTION.md) | the controlled failure, predicted before `approval/` contained any code |
| [`DECISION.md`](DECISION.md) | ship / narrow / defer / stop, with the evidence and why not the other three |
| [`SIGNOFF.md`](SIGNOFF.md) | Checked, How, Cleared by, Not checked, Not claiming, and the signature |
| [`packet/`](packet/) | the ten documents: brief, data boundary, action surface, plan, gates, premortem, evidence, artifact, audit note with Gap Account, transfer reflection |
| [`graph/graph.md`](graph/graph.md) | every claim and the record it rests on, with the orphan that was removed |
| [`reports/`](reports/) | the evaluation set, the fool-the-agent run, the controlled failure, the review and its reply, amendment A1, the environments, the link check |
| [`FRICTIONAL.md`](FRICTIONAL.md) | what went wrong while building this |
| [`SOURCES.md`](SOURCES.md) | what Claude contributed, and what I accepted, modified and rejected |

## What ran

| | |
|---|---|
| tests | **68**, passing in three environments, three architectures and three Python versions — x86_64 Linux 3.13.18, aarch64 Linux 3.10.12, arm64 macOS 3.14. The three captures read 68, 61 and 63, because the suite grew between them and a capture is not edited to match the present — [`reports/environments.txt`](reports/environments.txt) |
| evaluation set | 7 cases, 4 skipped, **skip rate 57%**; `G4_location` evaluated for **none** of them; **2 of my 7 predictions wrong** |
| fool the agent | 3 SEEDED postings, **2 got through**; F3 scored 10 with Berlin never examined; 1 prediction wrong |
| controlled failure | predicted before any gate code existed; the predicted behaviour is pinned by a test. **Whether the supervised run has been performed is decided by whether `reports/controlled-failure.md` exists** — this row does not assert it |
| claim graph | 18 claims, 1 orphan, **1 claim removed** |
| link check | every packet link resolved and every "contains" citation opened |
| review | 14 findings, **14 judged genuine**, by a read-only Claude session |
| amendment | A1 — the top-level fields enter the fingerprint, because `"narrowed"` had escaped it |

## Run it

```
cd fall-2026/weiting-w/js5-gate-register-run
python3 -m pytest -q
python3 -m proposal.build
python3 -m eval.run_evalset
python3 -m tools.fool_agent
python3 -m tools.review_sheet
python3 -m graph.check_claims
python3 -m packet.linkcheck
```

Then the supervised run, which needs a person:

```
python3 -m tools.approve --approver "Weiting Wang" --decision refuse --reason "..."
python3 -m approval.gate --run
python3 -m proposal.build --narrow-to-locations-ok
python3 -m tools.review_sheet
python3 -m tools.approve --approver "Weiting Wang" --decision approve --reason "..."
python3 -m approval.gate --check
python3 -m tools.controlled_failure
python3 -m approval.gate --run
```

The last three lines are in that order for a reason, and the first published version of
this block had them wrong. `--run` spends the approval, and `tools.controlled_failure`
needs a live one to demonstrate anything, so running `--run` first makes the
demonstration stop at its own step 1 with `R-REPLAY`. `--check` evaluates the
predicates without consuming anything; the demonstration restores the proposal
byte-for-byte, so the approval is still good for `--run` afterwards. Found by
rehearsing this block rather than trusting it — FRICTIONAL.md §4b.

No network, in either phase. Everything reads committed captures from 2026-10-31 and
2026-11-11.

## The honest summary

The gate works: eight predicates, four outcomes, single use, and it refuses the
controlled failure exactly as predicted. The thing it gates was defective, and the
documents around it claimed more than the code did — fourteen times, by a reviewer's
count, all fourteen of which I judged genuine. The decision is **narrow**, not ship.
What `SIGNOFF.md` signs, if it is signed, is not that the agent is correct. The record
says it is not.
