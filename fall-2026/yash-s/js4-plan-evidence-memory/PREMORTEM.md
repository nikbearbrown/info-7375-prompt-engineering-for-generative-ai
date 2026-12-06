# PREMORTEM — Shared Memory, Job-Search Agent 4

*This premortem records my predictions before intentionally triggering the shared-memory failure. The predictions are based on the CE1 counterexample identified during the review of PLAN.md v1.0 and the changes I approved in PLAN.md v1.1. These are expected outcomes, not actual test results.*

**Written on:** December 5, 2026

**Committed in:** To be filled with the Git commit hash after this file is committed. The commit timestamp will establish that these predictions were recorded before the deliberate failure demonstration.

## 1. The failure I predict

I predict that two workers updating the same shared memory could cause a lost update if they use the old locking design.

For example, both the Anthropic and OpenAI watchers might read memory version 1 at approximately the same time.

The Anthropic worker could acquire the lock first and update the memory to version 2. However, the old implementation locks `postings.json` itself and then replaces that file using an atomic rename.

The OpenAI worker might already be waiting on a lock associated with the original file. When it finally acquires that lock, it could read the outdated version 1 and write its own version 2.

As a result, the OpenAI worker could overwrite the Anthropic worker's changes. Both workers might believe their updates succeeded, even though the shared memory lost information.

I expect this failure to occur with the old design because locking a file that is later replaced does not necessarily protect the new file.

## 2. What I expect to see if it happens

With the old locking design, I expect the following results:

- Both workers initially read memory version 1.
- Anthropic writes its changes as version 2.
- OpenAI reads the stale version 1 and writes another version 2.
- The final memory contains OpenAI's changes but is missing some or all of Anthropic's updates.
- Both workers may report successful writes, even though one update was lost.

If the old design does not preserve immutable snapshots, the final memory file may be the only remaining record of the overwritten state.

With the new design, I expect the write log to show that the second worker attempted a stale write and was rejected. I also expect the snapshots to preserve the accepted versions so I can compare them afterward.

## 3. What I expect my design to do

Under PLAN.md v1.1 §7, my revised implementation uses a separate, stable lock file called `memory/postings.lock`.

The lock file is never replaced when the memory changes. Each worker must acquire this lock before checking the current memory version.

While holding the lock, the worker reopens `postings.json` by its path and checks whether the version is still the one it originally read.

I expect the following sequence:

1. Both workers read version 1.
2. Anthropic acquires the stable lock and successfully writes version 2.
3. OpenAI acquires the lock afterward and rereads the current memory.
4. OpenAI discovers that version 2 exists, so its attempted update based on version 1 is rejected as stale.
5. The rejected attempt is recorded in the write log.
6. OpenAI reloads the latest memory, rebuilds its update once, and successfully writes version 3.

I expect the final memory to contain valid information from both workers without losing either update.

I also expect the versioned snapshots to preserve the accepted changes, allowing an independent checker to confirm what happened.

## 4. How I will trigger it on purpose

I will use the CE1 race-condition test created for JS4.

The test will use two concurrent workers operating on constructed memory inside a temporary directory. It will not modify the real `memory/` files or make requests to any job board.

Both workers will begin by reading version 1.

The test will deliberately control their execution order so that one worker starts an update while the other is waiting for the lock.

I will run two scenarios:

**Scenario A: Old locking design**

The test will reproduce the original design that locks the memory file itself and replaces it during an update. I expect this scenario to demonstrate how one worker can overwrite another worker's changes.

**Scenario B: Revised locking design**

The test will use the stable `postings.lock` file, reread the version by path, and reject stale writes. I expect it to preserve both workers' changes after the second worker rebuilds its update.

I will compare the resulting memory contents, version numbers, and write logs for both scenarios.

These tests will be executed only after this premortem is committed in Git.

## 5. How I will know whether my prediction was right

My prediction will be supported if the old locking design loses an update under the controlled execution order, while the revised design prevents that loss.

For the old design, I expect the test to demonstrate that one worker's changes are missing from the final memory, even though both workers attempted to update it.

For the revised design, I expect to see:

- A stale write rejected rather than silently accepted.
- A write-log entry recording the rejection.
- An accepted rebuild using the current memory version.
- Memory versions progressing from 1 to 2 to 3.
- Final memory containing the valid changes from both workers.
- Preserved snapshots that allow the updates to be checked afterward.

My prediction would be wrong if the controlled test cannot reproduce the expected old-design failure, or if the revised implementation still loses an update.

I would also consider the revised design unsuccessful if it silently accepts stale writes, produces inconsistent version numbers, or fails to preserve both workers' changes.

If the results differ from these predictions, I will record the actual behavior and supporting evidence instead of changing my original expectations.

---

## Results of the Deliberate Failure Demonstration

**Status:** Not run yet.

*After the trigger, I will record the actual date, commands, test results, memory versions, write-log evidence, and whether the outcomes matched my predictions.*

*Sections 1–5 will remain unchanged after the initial premortem commit.*