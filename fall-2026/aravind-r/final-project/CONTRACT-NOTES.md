# Readback contract notes

## December 20, 2026 — Plant design before scoring

I used the dev meetings to revise the cases before the planted run. The LIVE baseline shows paired fails on C1 and paired passes on C2, C3 and C5. C4 split on ES2010b, then B reversed on regrade. For an already passing clause, loosening wording may preserve unanimous passes. A stricter variant can likewise produce unanimous fails. Neither outcome gives the probe a split. [Baseline ledger](out/dev-live-1/ledger.jsonl), seq 117–131.

I used dev examples to choose plausible boundaries. C1 asks whether combined commitments are recognizable. C2 concerns support from the cited turn versus the surrounding discussion. C3 asks what counts as identifying a responsible person. C4 plants “enough agreement to move on.” C5 asks whether the recap is sufficient to carry out the next action. I kept the five controls meaning-preserving and the 5/5 hits, 0/5 false flags bar fixed. C2 and C5 can still be read mainly as stricter requirements. C1 and C3 were plausible candidates for splits. [Frozen cases](eval/planted-cases.json) · [Forecast](PREDICTIONS.md).

## December 20, 2026 — Earlier decisions, recorded retrospectively at 07:45 EST

- **05:55 EST, before live dev.** I chose overlapping located spans in the same source as the rule for shared evidence. Adjacent, nonoverlapping spans do not qualify. Commit `179eb5fd2` and its [tests](tests/unit/test_step5.py) record the implementation.
- **About 05:55 EST, before live dev.** I cut planted-on-held-out and reserved 30 calls. **About 06:20 EST, after dev.** With 42 calls already used, I approved a planted budget of `260 − 42 − 30 = 188`. The [planted output](out/planted-dev/result.json) records 188 as the allowance.
- **06:02 EST, after live dev.** I kept `nothing_to_ask` as the baseline outcome. I chose the first SEEDED card I approve in clause order for the held-out test, rather than rerunning the baseline until it offered a card. [Baseline](out/dev-live-1/ledger.jsonl) · [Result](out/planted-dev/result.json).
- **06:02 EST, before planted scoring.** I chose the approved card's vague variant as the held-out v0 and the exact approved revision as v1. This replaces the unmodified dataset v0 as the comparison base. Commit `f604875b2` and its [tests](tests/unit/test_step7.py) record the approved-pair guard.

## December 20, 2026 — Gate answer binding

I adopted the recorded-reading check after asking what approving B would write. At `b31df053b`, the gate began requiring a match between the recorded reading and the approval answer. The earlier SEEDED C2 card lacks that reading record. It requires a human rewrite and a new digest before approval. [Gate tests](tests/unit/test_step8.py).

## December 20, 2026 — Approved comparison

At 08:04:32 EST I approved the C2 rewrite implementing A, card `r0-C2-4`, at [ledger seq 92](out/planted-dev/vague-C2/ledger.jsonl). The one-shot LIVE, SEEDED-base comparison used that version. C2 agreement fell from 6/6 to 4/6 on six held-out meetings. Coverage stayed 6/6 for each version. [Result](out/heldout-eval/result.json).
