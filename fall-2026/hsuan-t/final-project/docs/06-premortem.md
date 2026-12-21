# 06 · Premortem

Packet document 6 of 10 ([index](README.md)).

The premortem is [failure/PREMORTEM.md](../failure/PREMORTEM.md). It was committed in `a30929e`,
before the trigger script existed (`3a2cd04`). Check the order with `git log --oneline -- failure/`.

**The predicted failure:** Claude bends a quote (writes "6+ years" when the posting says "2+"), the
rules trust the number, and a fitting job is skipped silently at step 5.

**The independent check:** `agent/quote_check.py`, plain string matching against the posting text,
no model.

**What happened when it was triggered on purpose** (PLANTED corruption, SEEDED posting): the check
found the planted quote and the verdict was `needs_isaac`, not skip. The counterfactual with the
check off was `skip (step 5)`, as predicted. The clean rerun gave `apply`. Raw outputs:
`failure/evidence/01-planted.txt`, `02-recovery.txt`. The recovery and Isaac's review:
[failure/RECOVERY_REVIEW.md](../failure/RECOVERY_REVIEW.md).

**Other failures predicted in writing before they were measured:**
[audit/PREDICTIONS.md](../audit/PREDICTIONS.md) (committed before the reviewer ran).
