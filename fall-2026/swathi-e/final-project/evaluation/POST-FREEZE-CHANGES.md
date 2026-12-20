# Post-freeze changes

Changes to frozen implementation files after the implementation freeze
(evaluation/IMPLEMENTATION-FREEZE.md, frozen code at `0ff90d73`). The freeze record
and every existing evaluation result are left unchanged; this file records what
changed afterwards and why.

## 1. End-of-run conflict blocks (December 18, 2026)

**Source:** independent audit, finding 2 (duplicate-conflict enforcement).

**Rule (packet/PLAN.md section 8.7):** "Duplicate case numbers attributed to
different employers will be checked during processing and again at the end of the
run. Late conflicts will be recorded separately and affected results blocked from
release. Previously sealed records will not be modified."

**Problem.** The end-of-run check recorded conflicts in `logs/conflicts.json` and a
`blocked` list in `logs/stop.json`, but nothing enforced the block:

- `gate.authorized_for_use` never read the conflicts, so a blocked input whose
  independent check had passed (for example the first input to cite a case,
  answering "ambiguous") could be approved and authorized for use.
- The first input to cite a case usually passes its check. If it was a passed
  "match", it was not referred, had no review proposal and never reached the gate.
- A proposal in a managed run could be authorized before the run had finished its
  end-of-run conflict check (for example while paused).

**What changed** (the owner's decisions of December 18, 2026):

- `agent/loop.py`: at the end of the run, every blocked input without a review
  proposal receives one, with referral reason `end_of_run_conflict`. Its sealed
  evidence is only read (the proposal carries its SHA-256); the evidence, the
  pre-gate classification and the `referred` flag are not changed. These inputs are
  added to `outstanding_reviews` in `logs/stop.json`; the run summary's `referred`
  list (pre-gate referrals) is unchanged.
- `agent/gate.py`: `authorized_for_use` adds a blocking reason
  - `duplicate_conflict` for an input listed in `logs/conflicts.json`, even with an
    APPROVE receipt;
  - `conflict_check_pending` in a managed run (one with `state/run-state.json`)
    that has not stopped or has no `logs/conflicts.json` yet;
  - `conflict_log_unreadable` when `logs/conflicts.json` cannot be read.

**Tests.** Regression tests written first and committed red:
`tests/test_conflict_release.py`, commit `275c5668` (15 tests; 10 failed before the
fix). After the fix all 219 tests pass; no existing test was changed.

**SHA-256 of the changed frozen files**

| File | Frozen (IMPLEMENTATION-FREEZE.md) | After this change |
|---|---|---|
| `agent/loop.py` | `bb4eb7465514862cde2d717c2b688c0861b148ea74672486ad6b4ac24c5b6380` | `f3073e666a9f68e29d3c8990ef6715991bf675a7dc6d4f8dd528bf184a1a2603` |
| `agent/gate.py` | `4886f4d1f2c49a1c1e96abe0d14c0093db2f7fd1de80751cb16631996742c56c` | `204b27f57b3c82267756f5e6d9084e29318858d15421fd188ffb99a9c0f37e4e` |
| `agent/PROVENANCE.md` | `5bdb12e19f8bf6501df422f991240469c3b3ef68b25f6d7184593563e0798884` | `db3a26cc82cc9ffdb71c22327902503a3f9318f1010a7f1edac4078cdf164520` |

`agent/PROVENANCE.md` changed only by a new section recording this change. The
other 11 files listed in IMPLEMENTATION-FREEZE.md are unchanged.

**Effect on recorded results**

- HELDOUT-1 was not rerun. Its `logs/conflicts.json` is `[]` (zero conflicts), so
  no input was blocked and its recorded results (HELDOUT-1-RESULTS.md, score.json)
  remain unchanged. A read-only check of its three receipts before and after the fix
  gave the same review status and authorization for all 10 proposals
  (HELDOUT-1-017 approved and authorized, HELDOUT-1-031 refused, the others pending).
- FAILCASES-1 was not rerun. Its conflict (SYN-NSG-0001, inputs 002 and 003) now
  adds a `duplicate_conflict` reason to proposals 002 and 003. Both were already not
  authorized (failed independent checks); the REFUSE receipt for 002 and every
  authorization outcome are unchanged. Both blocked inputs already had proposals.
- No historical run folder was modified; the read-only checks left every file's
  SHA-256 unchanged.
- On SEEDED replay runs, the old and new code produce identical evidence records
  (apart from the sealing timestamp), identical pre-gate classifications and
  identical scorer results; the evidence files are byte-identical before and after
  the end-of-run conflict step.

**Remaining limitations**

- A standalone receipt store (a run directory without `state/run-state.json`, as in
  the gate unit tests) has no end-of-run conflict check, so `authorized_for_use`
  adds no conflict reason there. The block applies only to managed runs written by
  `agent/loop.py`.
- The block relies on `logs/conflicts.json` and `state/run-state.json`. Like the
  receipt index (packet/GATES.md 8.2), these files are not protected against someone
  deliberately editing them; deleting `state/run-state.json` would make a run look
  standalone.
- An end-of-run conflict proposal can still receive an APPROVE receipt when its
  independent check passed; that receipt never authorizes use while the input is
  listed in a conflict.
