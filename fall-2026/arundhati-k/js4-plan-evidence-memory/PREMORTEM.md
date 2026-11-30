# PREMORTEM.md — shared memory (written BEFORE triggering the failure)

> **Authorship note:** The decisions, judgments, and predictions in this section are mine. I used ChatGPT to help organize and revise some of the wording. See `SOURCES.md` for the AI assistance disclosure.

## The setup (Claude's description of the code, 2026-11-26; prompts below are questions only)

Two kinds of shared memory exist:

- **`state/state.json`** (versioned) has **two writers**:
  - **S6**, at the end of a `day` run, writes one update that applies today's listing.
  - **C-LIVE**, a `live-check` run, writes `live_confirmed` facts after asking each board whether a posting is
    still there.
  Each writer reads a version, works for a while, then writes. Either can run while the other is mid-way.
- **`state/notes.jsonl`** (append-only) is written by **two watchers** after S6: W-GH (Stripe, Figma) and W-ASHBY
  (Notion). Each line names the watcher and the memory version it read. Watchers never write `state.json`.
  Notes can hold text copied from a posting.

The trigger (`python3 run.py premortem --cas off|on`) will make S6 and C-LIVE read the same version and then
both write, in a scratch folder. It can only run after this prediction is committed (gate G-PREMORTEM in code).

## Prediction (my words, committed before any trigger)

*My words, typed in chat 2026-11-30, before any trigger (this replaces my first draft from the same evening, which was never committed or run).*

### 1. Prediction: S6 and C-LIVE Write Conflict

I think a race condition could happen if S6 and C-LIVE both read the same memory version before either one writes. Each process could prepare its update using that older version. If compare-and-set is off, both writes might be accepted, and the second write could overwrite the first one. This could cause some updates to be lost. For example, the memory might keep the day-run changes but lose the latest liveness results, or the other way around.

With compare-and-set on, I expect the first write to succeed and the second write to fail because the memory version has changed. This should prevent one process from silently overwriting the other's updates. Since the plan allows zero automatic stale-write retries, I expect the conflict to be reported and handled rather than retried automatically.

### 2. Watcher Independence

I do not consider the two watchers to be two fully independent opinions. They run the same code and use the same checking logic, so they share the same assumptions and potential bugs. What differs is the board they check and the information they receive from that source.

If both watchers agree, it gives me evidence that the same logic produced consistent results across two different boards. However, it does not count as two independent confirmations because a shared problem in the code could affect both watchers in the same way. I would treat their results as evidence from two different sources, but not as fully independent verification.

## Trigger (filled in after the prediction commit)

*Facts filled in by Claude, 2026-11-30 02:15 EST. The prediction above was committed at `e399cdc9` before these
runs. C-LIVE here is a **SEEDED STAND-IN**: no request is made, and "gone" means "absent from the saved
2026-11-25 listing". It runs in scratch folders under `out/premortem-*`, never in `state/`.*

Both writers read memory v1 (the 2026-11-10 listing). S6 then applies the 2026-11-25 listing (1088 postings), and
C-LIVE writes liveness results for 40 postings.

| run | compare-and-set | order | writes | in memory afterwards | output |
|---|---|---|---|---|---|
| 08 | off | S6 first | both "written" (v2, then v3) | day-2 listing **0 of 1088**; liveness 40 of 40 | `evidence/runs/08-premortem-cas-off-s6-first.txt` |
| 09 | off | C-LIVE first | both "written" (v2, then v3) | day-2 listing 1088 of 1088; liveness **0 of 40** | `evidence/runs/09-premortem-cas-off-live-first.txt` |
| 10 | on | S6 first | S6 written v2; C-LIVE **rejected: stale write (nothing written)**, latest v2 reported | day-2 listing 1088 of 1088; liveness 0 of 40 (not written, must re-read and re-run) | `evidence/runs/10-premortem-cas-on.txt`, `out/premortem-cas-on/rejections.jsonl` |

With compare-and-set off, neither write reported an error. The loss was silent.

## Prediction vs result (my words)

*Typed by me in chat 2026-11-30, after runs 08–10, copied unedited.*

My prediction was mostly correct. With compare-and-set off, both writers reported that their updates were written, but one writer's changes were silently overwritten.

When S6 wrote first, the final memory contained the liveness results for all 40 postings, but none of the 1,088 day-run postings. When C-LIVE wrote first, the final memory contained all 1,088 day-run postings, but none of the 40 liveness results. I had predicted that one update could be lost, and both test orders confirmed this.

With compare-and-set on, the behavior was also as I expected. S6 successfully wrote version 2, but C-LIVE was rejected because it was trying to write using an outdated memory version. This prevented the newer day-run data from being overwritten.

One thing I had not fully considered was what happens to the rejected update. The 40 liveness results were not saved anywhere by the rejected write. They have to be collected again by re-reading the latest memory and running C-LIVE again. So compare-and-set prevents silent data loss, but it does not automatically preserve or merge the rejected update.

Based on this result, I would keep compare-and-set enabled. I would also consider adding a clear recovery process for stale writes, where the rejected writer re-reads the latest version and reruns its work instead of simply stopping. Since my current plan allows zero automatic retries, this recovery would need to be handled explicitly.

One limitation of this test is that C-LIVE was a seeded stand-in. It did not make real requests to the job boards; it used the saved November 25 listing to determine which postings were absent. Therefore, this test demonstrates the memory write conflict, not the accuracy of real liveness checks.
