# artifact

Chapter 15: the usable output, or a precise pointer and a route to reproduce it.

The artifact is the agent, its gate and its tools, run from this folder with Python 3.13 and the standard library only:

| To | Run |
|---|---|
| Watch the boards (a live run) | `python3.13 -m agent` |
| Run with a saved body for a board (a seeded run, labeled so) | `python3.13 -m agent --seed BOARD_KEY=PATH` |
| Approve, check, withdraw or refuse a proposal | `python3.13 tools/approve.py approve proposals/<file>.md` (or check, withdraw, refuse) |
| Build a proposal no run writes, or split one | `python3.13 tools/propose.py constructed`, `p1` or `split` |
| Run the evaluation set | `python3.13 -B tools/eval_harness.py` |
| Check the claims and the packet's links | `python3.13 tools/check_claims.py` |

What it produced is in the record: [approvals.tsv](../approvals.tsv), [proposals/](../proposals/), [eval/results/](../eval/results/) and [state/](../state/). The [README](../README.md) holds the toolchain and the full commands.

## Changelog
- **v1 — 2026-12-08.** Drafted by Claude (Claude.ai) in the review chat at my request, from the record it links; every link is checked by tools/check_claims.py; the decisions are mine.
