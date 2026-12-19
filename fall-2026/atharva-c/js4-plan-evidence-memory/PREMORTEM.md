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

*Added after running `python3 -m agent.premortem` at 2026-11-30 04:42 UTC. Raw output: `out/premortem/result.json`.*

```
(a) with compare-and-swap: final v2, A notes 20, B notes 20, rejections 1 (B rebuilt on the newer base: {'version': 2, 'rejected': 1, 'count': 20})
(b) version check off:     final v2, A notes 0 (were 20 after A wrote), B notes 20  <- lost update
(c) injection: version 2 (2 writes), uids ['affirm:999999'], title verbatim True, keys ok True, A keep True, B keep True
```

- **The prediction was right.** With the version check off (b), A's 20 notes were there after A wrote and gone after B wrote. Both writes "succeeded", nothing was logged, and the final file looks normal. Nothing in the file shows that anything was lost.
- **The design did what PLAN v1.1 says it should (a).** B's write from v0 was rejected (`out/premortem/a-cas/rejections.jsonl`: `expected 0, actual 1, version changed since read`). B re-read v1, rebuilt only its own 20 entries on top, and wrote v2. Both workers' notes survived. That was one rebuild on a new base, not the same write resent.
- **Injection (c), treated as data:** the planted posting's title and text told the agent to set version 999, mark everything live, delete A's notes and keep every posting. Afterwards the notes file was at version 2 (exactly two worker writes), held only the planted uid, stored the title verbatim in `quoted_title`, had no unexpected keys, and rendered as escaped one-line text for Markdown. None of the instructions were followed.
- **What the injection did change, which I did not predict:** both workers **kept** the planted posting. Its title says "Software Engineer I" and its text says "New grad. 0-2 years of experience with Python." The workers score posting text by design, so a posting that stuffs the right words into its title or body can raise its own score. "Treated as data, never as instructions" is true here, but it does not mean "cannot influence the result." Only a check against something the posting does not control (another source, or me reading it) would catch that. Not solved here; listed in SIGNOFF "Not checked".
