# First live run — FAILED (kept as evidence)

2026-12-06 22:09 EST. S1 replay succeeded and wrote memory v1 (2,736 postings).

- **Worker A** asked for `...jobs?content=true?content=true`. That was my bug: the copied collector already adds the query. The permission policy **refused** it, and worker A raised `PermissionError`.
- **Worker B** collected its 3 boards and passed S7, then waited at the race barrier until its 1,200 s timeout. That was my second bug: the barrier had no way to learn that A had died.
- **No memory write happened**, so memory stayed at v1. The raw files of this run were deleted to save space; `trace.jsonl` is the evidence.

Both bugs were fixed test first: `tests/test_agent.py` failed before the fix and passes after it.
