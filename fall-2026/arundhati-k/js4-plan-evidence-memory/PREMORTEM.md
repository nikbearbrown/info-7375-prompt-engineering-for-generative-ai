# PREMORTEM.md — shared memory (written BEFORE triggering the failure)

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

**[ARUNDHATI]** Was my prediction right? What matched, what did I not predict (for example, that with
compare-and-set on the rejected liveness results are not saved anywhere until C-LIVE re-runs), and what would I
change in the design because of it?
