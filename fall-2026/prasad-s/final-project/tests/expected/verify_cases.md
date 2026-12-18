# verify_cases.md

Added 2026-12-17: the case list came from Claude's message.

These are expected outcomes, written before the verification command
is built or run.

## V1 — everything passes

- What I run: `python3.13 -B tools/verify.py` on a clean checkout
  with both sibling folders present.
- What I expect to see: one result per check, followed by a summary
  of passed, failed and skipped checks. The final sealed ids and
  labels match their hashes. The seal re-derivation passes.
  The final and pair reports rebuild identically. Every line in
  approvals.tsv and outbox/receipts.tsv has nine columns. Every
  approved and outbox copy hashes to its filename, and the outbox
  copies match their approved counterparts. The tests pass.
  Exit code 0, with no failures or skips.
- What would make me wrong: any check fails, a check is silently
  omitted, or verify reports success without running the checks.

The baseline as of 2026-12-17 is 749 tests, 7 approval lines,
5 receipt lines, 3 approved copies and 3 outbox copies.
These counts are reported from the files, not hardcoded.

## V2 — a changed approved copy

- What I run: in a temporary copy of the project, append one byte
  to one file under proposals/approved/, keeping its filename
  unchanged. Run `python3.13 -B tools/verify.py`.
- What I expect to see: verify reports a failed fingerprint check,
  naming the exact file. The remaining independent checks still
  run. Exit code 1.
- What would make me wrong: the changed copy passes, the failure
  does not name the file, or verify exits with code 0.

## V3 — a malformed receipt

- What I run: in a temporary copy, remove the ninth column from
  the first line of outbox/receipts.tsv. Run
  `python3.13 -B tools/verify.py`.
- What I expect to see: verify names outbox/receipts.tsv, line 1,
  and reports that it found eight columns instead of nine.
  Exit code 1.
- What would make me wrong: the malformed receipt passes or
  verify silently ignores it.

Repeat V2 and V3 together. Both failures must be reported in the
same run. Verify does not stop at the first failed check.

## V4 — without the sibling folders

- What I run: `python3.13 -B tools/verify.py` from an extracted
  copy of final-project without js1-contract-and-watch/ or
  js2-loop-tools-diff/.
- What I expect to see: the local hash checks, record checks,
  plain final report rebuild, pair report rebuild and tests run.
  The corpus-dependent seal re-derivation and final report rebuild
  with --from-corpus are marked "SKIPPED: sibling corpus folders
  not present". The summary distinguishes partial verification
  from full verification. Exit code 0 if every available check passes.
- What would make me wrong: verify crashes, reports the skipped
  checks as passed, or skips a check that requires only local files.

## V5 — unsupported Python version

- What I run: `python3.9 -B tools/verify.py`.
- What I expect to see: exactly one refusal line:
  "refused: Python 3.11 or newer is required; nothing written."
  Exit code 2. No checks run and no files are written.
- What would make me wrong: a Python traceback appears, the
  checks start running, or the command exits successfully.

## V6 — verify writes nothing

- What I run: record git status, the directory listing and
  SHA-256 hashes of every project file before running
  `python3.13 -B tools/verify.py`. Repeat the measurements
  afterwards. Keep the comparison files outside the project.
- What I expect to see: the before and after records are identical,
  including ignored and untracked files. No caches, approval lines,
  receipts or other files are created or changed. This holds for
  both passing and failing verification runs.
- What would make me wrong: any project file or directory is
  created, removed or changed by verify.

## V7 — running the tests

- What I run: `python3.13 -B tools/verify.py`.
- What I expect to see: verify runs the unittest suite using the
  same Python interpreter in a temporary copy of the project.
  It reports the actual number of tests run and their result.
  The temporary copy is removed afterwards. A failing test
  causes verify to exit 1.
- What would make me wrong: the tests are skipped silently, a
  failing test is reported as passed, or the tests leave files
  in the original project.

## V8 — the fingerprint prompt

- What I run: `python3.13 -B tools/approve.py approve
  packets/packet-constructed-6.md` in a temporary copy.
  Enter an incorrect fingerprint to stop without approval.
- What I expect to see: "Type the packet's full fingerprint
  (64 characters) to confirm:".
  The incorrect fingerprint is refused and nothing is recorded.
  For a proposal, the prompt still says "proposal".
- What would make me wrong: the packet prompt says "proposal",
  or the incorrect fingerprint is accepted.

## V9 — the help text

- What I run: `python3.13 -B tools/approve.py --help`.
- What I expect to see: the help text names both proposals and
  packets, all four actions, and APPROVAL.md v2.6.
  Exit code 0. Nothing is written.
- What would make me wrong: the help only names proposals,
  refers to an older version of APPROVAL.md, or omits an action.

## V10 — refusing a packet

- What I run: `python3.13 -B tools/approve.py refuse
  packets/packet-constructed-6.md` in a temporary copy.
  Confirm its fingerprint and enter a test refusal reason.
- What I expect to see: the command skips the question asking
  which posting the refusal turns on, because a packet holds
  exactly one posting. The remaining refusal prompts are
  unchanged. One refused line is appended to approvals.tsv
  with my reason as typed. No approved or outbox copy is created.
  Exit code 0 means the refusal was successfully recorded.
- What would make me wrong: the command asks me to identify
  a posting in the packet, fails to record my reason, or creates
  an approved copy.