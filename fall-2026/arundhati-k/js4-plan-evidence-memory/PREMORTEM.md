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

**[ARUNDHATI]** Predict ONE way this shared memory will fail. Be specific: which writer reads which version, who
writes first, and what wrong thing (or missing thing) ends up in memory afterwards. Also say what you expect to
see when compare-and-set is ON instead.

**[ARUNDHATI]** Are the two watchers independent? (Two copies of the same model or code reading the same text are
not two opinions.) Say what they share, what is actually different, and what that means for trusting a note that
both of them agree on.

## Trigger (filled in after the prediction commit)

_Not run yet._
