# 04 · Plan

One command, `python -m agent.final run --run NAME`, runs one pass of the loop. Each step writes a line to `runs/NAME/loop.jsonl`.

## Steps

| Step | What happens | Code | Evidence on the edge to the next step | Stop / refusal paths |
|---|---|---|---|---|
| **OBSERVE** | for each board in `config/workers.json`: check the budget, build the URL, check the policy, GET, save the raw bytes, parse | `agent/final.py` lines 129–175 | `fetch` line with status, bytes, SHA-256; `parsed` line with the count | off-list host or unknown system: `refused`, recorded, next board. Budget used up: `budget-exhausted`, stop observing |
| **DECIDE** | for each posting: filter v4 score, citizenship, location, R-DEADLINE, R-DEGREE, R-MEMORY, escalation words | `agent/rules5.py outcome()` | `decide` line with evaluated / skipped / escalated / candidates; every skip keeps its reason and quote in `proposal.json` | — |
| **ACT** | best candidates first: a live lookup of each posting's own URL (Greenhouse, Lever; **Ashby has no per-posting lookup, so its items are only checked as present in today's listing**) until 10 items (attention budget), 15 lookups or 180 s; write `proposal.json` and `REVIEW-SHEET.md` | `agent/final.py` lines 192–249 | `lookup` lines; `write` line with the fingerprint | a dead URL means skip; attention budget full: `attention-full`; lookups or time used up: `budget-exhausted`, the rest stay in the queue |
| **RECORD** | memory: first-seen date of every posting; keep my rejections | `agent/final.py` lines 250–266; `agent/store.py` | `record` line with memory version before and after | a stale write is refused by `VersionedStore` |
| **STOP** | exactly one `stop` line with the exit reason | `agent/final.py` lines 267–276 | exit code: 0 finished / attention-full, 3 budget-exhausted, 2 no board refreshed; 5 a gate refusal | — |
| **GATE** (a person) | I read the sheet and the full text, then `decide` with my passphrase; `check` gives the verdict | `decide()`, `check()` | `runs/approvals/*.json`; `gate-check-*.json` | refuse / defer / escalate; see `05-gates.md` |

## Dependencies

OBSERVE → DECIDE needs the parsed postings. DECIDE → ACT needs candidates. ACT → GATE needs the fingerprinted proposal. GATE → use needs APPROVED. Memory feeds DECIDE on the next run.

## The budget, and why it stops

- Limits (`agent/final.py` `LIMITS`, `config/gate.json`, `config/budget.json`): 12 requests, 15 lookups, 180 seconds, 10 items.
- A caller may lower a limit, never raise it.
- The time limit is checked before each board and each lookup, not during one request (each request may take up to 30 s), and not in `check --recheck`. The worst case is therefore above 180 s (review finding 11).
- **There is no language model in the loop.** It stops on a limit or when the boards are exhausted, never because something "said it was done".

## Links

- [the loop's steps in code](../agent/final.py) — "# ---------------------------------------------------------- OBSERVE: one board per iteration"
- [the exits](../agent/final.py) — "EXITS = {\"finished\": 0, \"attention-full\": 0, \"budget-exhausted\": 3, \"no-board-refreshed\": 2}"
- [the live run's step log](../runs/final-live-20261219/loop.jsonl) — "\"step\": \"stop\", \"exit\": \"attention-full\""
- [the gates](05-gates.md#the-gate) — "fingerprint"
