# PREMORTEM — Two Workers, One Notes File

## Predicted failure
Two workers write to the same notes.json. If both run at the same time and each reads the file before the other writes, the second writer will overwrite the first worker's notes. Result: notes.json contains only worker_b's output.

## How to trigger it
Remove the file lock from run_workers() and run both workers in two threads simultaneously.

## What the design does
run_workers() holds a file lock while writing. Only one writer can hold the lock at a time. The second writer waits, then appends after the first has finished.

## Independence note
worker_a and worker_b are not independent in the sense the assignment means. They are two different Python functions, but they both run on the same machine, read the same input data, and are both written by Claude following the same instructions. Two copies of the same model reading the same text are not two opinions. This is recorded honestly here.

## Outcome (added after triggering, 2026-11-30)

The failure happened as predicted: without the lock, one worker's notes were completely overwritten. With the lock, all 70 notes survived.

The prediction named worker_b as the survivor. The actual survivor was worker_a. Which worker wins depends on thread timing — whichever thread writes last overwrites the other. The prediction got the mechanism right and the winner wrong. Both are recorded here rather than editing the prediction.
