# PREMORTEM — written before the failure was triggered

**2026-11-28 · committed before any trigger script exists and before any run of the agent.**

## Executive summary

Before running the two workers, this file predicts one way their shared memory will fail and
what the design will do about it. The failure is then triggered on purpose, and the result is
written up separately (`WORKERS.md`), so the prediction cannot be adjusted to fit what happened.

## The prediction (Smit's choice, 2026-11-28)

**Failure: a lost update.** Both workers read memory version V at the same moment. Worker GH
writes Airbnb and Figma; then worker LA, still holding version V, writes Spotify and Linear on top.
If nothing stops it, LA's file replaces GH's, and Airbnb and Figma vanish from memory. Half of
today's run is silently lost, and the next run would report every Airbnb and Figma posting as new.

**What the design will do (Smit's prediction): catch it.** The revision rule (PLAN section 4 and
rule M1) should reject the second write, because the writer read version V and the file is already
at V+1. The rejection should appear in the write log. The rejected worker should then re-read V+1,
re-apply its own boards to it, and write V+2, so memory ends up holding all four boards.

## How it will be triggered (defined by Claude)

1. **Forced race:** two real worker processes are made to read the same version (a barrier: neither
   writes until both have read), then both write.
   - Expected if the prediction holds: exactly one `ACCEPTED` V+1 and one `REJECTED`
     (read V, file at V+1) in `memory/*.log.jsonl`; then one more `ACCEPTED` V+2; and the final
     memory holds all four boards.
2. **Control, so the prediction means something:** the same race with a deliberately broken
   writer that skips the version check (labeled as a deliberate defect).
   - Expected: no rejection, and the final memory is missing one worker's boards. That is the
     lost update actually happening.

If the result differs from either expectation, `WORKERS.md` says so; this file is not edited.
