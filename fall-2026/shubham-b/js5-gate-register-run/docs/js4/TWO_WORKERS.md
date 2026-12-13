# Two workers, one notes file (Step 2.3, Chapter 12)

## The two watchers

| | `gh` | `ashby` |
|---|---|---|
| Boards | `greenhouse/stripe`, `greenhouse/figma` | `ashby/ramp`, `ashby/linear` |
| Process | its own OS process (`python -m job_search_agent.js4 watch --watcher gh`) | its own OS process |
| Reads | memory (newest version), its boards' lists, Greenhouse per-job endpoints | memory, its boards' lists |
| Writes | its own `days/<day>/<run>/gh/`; memory versions, posting keys `greenhouse/...` only | its own folder; memory, keys `ashby/...` only |
| Scoring | FILTER.md v0.3 and the JS3 claim labeller | the same code |

They run at the same time and write to the same notes file: the versioned memory. Day 1 showed it
is a real shared resource: gh's first write was rejected because ashby had already written
(`docs/js4/MEMORY.md`).

## Are they independent? Mostly not, and here is where

- **Different inputs.** They watch different employers through different APIs, so a posting
  appears in only one of them. In that sense neither checks the other: they cover different ground.
- **The same judgment.** Both score and label with the same deterministic code (FILTER.md v0.3,
  the same regexes). A blind spot in that code (for example, reading the location string and
  missing Ashby's remote flag, which K3 caught 14 times) is in both. If both watched the same board,
  they would agree every time, and the agreement would be worth nothing: it would be one opinion
  computed twice.
- **The same model, once.** Only O2 uses a model, once per run, and it summarises the merged trace.
  There is no second model reading the same text. Two copies of Claude reading the same posting
  would not be two opinions either.
- **Shared failure modes.** Both depend on the same allow-listed fetcher, the same memory code, the
  same clock, the same budget table and the same persona file. A bug in `memory.write` breaks both.
- **What is independent.** The checks that read a different source (K1 per-job endpoint, K2
  employer dates, K3 and K5 structured fields) and the O1 recount from the files on disk do not
  share the watchers' reading of the list text. They are where a disagreement can surface.

So the two watchers are two **workers**, not two **witnesses**. The design treats them as workers:
it gives each one exclusive ownership of its keys (M3) and serialises their writes (M1, M2), and
it looks for independent evidence in the checks, not in the second watcher.

## Premortem and injection

`docs/js4/PREMORTEM.md`: the prediction (committed before the first watcher wrote
the real memory), how it was triggered, and what the design did. Posting text in the notes is
data: the injected posting is stored as a string, changes no status, and the one model reading
it did not follow it. O3 would have rejected a summary that did.
