# 04 · Plan

> Drafted by Claude Code (2026-12-20) from the files it links. It restates; it decides nothing. Every link names, in
> a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it.

## The plan Akshit accepted

Phases in priority order: the core loop, gates and tests first; then evaluation; then the controlled failure and
the audit; then the packet, the stranger run and the demo; MCP last
([DECISIONS.md, D8](../DECISIONS.md) <!-- says: "| D8 |" -->). The contract and the test cases came before any code:
the contract was signed on 2026-12-19, and the code is written from it
([CONTRACT.md](../CONTRACT.md) <!-- says: "Code and tests are written **from** this contract, after it is signed." -->).

## The order of a run

1. **G0**: the persona, approved in a terminal.
2. **Stage 1, fetch**: canary, board resolution with LLM alias suggestions, postings saved with SHA-256.
3. **Stage 2, decide**: G1 on the saved responses only.
4. **Held-out labels**: Akshit labels the held-out postings from those same saved responses and commits the labels.
5. **Stage 3, verdict**: rules, second opinion, Form D, verdicts and cards.
6. **Replay**: every verdict rebuilt from the committed run.

Steps 4 and 5 are in that order so that the labels come first, by commit time (see [07](07-evidence.md) <!-- says: "The labels came first, by commit time." --> for
what that rests on)
([CONTRACT.md §8](../CONTRACT.md#run-stages) <!-- says: "My labels and SponsorScout's verdicts judge exactly the same postings, and the labels provably come first." -->).

## What happened, in order

| When (2026-12-20, ET unless stated) | Step | Record |
|---|---|---|
| 2026-12-19, before the run | contract signed; test cases; premortem with the controlled-failure prediction | [06-premortem.md](06-premortem.md) <!-- says: "**This is my controlled failure.**" --> |
| before the run | held-out set of 30 drawn with seed 7375 and committed | [eval/heldout_companies.sha256](../eval/heldout_companies.sha256) <!-- says: "4e28848903417c07966cc2104e5bc286d0006f60e2cf0710a9db0b8ba87d164b" --> |
| 04:33 UTC | live-3: G0, then stage 1 (`done`) | [run_log.jsonl](../out/runs/live-3/run_log.jsonl) <!-- says: "G0 approved" --> |
| 05:50 UTC | stage 2 (`done`): 84 boards decided | [run_log.jsonl](../out/runs/live-3/run_log.jsonl) <!-- says: "every proposed board was decided" --> |
| 09:06 | held-out labels committed, before stage 3 | [eval/heldout_labels.sha256](../eval/heldout_labels.sha256) <!-- says: "21bdc5f56cd311defe85357b86d4c84b0204624fdff95757143fa91bbcba2f03" --> |
| 09:12 | the controlled failure, caught and recovered | [CONTROLLED_FAILURE.md](../experiments/CONTROLLED_FAILURE.md) <!-- says: "## 6. How I recovered" --> |
| 09:18 | stage 3 (`done`); replay `done` | [run_log.jsonl](../out/runs/live-3/run_log.jsonl) <!-- says: "2026-12-20T14:18:39+00:00" --> |
| after stage 3 | unresolved audit drawn (committed before checking), checked by Akshit; evaluation | [eval/audit_companies.sha256](../eval/audit_companies.sha256) <!-- says: "0e691e6cd6065134389da6c021752f203767e7ec4aa56179cb5c644da7a1ecfe" --> |

## Where the plan changed

- **Stage 2 can also stop with permission-denied**: the contract's one dated amendment (2026-12-19)
  ([CONTRACT.md, Amendments](../CONTRACT.md#amendments-dated) <!-- says: "2026-12-19: Stage 2 can also end with permission-denied." -->).
- **Two failed live runs before live-3**: live-1 ended without a stop reason; live-2 crashed on a Windows file lock.
  A bounded retry was added before live-3 ([README.md](../README.md) <!-- says: "**Did not run, or did not finish:**" -->).
- **The controlled failure used a held-out company**, because no development company met the plan's conditions
  ([CONTROLLED_FAILURE.md §2](../experiments/CONTROLLED_FAILURE.md#2-which-company-i-used-and-why) <!-- says: "That's a change from my plan, and I'm recording it as one." -->).
- **No rule changed after the run.** On 2026-12-20, before labeling, Akshit asked what loosening the seniority and
  years rules would take; he then labeled under the signed rules, and no rule changed after the labels were
  committed.
