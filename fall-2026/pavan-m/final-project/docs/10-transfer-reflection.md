# 10 · Transfer reflection

**Previous:** [09 audit-note](09-audit-note.md) · Back to [01 brief](01-brief.md)

## What I will hand to an agent more readily
Next time, I will hand off boilerplate scaffolding, two-phase installer scripts, and routine parsing or logging edits more readily—anything guarded by a strict check behind it. In this project, those tasks were safe to delegate because pytest caught regressions, the seen check verified tool-returned lines at the server boundary, and install_cf_d.py refused to write the trigger until PREDICTIONS.md was already committed. As long as an independent test or gate enforces the constraint, I can delegate the mechanical wiring without risking silent drift.

## What I will keep practicing
I want to keep practicing writing pre-implementation tests by hand (like tests/test_pavan.py before LogTools existed) and calibrating my pre-run predictions—on held-out set 1, I was way too pessimistic about Claude's abstention rate. I also need to get sharper at designing ablations that cleanly remove a cause without leaving behind circumstantial clues, since abl-02, abl-04, and abl-07 all leaked hints (pg_hba.conf, slow-query warnings, and postgres-replica:5432) that invited guesses.

## Decision: **narrow**
In my own words, as written on 2026-12-18:

> I would deploy v2 only as an advisory, human-in-the-loop triage assistant for this specific synthetic service
> and log format (short logs like those tested, up to 108 lines), where every abstention, disagreement, or checker failure still
> routes to an on-call engineer. The evidence supports that scoped use: both held-out sets hit 15/15 on normal
> causes (outperforming the 1/5 baseline), v2 reached 14/15 abstentions with 30/30 server-verified `seen`
> citations, all four controlled failures were caught, and the human gate is bound by a SHA-256 of the exact
> evidence card shown. It does not support shipping autonomously or generalizing to production, because we have
> only tested one synthetic service with fixed message formats, 3 runs per incident, and no real production
> logs—and the `bad_config` ablation leakage plus misleading pool-timer lines show the system still needs a
> person checking circumstantial inferences. I would keep it narrow until it is validated on real, messier
> production logs (and longer multi-service traces beyond the 400-line ceiling) with cleaned-up `bad_config` and
> pool-exhaustion ablations.


Edited on 2026-12-19 for accuracy: narrowed "up to 400 lines" to "up to 108 lines" (longest tested log) and changed "cryptographically bound" to "bound by a SHA-256 of the exact evidence card shown."
