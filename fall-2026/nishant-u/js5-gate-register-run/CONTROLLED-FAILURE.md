# CONTROLLED FAILURE — Job-Search Agent 5
Written by Nishant U on 2026-12-12, before the trigger. Drafted with Claude (claude.ai), approved by me. The prediction below is not edited after the run.
- **Prediction:** I will approve today's first review batch (built from memory v6, last seen 2026-11-29). Then a new live run will find that at least one posting in that batch has left its board's list (13 days have passed). That changes memory, so at the effect boundary the fresh fingerprint will not match, and the gate will refuse to write approved/<id>.md with reason fingerprint_mismatch, even though my approval is recorded.
- **Independent check that should catch it:** the gate's fresh fingerprint taken from current memory at the effect boundary (computed by code, not by me re-reading the batch), plus per-job liveness GETs for the batch's Greenhouse entries in the new run, which ask a different endpoint than the board list.
- **Trigger:** approve the batch first, then run the agent live, then try to write the approved file.
- **Expected recovery (reviewed):** build a new proposal from the new memory, review the changed batch myself, and approve again or refuse; never re-use the old yes.
- **If the prediction is wrong** (nothing changed in 13 days), I will say so, and trigger the same failure by an explicit, labeled change to one posting's record in a sandbox copy of memory.

Note, 2026-12-12, before the trigger: the gate's reason code for this is `fingerprint`; my prediction calls it fingerprint_mismatch. Same condition (predicate 4), different name.

Note, 2026-12-12, before the trigger: a live run updates last_seen on every posting it still sees, and last_seen is part of each batch entry, so apply will refuse with `fingerprint` even if no posting left its list. A refusal alone therefore does not confirm my prediction. The evidence for 'at least one posting left' is the new run's diff and per-job checks for the 8 batch keys; I will report those separately from the refusal.

## Results (written after the trigger)
Written 2026-12-12, after the trigger, from the files committed with it. The prediction and both notes above are unchanged. Nishant U ran each step in their own Git Bash; Claude wrote this section from the saved files and the commands' printed output as Nishant U reported it.

1. **Prediction.** As written above: a posting in the approved batch will have left its board's list, so memory changes, the fresh fingerprint does not match, and the gate refuses with `fingerprint_mismatch` (the gate calls it `fingerprint`; see the first note).
2. **Input.** Decision `approved/decisions/d-2026-12-12-01.json`: approver Nishant U, batch fingerprint `b7b503c84316…` (typed prefix `b7b503c84316`), 8 batch keys from proposal `2026-11-29-r6-live-e278d802d205.json` (memory v6, run `2026-11-29-r6-live`, created 2026-12-12T15:26:00Z, recorded 15:30:29Z). Refusals in effect: one, `greenhouse:faire:8623235002`.
3. **Action.** `python -m agent5 run --live --run-id 2026-12-12-r7-live` (lists fetched 2026-12-12T15:31:04–07Z), then `python -m agent5 apply --decision d-2026-12-12-01`.
4. **Reported outcome.** The run said memory v6 → v8 and exit `incomplete` (57 per-job checks unchecked). apply printed `refused by the gate`, reasons `["fingerprint"]`, fresh fingerprint `d0279f09eec5aaad…`. No `approved/d-2026-12-12-01.md` was written.
5. **Observed outcome (checked against the files, not the printout).**
   - `greenhouse:faire:8610263002` is absent from the r7 faire list body, is in W-GH `diff.json` `gone_from_list`, its per-job GET in `W-GH/checks.json` returned **404 → gone**, and memory moved it from `live` (v6) to `gone` (v8, `last_checked` 2026-12-12T15:31:06Z, `last_seen` left at 2026-11-29T22:35:55Z). This is confirmed by the diff and the per-job check, independently of the refusal.
   - The other 7 batch keys are still listed, still `live`, were not per-job checked (only gone-from-list keys are), and changed only `last_seen` (2026-11-29 → 2026-12-12).
   - Rebuilding offline from memory v8 plus the current refusals gives the same fresh fingerprint `d0279f09…`: 8610263002 is dropped and the freed round-robin slot goes to `ashby:poshmark:cf124dba-3990-4b1b-bdd3-f7db31b1a011` (new in r7, `accept`, not in memory v6).
6. **Gap between prediction and observation.**
   - The prediction held: one posting left (8610263002), and the gate refused at predicate 4. Reason name differs as already noted (`fingerprint`, not `fingerprint_mismatch`).
   - The refusal is over-determined. The 7 `last_seen` changes alone would have produced the same refusal (second note), so the refusal is not evidence that a posting left; the diff and the 404 are.
   - Not predicted: the fresh batch also changed membership (a new poshmark posting I never reviewed entered it). Approving the old fingerprint would have covered a posting I never saw; the gate stopped that too.
   - Not predicted, a gap in the agent: the gate's refusal was printed but **not written to `approved/outcomes.jsonl`**. The only record of it is this file and the terminal. `outcomes.jsonl` still holds only my earlier refusal.
   - Not predicted, a gap in the agent: apply rebuilds with the decision's run (r6) for `body_sha256`, so the fresh batch gives the r7-only posting cf124dba the r6 poshmark list-body hash (`6985a2f8…`), not the r7 one (`f1f2d702…`). The fingerprint still changed, but that one provenance field in the fresh batch is wrong.
   - The run exited `incomplete`: 57 of 63 gone-from-list Greenhouse keys were not per-job checked. None of them is a batch key, so the batch result does not depend on them.
7. **Containment / recovery.** Containment worked: no approved file, and the decision cannot be reused (the fingerprint no longer matches any batch the agent can build). Recovery step 1: a new proposal from run `2026-12-12-r7-live` and memory v8 with my refusals applied, for me to review and then approve or refuse. Nothing is approved or applied by the agent.
8. **Remaining uncertainty.** One posting from a 13-day gap and one run is a single case, not a rate. The 57 unchecked keys could hide more departures elsewhere in memory. A 404 shows the job endpoint is gone today, not why. The refusal-not-logged and r6 body-hash gaps are unfixed.
