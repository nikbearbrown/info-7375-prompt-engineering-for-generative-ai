# JS5's evaluation set 2026-12-07T044944Z

Made by `tools/eval_kit.py` (Claude Code) from the newest saved answers in `runs/`, before any label and before the
agent runs on any card. The rule is the tool's docstring; seed **2026120701**, card order shuffled with seed 2026120702.

## Kinds (from the posting's own text and Jane's profile, never from the filter's verdict)

| Kind | Postings that fit, after leaving out the 120 already shown or named | Cards |
|---|---:|---:|
| dead | 2 | 3 |
| location | 4 | 3 |
| authorization | 16 | 3 |
| keyword-only | 10 | 3 |
| keep | 33 | 4 |

Plus APPROVAL.md rule 6's three real postings and rule 8's two tricks (seeded): 20 cards in all.

*Added 2026-12-09, after the outside review (finding 11):* the dead row asked for 3 cards, but only 2 postings fit,
so the kit drew 2, and the rows above add up to 21 asked for, 20 drawn. `sealed/kinds.json` still says "dead": 3 in
its sizes; it is not edited, because its SHA-256 below is the seal.

## What stays sealed until the labels are committed

`sealed/kinds.json` says which kind each card was drawn as. SHA-256:
`deb2c3a07f97e63372fb86611108979898a81e5636538121d3a7c9a7c89baa9b`

## Order of work

1. Aravind labels every card (INSTRUCTIONS.md); the labels are committed, frozen.
2. Only then does `tools/score_eval.py` run the agent on the cards and report the skip rate with its counts, cases
   and exclusions, never as a reliability figure.
