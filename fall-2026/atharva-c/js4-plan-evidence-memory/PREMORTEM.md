# PREMORTEM.md — how the shared memory will fail

**Written:** 2026-11-29 (UTC 2026-11-30), **before** the failure was triggered and before Day 1 or Day 2 ran. The same prediction is in PLAN.md v1.0 section 8, committed in `3586d97` before any code. The results section at the bottom is added only after the trigger runs, and this part is not edited afterwards.

## The prediction

Workers A and B share `notes/notes.json`. **I predict a lost update.** Both workers read notes version N. A writes N+1 with its notes. B then writes its own copy, built from N, and that copy has no A notes in it. A's notes for this run disappear without any error. Nothing downstream would notice: S7 would build a shortlist from B's notes alone, and memory would record `a_keep` from whatever was left.

Why I expect this to be the failure, not something else: each worker reads the whole file, changes its own part, and writes the whole file back. Any read-modify-write on a shared file without a version check fails this way as soon as two writers overlap. In JS3, `out/seen.json` was a plain overwrite with exactly this shape.

## How I will trigger it

`python3 -m agent.premortem` uses scratch stores under `out/premortem/` (not the real notes file) and the same `agent.notes.worker_write` that the run uses, on the first 20 postings of the Nov 23 seed. The interleaving is fixed, not left to timing:

1. A reads version N.
2. B reads version N.
3. A writes.
4. B writes, from what it read in step 2.

This runs twice:

- **(a) With the design (compare-and-swap):** prediction: step 4 is rejected as a stale write and logged. B re-reads N+1, rebuilds only its own entries on top of it, and writes N+2. Both A's and B's notes are present at the end.
- **(b) With the version check turned off** (`Store.write_unchecked`, a test-only path that no agent step calls): prediction: step 4 succeeds and A's notes are gone.

Pass/fail for my prediction: in (b), the final notes contain 0 A notes; in (a), they contain 20 A notes and 20 B notes, plus exactly one line in the rejection log.

## A second risk I am not triggering

Both workers read the same posting text, and B reuses four of A's regexes. If those regexes are wrong, the two workers agree on the same wrong answer, and agreement looks like confirmation. This is an independence failure, not a write failure. It is measured in `WORKERS.md`, not triggered here.

## Results

*(added after running; see below)*
