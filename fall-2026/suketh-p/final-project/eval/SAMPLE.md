# The sample, counts only

Written by `python3 -B -m fineprint sample` (`fineprint/sample.py`). Which postings were drawn, and into which stratum and split, is in `sample.json`; this page gives counts only.

- `sample.json` SHA-256: `388aeff5634afde38e969a007328666bba530e5bb4602af0bb33a9a88f8b7c27`
- Capture: `runs/2026-12-13-capture-1`. Filter: `variants/v0.2-experience-minimum.json`. Seen list: `eval/seen-keys.json`.
- Seed: `20261213`. Fallback for a short keep pool: `role-level`.
- Seen list made from: film 74da159cf3f157d6f205bc64d2b01b55ce7ad5fd, film-2 74da159cf3f157d6f205bc64d2b01b55ce7ad5fd, js1 99a744371efeab8688ee120cdab3bac0144c7c48, js2 9c1db189e1d5bff23827971314e870ecd8fb1bc7, js3 ae850602c36e548ef255c082acd3555a6c558498, js4 75a49e4abf6ee1857030f7c8749eea98b12ce3b9, js5 41098bdfd5a5b753fa2d41f9b0010b7e46e67e6f.
- Postings in the capture: 3566; left out as named in earlier work, or as a twin of one: 1530 (of which twins: 0).
- Twins (the same text on one board), each group counted once: 103 groups of 264 postings.
- Passed the full filter (kept), unseen: 8; drawn as keeps: 8.
- Came through the fallback: 22, of which 5 the filter had sent to review.
- Pools: keep 8 (unseen postings the filter keeps (fate kept): they pass the full filter); fill 456 (unseen postings that pass the filter's role and level rules but not the whole filter: sent to review, or rejected for reasons other than role and level); reject 402 (unseen postings the filter rejects whose reasons include neither role nor level).

| Stratum | Drawn | Held-out | Development |
|---|---|---|---|
| keep | 8 | 4 | 4 |
| fill | 22 | 11 | 11 |
| reject | 30 | 15 | 15 |
| all | 60 | 30 | 30 |

Keeps wanted: 30; short by 22, of which 22 filled from the fill pool and 0 not filled. Rejects wanted: 30; short by 0.
