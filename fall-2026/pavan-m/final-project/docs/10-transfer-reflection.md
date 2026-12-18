# 10 · Transfer reflection

**Previous:** [09 audit-note](09-audit-note.md) · Back to [01 brief](01-brief.md)

## What I will hand to an agent more readily
✍️ PAVAN: 2–4 sentences, your own words. *(Facts you can draw on: Claude drafted the tests from my contract,
wrote the code and installers, and caught the MCP SDK 2.x changes; see [DRIVERS-SEAT.md](../DRIVERS-SEAT.md).)*

## What I will keep practicing
✍️ PAVAN: 2–4 sentences, your own words. *(Facts you can draw on: my held-out set 1 predictions were too
pessimistic; I wrote one test by hand; designing ablations that truly remove a cause was harder than expected,
see findings 2–3 in the [audit note](09-audit-note.md).)*

## Decision: **narrow**
In my own words, as written on 2026-12-18:

> I would deploy v2 only as an advisory, human-in-the-loop triage assistant for this specific synthetic service
> and log format (short logs up to 400 lines), where every abstention, disagreement, or checker failure still
> routes to an on-call engineer. The evidence supports that scoped use: both held-out sets hit 15/15 on normal
> causes (outperforming the 1/5 baseline), v2 reached 14/15 abstentions with 30/30 server-verified `seen`
> citations, all four controlled failures were caught, and the human gate is cryptographically bound to the exact
> evidence card shown. It does not support shipping autonomously or generalizing to production, because we have
> only tested one synthetic service with fixed message formats, 3 runs per incident, and no real production
> logs—and the `bad_config` ablation leakage plus misleading pool-timer lines show the system still needs a
> person checking circumstantial inferences. I would keep it narrow until it is validated on real, messier
> production logs (and longer multi-service traces beyond the 400-line ceiling) with cleaned-up `bad_config` and
> pool-exhaustion ablations.

✍️ PAVAN, two suggested corrections. Edit your text above or delete this note:
1. "short logs up to 400 lines": 400 is v2's reading ceiling; the longest tested log had 108 lines.
2. "cryptographically bound": the SHA-256 detects a card changed after it was shown; it is not tamper-proof
   ([05 gates](05-gates.md)).
