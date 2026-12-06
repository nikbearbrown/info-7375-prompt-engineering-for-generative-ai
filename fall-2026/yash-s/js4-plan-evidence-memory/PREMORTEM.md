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

**Status:** Run on 2026-12-05, 22:25–22:29 ET (2026-12-06, 03:25–03:29 UTC). This was after this file was committed in `eac5d175` at 22:20:07 ET. The race test itself was committed earlier, in `6051f268`.

*After the trigger, I will record the actual date, commands, test results, memory versions, write-log evidence, and whether the outcomes matched my predictions.*

*Sections 1–5 will remain unchanged after the initial premortem commit.*

*The rest of this section was drafted by Claude Code from the saved evidence in `demo/ce1-race/`. Every value is copied from those files.*

### What was run

**Label: TEST.** Each scenario used **constructed** memory: one empty postings store at version 1, in a temporary folder. The real `memory/` folder does not exist yet and was not created. No request went to any job board.

| What | Result | Evidence |
|---|---|---|
| Full suite with the race tests enabled (`JS4_CONTENTION=1`), Python 3.9.6 and 3.13.5 | 44 tests, **OK, 0 skipped**, on both | `demo/ce1-race/full-suite-contention-py3.9.txt`, `-py3.13.txt` |
| The two race tests, run unchanged, with each test's memory folder kept | Both pass, on both Pythons | `demo/ce1-race/py3.9/`, `demo/ce1-race/py3.13/` (each with `evidence.json`) |
| The two race tests, 20 times on each Python | **20 of 20** pass on each | `demo/ce1-race/repeat-20-py3.9.txt`, `-py3.13.txt` |
| `wrong_versions.py` with `JS4_CONTENTION=1`, after note 10's fix | **8 of 8** wrong versions caught, on both Pythons | `demo/ce1-race/wrong-versions-contention-py3.9.txt`, `-py3.13.txt` |

The commands are in `demo/ce1-race/README.md`, and at the top of each output file.

### Scenario A: the old design (v1.0's lock). The update was lost.

Write log (`demo/ce1-race/py3.13/scenario-A-v1.0-lock/write-log.jsonl`; the Python 3.9 run had the same outcome):

| Time (UTC, 2026-12-06) | Who | Event | Expected | Found | New version | sha256 |
|---|---|---|---|---|---|---|
| 03:26:02.634554 | test | accepted | — | — | 1 | `1e791453…` |
| 03:26:02.635328 | A | accepted | 1 | 1 | 2 | `655a7ef5…` |
| 03:26:02.635786 | B | accepted | 1 | 1 | **2** | `d2dd3ad3…` |

- B checked the version *after* A's version 2 was written, and still found version 1. It read through its handle on the replaced file.
- The final `postings.json` is version 2, written by B. It holds **only `test:B`**, and its sha256 is B's (`d2dd3ad3…`).
- A's accepted version 2 (`655a7ef5…`) matches **no file on disk**. Both writes returned "accepted".

### Scenario B: the revised design (v1.1's stable lock). The stale write was rejected.

Write log (`demo/ce1-race/py3.13/scenario-B-v1.1-stable-lock/write-log.jsonl`; the Python 3.9 run had the same outcome):

| Time (UTC, 2026-12-06) | Who | Event | Expected | Found | New version | sha256 / reason |
|---|---|---|---|---|---|---|
| 03:26:02.639309 | test | accepted | — | — | 1 | `15739ba7…` |
| 03:26:02.640279 | A | accepted | 1 | 1 | 2 | `db690240…` |
| 03:26:02.641240 | B | **rejected** | 1 | **2** | — | stale write: the version changed since this worker read it |
| 03:26:02.642587 | B (rebuild) | accepted | 2 | 2 | 3 | `926cb5a8…` |

- The final `postings.json` is version 3. It holds **both `test:A` and `test:B`**.
- The snapshots `postings.v1.json`, `v2` and `v3` exist, and each one's sha256 equals the write log's sha256 for that version.

### The predictions against what happened

| Prediction | Observed | Matched? |
|---|---|---|
| §1: the old design loses an update. One worker overwrites the other, and both believe they succeeded | Scenario A: A's update is missing, and both writes were accepted | Yes |
| §2: both read v1; Anthropic writes v2; OpenAI writes another v2 from stale v1; the final file lacks Anthropic's changes; both report success | All observed, with A and B in those roles (see difference 1). Two accepted writes were both "version 2" | Yes |
| §2: without snapshots, the final file may be the only record of the overwritten state | No file holds A's version. The write log still records A's accepted write and its sha256, so the loss can be seen afterwards, but A's content cannot be recovered | Partly (see difference 4) |
| §2, §3: the new design rejects the stale write, logs it, rebuilds once, writes v3 with both, and the snapshots keep each version | Scenario B: all observed | Yes, with difference 2 |
| §4: two concurrent workers on constructed memory in a temporary folder; no real memory; no job board; both scenarios; only after the commit | As planned | Yes, with difference 3 |
| §5: stale write rejected; logged; rebuild accepted; versions 1 → 2 → 3; both changes kept; snapshots kept | All six observed, on both Pythons, 20 of 20 times | **Supported** |

**Differences between the prediction's wording and the test:**
1. The test's workers are **A and B with constructed facts** (`test:A`, `test:B`), not the Anthropic and OpenAI watchers. A is the first writer and B the stale one.
2. "Both workers read version 1": the test passes 1 as the version each worker read, and makes no separate read first. In Scenario A, both version checks found 1. In Scenario B, step 6's rebuild is a second write that **the test makes itself**. The watcher's `write_with_one_rebuild` (`watcher.py:381`, `watcher.py:416`) is tested separately, one write after another (`tests/test_shared_memory.py:40`), and was not part of this race.
3. B is paused **after opening its lock target and before requesting the lock**, not while it waits on the lock (IMPLEMENTATION-NOTES, note 7). The result is the same: B's handle stays on the file A replaced.
4. With the old lock and no snapshots, the write log, not the final file, was the only remaining trace of A's write, and it keeps only a hash.

### Found, not predicted

1. **The planted-bug check had a gap.** As committed in `6051f268`, `wrong_versions.py` did not pass `JS4_CONTENTION` to its copies, so the race tests were skipped in every copy, and no wrong version planted v1.0's lock into the real code. It still printed "6 of 6 caught" (`demo/ce1-race/wrong-versions-as-committed.txt`). The fix, after this file's commit, is IMPLEMENTATION-NOTES note 10.
2. **WV7, CE1's fix undone with create-only snapshots kept, is not a silent lost update.** B's stale write passes the version check, then fails with `FileExistsError` when creating `postings.v2.json`, which A had already created. A's version 2 survives, but B's worker **crashes** instead of being rejected cleanly (`demo/ce1-race/wv7-detail.txt`). WV8, v1.0's whole design, makes the stable-lock test FAIL on its assertion, because B's write is accepted.

### Not checked

- S12 did not check these test folders. `evidence.json` was recomputed by `ce1_evidence.py` from the copied files.
- Only one interleaving was tested: B paused at one point, in two threads. The live runs start the workers as two processes (`run_day.py`). Those were not raced here.
- The notes store (`notes.lock`) uses the same `Store` code but was not raced.
- Only macOS was tested, with `fcntl.flock` on the local disk.