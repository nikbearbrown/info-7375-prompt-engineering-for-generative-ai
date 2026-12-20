# Verification — WorthLoop

**Author:** Prasad Shinde
**Date:** 2026-12-19

## 1. How to verify

From the final-project directory, using Python 3.11
or newer:

    python3 --version
    python3 -B tools/verify.py

No third-party Python packages are required.

The verifier runs offline, executes the test suite
in a temporary copy and checks that the original
project tree remains unchanged.

## 2. Verification checks

| # | Check | Recorded full-run result |
|---|---|---|
| 1 | Sealed posting IDs hash | Passed |
| 2 | Sealed labels hash | Passed |
| 3 | Seal re-derivation | Passed |
| 4 | Final evaluation report rebuild | Passed |
| 5 | Final evaluation rebuild from corpus | Passed |
| 6 | Prefers/requires report rebuild | Passed |
| 7 | Approval record format | Passed |
| 8 | Handoff receipt format | Passed |
| 9 | Approved packet fingerprints | Passed |
| 10 | Outbox packet integrity | Passed |
| 11 | Automated test suite | Passed |
| 12 | Project tree unchanged | Passed |

The recorded full verification on 2026-12-17
produced:

    summary: 12 checks: 12 passed, 0 failed, 0 skipped. Full verification.

Exit code: 0.

Source: [Build 6 verification report](review/build6_verify_report_2026-12-17.md).

## 3. Python compatibility

The Build 6 test suite was executed using:

| Python version | Result |
|---|---|
| 3.11.16 | 760 tests, OK |
| 3.12.16 | 760 tests, OK |
| 3.13.17 | 760 tests, OK |
| 3.16.0a1 | 760 tests, OK |

The older macOS system Python, version 3.9.6,
was deliberately tested using:

    /usr/bin/python3 -B tools/verify.py

It refused execution with:

    refused: Python 3.11 or newer is required; nothing written.

Exit code: 2.

The evidence is preserved in the Build 6 report.
These are tested versions, not a guarantee of
compatibility with every Python release.

## 4. Independent verification

Manan Gandhi tested the standalone project ZIP
on 2026-12-18 using Debian GNU/Linux 13.3,
x86_64 and Python 3.13.5.

| Measurement | Observed result |
|---|---|
| Passed checks | 10 |
| Failed checks | 0 |
| Skipped checks | 2 |
| Exit code | 0 |
| Automated tests | 760, OK (skipped=1) |
| Project tree | 386 entries, unchanged |

Checks 3 and 5 were skipped because the sibling
corpus folders were not included in the standalone
archive.

This is partial verification. Skipped checks are
not counted as passed.

Sources:

- [Stranger run](STRANGER-RUN.md)
- [Saved verifier output](review/stranger_run_terminal_2026-12-18.txt)
- [Peer answers](review/peer_answers_2026-12-18.txt)

## 5. Negative verification

Verification must detect failure rather than only
confirm successful cases.

The [expected verification cases](tests/expected/verify_cases.md)
and [verification tests](tests/test_verify.py) cover
deliberately broken approved copies, malformed
records, unavailable corpus folders, unsupported
Python versions and failing test suites.

The Build 6 report documents the observed outcomes.

The controlled failure separately demonstrated
that matching a cited field and value does not
establish semantic correctness.

See [controlled failure evidence](packet/evidence.md).

### Checks that failed and subsequent revision

An earlier Python 3.11 test run failed
`test_hand_and_heldout_cannot_be_combined`.

The failure arose from Python 3.11's argument parser
comparing an argument value with its default by identity.
Build 4 changed the default handling and explicitly
rejected the conflicting arguments.

Before Build 4, Python 3.11 ran 729 tests with one
failure. After the correction, all 743 tests passed.
Build 6 subsequently passed all 760 tests on Python
3.11.

The failure and correction are documented in
[the Build 4 report](review/build4_packets_report_2026-12-16.md).
I also marked the original test-count prediction as
not held in PREDICTIONS.md.

## 6. Documentation verification

The document critique on 2026-12-18 found that
all 124 relative links across the ten packet
documents resolved in the full repository.

Following the README corrections, 146 relative
file links and 11 internal anchors also resolved.

Link resolution establishes that the target
exists. It does not establish that every
associated claim is correct.

The review findings and limitations are recorded
in [audit-note.md](packet/audit-note.md).

## 7. Verification limits

The recorded verification does not establish:

- General job-selection accuracy.
- Semantic correctness of every generated claim.
- Reliability with real applicant data.
- Compatibility with every operating system.
- Successful autonomous application submission.
- Results of an unperformed container audit.

These limits support the NARROW decision recorded
in [transfer-reflection.md](packet/transfer-reflection.md).

## 8. Final submission verification

On 2026-12-19, I ran the full verifier against
FINAL-CP77 (e8de74b5), using Python 3.13.17.

- Verification checks: 12 passed, 0 failed, 0 skipped.
- Automated tests: 760, OK.
- Approval records: 8, each with 9 columns.
- Handoff receipts: 6, each with 9 columns.
- Approved copies: 3, all verified.
- Outbox copies: 3, all verified.
- Project tree: 460 entries, unchanged.
- Exit code: 0.

The evaluation reports were rebuilt identically,
including the corpus-based rebuild.

A subsequent evidence-capture run failed check 12
because VERIFICATION.md changed during execution.
All other checks passed. The change coincided with
my documentation edits.

The rerun, with no further edits during execution,
passed all 12 checks and all 760 tests, with
461 project entries unchanged and exit code 0.

Both outputs are preserved:

- [Interrupted verification](review/final_verification_interrupted_2026-12-19.txt)
- [Successful rerun](review/final_verification_2026-12-19.txt)

The rerun was performed with FINAL-CP77 as HEAD
and the pending documentation changes present.