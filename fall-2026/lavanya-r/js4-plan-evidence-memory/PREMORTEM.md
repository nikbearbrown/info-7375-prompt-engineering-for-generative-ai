# PREMORTEM — the shared notes file (written before the failure is triggered)

**Written:** 2026-12-06, before any JS4 worker has run and before the failure below has been triggered. The git commit of this file is the timestamp; the trigger's output will be committed after it.

**Provenance:** on 2026-12-06 Claude offered three ideas as a multiple-choice card: lost update, stale "live", and injection. I picked **lost update**. The prediction sentence is Claude's wording of the idea I chose, not my own words. The rest of this file (how to trigger it, what I expect) was drafted by Claude and accepted by me.

## The prediction

> **Lost update.** Worker A (the rule filter) and worker B (the Claude judge) both read the notes file at the same version. A saves, then B saves from its old copy and silently erases A's notes.

## How I will trigger it, on purpose

Two separate OS processes, A and B, share `memory/notes.json`. A barrier forces the bad interleaving:
1. A reads at version *k*.
2. B reads at version *k*.
3. A writes its notes.
4. B writes its notes from the copy it read in step 2.

I run this twice:
- **Wrong version (labeled):** a plain overwrite that ignores the version number. This shows the failure is real.
- **My design:** the `Store.write` compare-and-swap from PLAN.md §7.

The notes are written to a scratch copy under `out/premortem/`, never to the real notes file.

## What I expect (falsifiable)

| Run | Expected result |
|---|---|
| Wrong version | After step 4, the file contains **only B's notes**. A's notes are gone, and no error is raised. |
| My design | Step 4 raises `StaleWrite`, naming base version *k* and current version *k+1*. B then re-reads, re-applies **only its own notes** to version *k+1*, and writes once more, producing *k+2*. The final file has both A's and B's notes for every key. B's retry is a different write (a new base, recomputed), not an identical retry. |

## What I expect my design will **not** catch

Compare-and-swap protects the write, not the read. If B **chose which postings to judge** from a stale read of A's notes, its retry succeeds anyway. It would then have judged a sample drawn from old information. That is review point W6. PLAN.md v1 answers it by recording the notes version B sampled from and checking it at the S5→S6 edge. Whether that check works is part of what the trigger will show.
