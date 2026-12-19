# Transfer reflection — Final project

*Packet document 10 of 10 (Chapter 15). The evidence summary was drafted by Claude Code on 2026-12-19. **The decision and the reflections are mine,** written after the audit.*

## The evidence the decision rests on

| What | Result | Where |
|---|---|---|
| Development evaluation | 10 of 10 new cases; 53 of 53 JS5 cases | [evidence.md §2](evidence.md#2-fixture-output-synthetic-historical-or-simulated-data-no-network) |
| Held-out evaluation, once (enriched sample) | 21 of 30. S1 0 of 8, S2 15 of 16, S3 6 of 6. Misses not measurable (no keep labels); wrong keeps 2 of 8 proposed; reasons 30 of 30 | [heldout.json](../evaluation/results/heldout.json) |
| Authorization rewording | Development 3 → 10 of 10 after the tuning; held-out 2 → 3 of 10 | [rewording-heldout.json](../evaluation/results/rewording-heldout.json) |
| The deliberate failures D1–D5 | D1–D4 met their saved checks (D2's "skip" for H01–H08 comes from JS5's recorded liveness, not from agent code); D5 not fully met, in my judgment (H16 and H17 partial; H18 not a keyword-only test). The first report predates the tuning; the saved run with the tuned code (2026-12-19, against `3cd00945`) gives the same result for every case | [first report](../evaluation/results/failure-cases-20261218T070659Z.json); [with the tuned code](../evaluation/results/failure-cases-20261219T091457Z.json) |
| The controlled failure | Refused (`card_changed`, on the page and in the gate log); the independent check confirmed the raw-file change (exit 1) and the restore (exit 0), not the refusal itself; my recovery decision: `needs_advice` | [pre-mortem.md, Results](pre-mortem.md#results) |
| Tests and planted wrong versions | Saved runs of 2026-12-19, after the preflight fix: 218 pass on Python 3.9.6 and 3.13.5; 109 of 109 wrong versions caught, 0 known gaps. Against `3cd00945`: 217 pass; 108 of 108 caught | [evidence.md §7](evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs); [§6](evidence.md#6-saved-re-runs-after-the-audit-corrections) |
| The README from a clone | Claude Code's preflight from a local clone (not GitHub, not a stranger): it found a README error and a `check_reuse.py` bug (fixed); after the fix, every command of the proposed README's quick path and full run ran in that clone. The stranger run has not happened yet | [evidence.md §7](evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs); [STRANGER-RUN.md](../STRANGER-RUN.md) |
| The independent audit | Ran once (2026-12-19, $4.23): 11 findings. My verdicts: 8 genuine, 2 partially genuine, 1 false positive | [audit-note.md](audit-note.md) |

## My decision: ship, narrow, defer or stop

## One task I will hand to an agent more readily

## One task I will keep practicing myself
