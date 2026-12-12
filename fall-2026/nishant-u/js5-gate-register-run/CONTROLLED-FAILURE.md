# CONTROLLED FAILURE — Job-Search Agent 5
Written by Nishant U on 2026-12-12, before the trigger. Drafted with Claude (claude.ai), approved by me. The prediction below is not edited after the run.
- **Prediction:** I will approve today's first review batch (built from memory v6, last seen 2026-11-29). Then a new live run will find that at least one posting in that batch has left its board's list (13 days have passed). That changes memory, so at the effect boundary the fresh fingerprint will not match, and the gate will refuse to write approved/<id>.md with reason fingerprint_mismatch, even though my approval is recorded.
- **Independent check that should catch it:** the gate's fresh fingerprint taken from current memory at the effect boundary (computed by code, not by me re-reading the batch), plus per-job liveness GETs for the batch's Greenhouse entries in the new run, which ask a different endpoint than the board list.
- **Trigger:** approve the batch first, then run the agent live, then try to write the approved file.
- **Expected recovery (reviewed):** build a new proposal from the new memory, review the changed batch myself, and approve again or refuse; never re-use the old yes.
- **If the prediction is wrong** (nothing changed in 13 days), I will say so, and trigger the same failure by an explicit, labeled change to one posting's record in a sandbox copy of memory.

Note, 2026-12-12, before the trigger: the gate's reason code for this is `fingerprint`; my prediction calls it fingerprint_mismatch. Same condition (predicate 4), different name.

Note, 2026-12-12, before the trigger: a live run updates last_seen on every posting it still sees, and last_seen is part of each batch entry, so apply will refuse with `fingerprint` even if no posting left its list. A refusal alone therefore does not confirm my prediction. The evidence for 'at least one posting left' is the new run's diff and per-job checks for the 8 batch keys; I will report those separately from the refusal.
