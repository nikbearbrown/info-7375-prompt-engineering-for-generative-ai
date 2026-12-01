# PREMORTEM — Two Workers Sharing Memory

**Name:** Swathi Baba Eswarappa
**Date:** November 28, 2026
**Written before the two-worker test**

## 1. What failure do I expect?
I think the main problem could happen when two watchers read the same memory version and try to update it. If both save their changes without checking the version again, the second worker could overwrite the first worker's work. This is called a lost update.

## 2. What would go wrong?
One board's updates could disappear from memory even though the watcher processed them. The agent might then show outdated information or incorrectly report which postings are newly listed or previously listed.

## 3. Why could this happen?
In my earlier JS3 approach, `run_loop` rewrote the whole state file. If two workers did that at nearly the same time, the last one to write could replace the other worker's changes.

## 4. How should my JS4 design prevent this?
In JS4, each worker has to provide the memory version it originally read. Before accepting an update, the system checks whether that version is still current. If another worker has already updated memory, the stale write should be rejected. The state should remain unchanged, and the rejection should be recorded in `state/rejections.jsonl`.

## 5. How will I test it?
I will use a controlled sequence instead of depending on timing. Worker A and Worker B will both read the same memory version. Then Worker A will write first. After that, Worker B will try to write using the old version. I will run this sequence against the real memory, which is at version 4 after the live run.

## 6. What do I predict will happen?
I expect Worker A's update to succeed and move memory from version 4 to version 5. Worker B's update should be rejected because it still expects version 4. The state file's SHA-256 hash should stay the same before and after B's rejected attempt, and one new rejection line should be recorded. After B's rejection, Worker A's changes should still be in memory.

If Worker B's write succeeds, then the protection did not work as expected.

Limit: this test controls the order of the two workers' steps; it does not run two processes truly in parallel.
