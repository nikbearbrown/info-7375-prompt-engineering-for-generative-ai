# Brief: Job-Search Agent 5, the gate, the register and the supervised run

*Drafted by Claude (Claude Code) on 2026-12-07; PENDING the author's review. Nothing in this packet is an approval, a sign-off or a human verification.*

## Problem

JS1 to JS4 collected public postings from three ATS boards (databricks and stripe on Greenhouse, spotify on Lever), labelled them against a **fictional** candidate (Priya Nair, F-1 OPT, needs sponsorship), and checked on 2026-11-30 whether they were still open. JS4 left one open question: when may the agent act on a posting? JS5 answers it narrowly. The only action it can take is to append a posting to a local file, `output/approved_shortlist.json`. That file is for manual review. Nothing is applied for, sent or submitted.

## What JS5 does

1. Loads the bundled Nov-30 evidence and checks its hashes ([data boundary](data-boundary.md)).
2. Runs the gate over all 47 postings with a fixed check order. Each posting gets propose, skip, defer or escalate ([gates](gates.md#automated-gate-per-posting)).
3. Builds a fingerprinted proposal of at most 10 postings, valid for 24 hours and for at most 72 hours after the liveness evidence ([gates](gates.md#proposal-and-fingerprint)).
4. Checks any approval record against 17 rules before writing anything. Under the author's NARROW decision, a production record never passes rule 16, so only TEST demonstrations can act ([gates](gates.md#approval-rules-0-16)).
5. Writes one audit line for every run, whatever the outcome ([action surface](action-surface-map.md)).

## Where it stands (written 2026-12-07, updated after D5 on 2026-12-08)

- **The real run proposes nothing.** It ran on the bundled data at the real clock: 47 evaluated, 40 skip, 0 propose, 6 defer, 1 escalate, a strict skip rate of 85.1%. The evidence is more than 72 hours old, so the supervised run deferred ([evidence](evidence.md#real-observations)).
- **The valid path has only been shown in test mode.** It was demonstrated with a SEEDED clock and TEST records, and that is **not a real human authorization** ([evidence](evidence.md#seeded-and-synthetic-demonstrations)).
- **Production records fail closed.** Under the author's NARROW decision (2026-12-08), no production record authorizes anything. A fabricated record was refused by rule 16 and nothing was written ([gates](gates.md#approval-rules-0-16)).
- **The controlled failure behaved as predicted.** A changed proposal was refused, as the prediction committed beforehand said it would be ([evidence](evidence.md#controlled-failure)).
- **No real approval exists.** No live request has been sent, and sign-off is **WITHHELD for production authorization, the author's confirmed final academic sign-off (Sreevarshan Sathiyamurthy, 2026-12-13)** ([audit note](audit-note.md), [human gates](gates.md#human-gates), [../SIGN_OFF.md](../SIGN_OFF.md)).
- **Decision: NARROW**, which is the author's decision of 2026-12-08 and matches Claude's recommendation. The author's policy decisions D5 keep it ([../DECISION.md](../DECISION.md)).

## Packet

| Document | Question it answers |
|---|---|
| [data-boundary.md](data-boundary.md) | What data enters, what never does |
| [action-surface-map.md](action-surface-map.md) | Every action, who may take it, what stops it |
| [plan.md](plan.md) | Phases done, gates pending, next steps |
| [gates.md](gates.md) | Automated gate, approval rules, human gates |
| [premortem.md](premortem.md) | How this fails, and what was done about it |
| [evidence.md](evidence.md) | What was observed, seeded or synthetic |
| [artifact.md](artifact.md) | What was built and how to run it |
| [audit-note.md](audit-note.md) | Critical review findings and gap account |
| [transfer-reflection.md](transfer-reflection.md) | What carries over to other agent work |

The specification is [../APPROVAL.md](../APPROVAL.md), currently v0.7. The author approved v0.2 for implementation only; v0.3–v0.7 are pending the author's review, and the five kinds of approval are kept apart in [gates](gates.md#current-status-2026-12-13). The data register is [../REGISTER.md](../REGISTER.md). The review summary for the author is [../FINAL_REVIEW.md](../FINAL_REVIEW.md).
