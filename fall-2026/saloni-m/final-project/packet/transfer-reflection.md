# 10. Transfer reflection

prev: [audit note](audit-note.md) · back to [brief](brief.md)

## What I will hand to an agent more readily

SALONI-WRITES: 3–5 sentences. Facts you can draw on: Claude wrote most of `optc/` from a contract it also drafted (commit order `a362a8ba` → `c61790cb`); every contract test passed at first run (so the tests were the agent's own, and that tells you little); the mechanical collection and split (`scripts/collect.py`); porting the v0.2 regexes; drafting packet text.

## What I will keep practising myself

SALONI-WRITES: 3–5 sentences. Facts you can draw on: you labelled 40 postings by hand from the live pages; the Ginkgo refusal the regex missed; deciding what counts as "too senior"; the gate decisions; choosing which failure to trigger and predicting it.

## The decision: ship, narrow, defer, or stop

SALONI-WRITES: pick one and give the evidence. Facts to weigh:
- held-out result: [evidence §4](evidence.md#4-held-out-evaluation) (PASS/FAIL, unsafe count, open x/20, refuses x/20);
- the two known extractor gaps (F13, F14) that produce **apply** on a refusing posting;
- how many answers were FRAGILE (they depend on a hiring-lag guess with no data);
- the coverage: Massachusetts, Greenhouse only, and the H-1B extract is historical.

A decision of **narrow** would name the narrower use (for example: "a liveness and explicit-refusal
screen that never says apply on its own; apply and network-first stay a person's call"). A decision
of **ship** must say who for and why the evidence supports it.
