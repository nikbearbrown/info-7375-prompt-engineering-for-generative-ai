# Provenance of copied files

Copied unchanged on 2026-12-16 from branch `js5-gate-register-run-swathi-e`,
commit `651b1c2ae45f2140c5d866249339ce9db27e760b`, folder
`fall-2026/swathi-e/js5-gate-register-run/`. Each copy was checked
byte-identical to the source with `cmp`.

| File here | Source path | SHA-256 before (source) | SHA-256 after (copy) |
|---|---|---|---|
| `agent/gate.py` | `agent/gate.py` | `c5196032690c7e0bea4ef0a4d2d3e667221f9180ac1ca103daf7675aef95ebcc` | `c5196032690c7e0bea4ef0a4d2d3e667221f9180ac1ca103daf7675aef95ebcc` |
| `agent/js3/__init__.py` | `agent/js3/__init__.py` | `5c141604c3bbc6fc5a7bef80967c3bce1d5fb91c7f635549fbf03e89e4c1f604` | `5c141604c3bbc6fc5a7bef80967c3bce1d5fb91c7f635549fbf03e89e4c1f604` |
| `agent/js3/descriptions.py` | `agent/js3/descriptions.py` | `f36c9a488884f330889bc01d3cfc5cd66530ff837a7788f6e73d6b740fc2f380` | `f36c9a488884f330889bc01d3cfc5cd66530ff837a7788f6e73d6b740fc2f380` |

`agent/js3/descriptions.py` is copied only because `gate.py` imports it; in JS5 it
was itself copied from JS3 (JS5 commit `fb0143ad`). `agent/__init__.py` is new,
not copied. The docstrings inside the copied files still describe JS5 and JS3;
they are left unchanged here. Adaptation to packet/GATES.md happens in later commits.

## Changes after copying (2026-12-16)

- `agent/gate.py` was rewritten to packet/GATES.md (commit `465736c7`) and
  tests/test_gates.py (commit `ed737834`). Reused from JS5: canonical JSON +
  SHA-256 fingerprint, owner-only and fingerprint-match checks, actual-clock UTC
  timestamps, append-only JSON writing and the review text. Removed (GATES.md 8.7):
  24-hour expiry, 48-hour data age, REVOKE, ESCALATE, simulated clock, and the
  JS5-specific decide() checks, review budget and pause. SHA-256 after adaptation:
  `a6f5b30d3263779c7641be21e2fa85d04a0e582411294682b86a736dda1d1fb3`. The unchanged copy is in commit `5d8e47f1`.
- `agent/js3/__init__.py` and `agent/js3/descriptions.py` were deleted: the
  adapted gate.py no longer imports them. They remain in commit `5d8e47f1`.

## JS4 files copied unchanged (2026-12-17)

Copied unchanged on 2026-12-17 from branch `js4-plan-evidence-memory-swathi-e`,
commit `07bf7f9a75a7af3095df42b7bf2f8b67fe0f9e7f`, folder
`fall-2026/swathi-e/js4-plan-evidence-memory/`, with `git show <commit>:<path>`.
Each copy was checked byte-identical to the source with `cmp`.

| File here | Source path | SHA-256 before (source) | SHA-256 after (copy) |
|---|---|---|---|
| `agent/policy.py` | `agent/policy.py` | `cc756d46844e5b5d43b914e20bd02eeb283a82a4d51ab3a09c305f88730506ed` | `cc756d46844e5b5d43b914e20bd02eeb283a82a4d51ab3a09c305f88730506ed` |
| `agent/memory.py` | `agent/memory.py` | `4c85bcab1c6f6fc43f6501b835049df403f8602d05f918db46b76b746d268b2c` | `4c85bcab1c6f6fc43f6501b835049df403f8602d05f918db46b76b746d268b2c` |
| `agent/formats.py` | `agent/formats.py` | `b43d8e8f53f4624bb2bce2937c299a3113ee240a648584822c51aa4dc4546225` | `b43d8e8f53f4624bb2bce2937c299a3113ee240a648584822c51aa4dc4546225` |

`agent/formats.py` is copied because `policy.py` and `memory.py` import it. The
docstrings inside the copied files still describe JS4; they are left unchanged
here. Adaptation to packet/PLAN.md and packet/ACTION-SURFACE.md happens in later
commits, after the milestone-1 tests (packet/PLAN.md section 8). Only the
NetworkGuard pattern from JS4 `agent/run.py` will be reused; `run.py` itself is
not copied (packet/PLAN.md section 8, decision 14).

## Changes after copying the JS4 files (2026-12-17, milestone 1 batch 1)

Adapted by Claude Code (Opus 5.5) to packet/PLAN.md sections 3, 8 and 9, packet/ACTION-SURFACE.md
and the milestone-1 tests (commit `53609c5d`); no test file was changed.

- `agent/policy.py` was rewritten. Reused from JS4: PolicyError / BudgetExceeded /
  RunTimeExceeded, integer limit validation, the injectable monotonic clock read once
  at construction, the rule that exactly the time limit is allowed, counting only
  authorized operations, and resolved-path write checks. Removed: Greenhouse and Ashby
  hosts, the terms-of-use gate, HTTP fetch and retry, and request prioritization.
  Added: replay/live modes (live needs the owner's flag), PLAN.md section 3 limits,
  read allow-list, writes only under runs/<run_id>/{state,evidence,review,receipts,logs},
  sealed evidence, SHA-256 checks, and usage carried across resume. SHA-256 after
  adaptation: `0758ec50e6f015b25c6ce25991423c8bb13ac17f2aa06607633f1ad38802802b`. The unchanged copy is in commit `69a908b1`.
- `agent/memory.py` was replaced by `agent/state.py` (run state for pause and resume).
  Reused from JS4 memory.py: the exclusive file lock, atomic replace through a temporary
  file, fsync'd append-only history and rejection logs, and compare-and-swap on the
  version. Replaced: the js4-memory/1 posting and board schema and prepare_proposal.
  `agent/memory.py` was deleted; nothing imports it. The unchanged copy is in commit
  `69a908b1`. SHA-256 of state.py: `6f166c936dfd3d089023b7bfb93d9fe7a713b99ff4f4809bb502f23b16c0d4fa`.
- `agent/formats.py` is unchanged; state.py uses its `utc_now`.
- `agent/retrieve.py` is new (not copied). Its newest-first order is the one in
  tools/search_dol.py (`newest_first`). SHA-256: `bb8c2520849f7bcaf3f57ed4dd1b01615f3ab086b5053899ee2e8fa1bc46096f`.

## Milestone 1 batch 2 (2026-12-17)

Written by Claude Code (Opus 5.5) to packet/PLAN.md sections 8 and 9 and the milestone-1 tests
(commit `53609c5d`); no test file was changed.

- `agent/checks.py` is new. Standard library only; it reads the slim file itself and does
  not import retrieve.py, model.py or loop.py (PLAN.md 8.6). SHA-256: `275022cb811d113dbf670aaf51870aab510a0c10d4edc6c19d4dd7721afc8bf9`.
- `agent/model.py` is new (replay mode only). `NetworkGuard` is a pattern from JS4
  `agent/run.py` NetworkGuard (branch js4-plan-evidence-memory-swathi-e, commit
  `07bf7f9a`): the same TARGETS / save / block / restore structure, with subprocess
  targets added and ReplayError raised instead of the JS4 PolicyError. run.py itself is
  not copied (PLAN.md 8.14). The response schema and the code-fence rule follow
  tools/preflight_isolation.py (T4). SHA-256: `962f3b991e4a42b3031dfc320bec7d2692a40cd53561a55a8f5c6ff4bd6506a9`.
- `agent/loop.py` is new. SHA-256: `c5e5dceb21e62f7c9ab6d7ec2edf6e253dc44c26b7989b19d0716dd686446051`.
- `agent/gate.py`: `authorized_for_use` gained the keyword `real_run=False`. With
  real_run=True only "human" receipts count, and any intact test receipt adds a reason
  (PLAN.md section 8, Implementation and testing). `review_status` gained an optional
  `sources` argument (default: both sources, so earlier behaviour is unchanged).
  tests/test_gates.py is unchanged and passes. SHA-256 after this change: `e85108ce76498e7e6a075d3377b8f4d72fa46cedd97a8599bef7c3d2e4ebb4f1`.

## Milestone 2 code (2026-12-17)

Written by Claude Code (Opus 5.5) to packet/PLAN.md sections 8-11, packet/GATES.md, packet/ACTION-SURFACE.md
and the milestone-2 tests (commits `320cb417`, `62a6794a`, `df42b850`); no test file was changed.

- Symlink write fix (regression tests in tests/test_symlink_writes.py):
  - `agent/policy.py`: `check_write` now checks the path as written and on disk; the run
    directory, every folder below it and the target must not be symbolic links, and the
    resolved path must stay inside the resolved subfolder. New `check_run_dir`.
    Before the fix, a linked run subfolder let writes land outside the run directory.
    SHA-256: `cbc9f834bc9c7e728a4fd064298ceab0409a573de8816b7563ea74d4c722a46a`.
  - `agent/loop.py`: refuses a linked run directory or state/ folder before touching state;
    stops with validation_failure when another run subfolder is a link; the stop record and
    end-of-run check tolerate unreadable evidence. SHA-256: `95b56eeac9a92222a12f178c15378254e8c1fbdaa65b6173d87e2f5f31413d28`.
  - `agent/gate.py`: `ReceiptStore.save` and `log_error` refuse linked folders or files
    (the receipt write fails as an OSError, so record_decision blocks the decision).
    tests/test_gates.py is unchanged and passes. SHA-256: `4886f4d1f2c49a1c1e96abe0d14c0093db2f7fd1de80751cb16631996742c56c`.
- `agent/review_cli.py` is new (owner review: full fingerprint shown, typed fingerprint,
  role owner, decision_source "human", no option to change either). SHA-256: `67f30f4b4625b09b253e356dd9d39a503497b4368c9d41dd297ced4c583c64b1`.
- `evaluation/score.py` is new (PLAN.md sections 10 and 11, owner choices 11.1 option b and
  11.5 option a; reads no gate receipts and no matcher code). SHA-256: `6b01c4b4b569782e4ebaca100ae01288fb480b3d038325cd395f0cd8a124ee98`.
- `agent/model.py`: live mode (LiveSource, live_command, live_env). The launcher command,
  environment keys, FIXED_ENV, system prompt, built-in allow lists and stream parsing follow
  tools/preflight_isolation.py (commit `12c091d2`); tests compare the command and
  environment with that file directly. Replay keeps NetworkGuard; live does not use it.
  No real claude -p call was made: tests use a fake runner, and a read-only check of the
  real PASS record (run 20261217T031005Z) used a stubbed --version. SHA-256: `ffc6f3b5f351107f084b601216a00e6dbc62d68f95c1ccd77a75702c52bf918b`.

## Milestone 3 code (2026-12-17)

Written by Claude Code (Opus 5.5) to packet/PLAN.md sections 3, 8.9, 8.10, 8.15 and 10.5,
packet/DATA-BOUNDARY.md section 8 (commit `0363b858`) and the milestone-3 tests (commit `7aff12fd`);
no test file was changed.

- `config/manifest.json` is new: slim SHA-256 from DATA-BOUNDARY.md section 8, recomputed from the
  file's bytes on 2026-12-17 and identical; dev.csv and heldout.csv SHA-256 from
  evaluation/SPLIT-FREEZE.md. No reference labels. SHA-256: `842da4a3f7e8fb8009e77a3b7cfaf70ac590b3513a8d5bd99b48888aee9ac6cf`.
  A read-only check hashed the real slim file and dev.csv against it (both match); heldout.csv
  was not read.
- `agent/manifest.py` is new (load, sha256_file, verify). SHA-256: `67e032a421ab43ce83a67ac2d723fa1f219b4bd00ad38cf65c8b4c9861139cf0`.
- `tools/split_labels.py` is new (default columns company, posting_title, label, legal_entity;
  --column mapping; prints counts and hashes only). It was run only on synthetic files in the
  tests; the real LABELS.csv was never opened. SHA-256: `9020f23c79936dec6cfc1bccdac982d81ce34823f596379931994be2c8c79f52`.
- `agent/loop.py`: live mode wired. Config keys per mode; model.LiveSource is verified before
  the run directory is created (any refusal becomes RunRefused); NetworkGuard only in replay;
  the policy counts live model calls as before; a LiveRefused during a run stops it with
  validation_failure. No real claude -p call was made (fake runner in the tests).
  SHA-256: `bb4eb7465514862cde2d717c2b688c0861b148ea74672486ad6b4ac24c5b6380`.

## Post-freeze change: end-of-run conflict blocks (2026-12-18)

Changed by Claude Code (Opus 5.5) after the implementation freeze, for independent audit finding 2
(packet/PLAN.md 8.7), to the regression tests in tests/test_conflict_release.py (commit `275c5668`);
no existing test was changed. Recorded in evaluation/POST-FREEZE-CHANGES.md.

- `agent/loop.py`: every blocked input without a review proposal receives one at the end of the run
  (referral reason `end_of_run_conflict`); sealed evidence is only read. SHA-256:
  `f3073e666a9f68e29d3c8990ef6715991bf675a7dc6d4f8dd528bf184a1a2603`.
- `agent/gate.py`: `authorized_for_use` refuses an input listed in `logs/conflicts.json`, a managed run
  that has not completed its end-of-run conflict check, and an unreadable conflict log. Standalone
  receipt stores are unchanged. SHA-256: `204b27f57b3c82267756f5e6d9084e29318858d15421fd188ffb99a9c0f37e4e`.
