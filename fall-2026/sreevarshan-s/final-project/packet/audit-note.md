# Audit note

## Predictions before critique

Before the review, I predicted that Rule 16 would refuse any
production record without an SSH signature, regardless of
whether other rules passed. This is recorded in
CONTROLLED_FAILURE_PREDICTION.md, commit 9b502db, before any
implementation or trigger.

## Failed cases

Two real failures occurred during development. First, the Dec
18 live run failed with SSL certificate errors on all 47
requests — the certifi fix resolved this (commit 86c9c32).
Second, the first signing-test proposal expired before
supervised_run was run on it. The held-out evaluation had no
failures (10/10). See eval/held_out/results_report.md.

## Gap Account

A reviewer with only the ZIP cannot verify: whether my private
key exists on my Mac, whether a passphrase was typed or cached,
whether I personally typed the approval prompts, or whether the
stranger ran the project independently. The FRICTIONAL entries
and STRANGER-RUN.md are the only accounts of these.

## Evidence available for author review

An inventory compiled by Claude. These are not the sections above, and they make no judgments; they list what exists in the project for each one.

### For "Predictions before critique"

- **[`CONTROLLED_FAILURE_PREDICTION.md`](../CONTROLLED_FAILURE_PREDICTION.md), commit `9b502db` (2026-12-17).** It was committed before the trigger (commit `1ca2785`) and is unchanged since. It predicts that a valid approval record in production mode is refused by Rule 16 with `AUTHENTICITY_REFUSAL`, and the shortlist is not written, even when the fingerprint matches, the timestamps are valid and every flag is acknowledged. It says it was written before anything was triggered or any fix was written.
- The outcome against that prediction is in [`output/controlled_failure_demo.txt`](../output/controlled_failure_demo.txt), which says "The prediction held".

### For "Failed cases"

- **Held-out evaluation:** [`eval/held_out/results_report.md`](../eval/held_out/results_report.md). It reports 10/10 passed, 0 failed, with no failing cases to list:

  | Event | Expected | Actual | Result |
  |---|---|---|---|
  | H01 | skip `senior_role` | skip `senior_role` | PASS |
  | H02 | skip `location_mismatch` | skip `location_mismatch` | PASS |
  | H03 | skip `sponsorship_conflict` | skip `sponsorship_conflict` | PASS |
  | H04 | skip `gone` | skip `gone` | PASS |
  | H05 | skip `keyword_only_role` | skip `keyword_only_role` | PASS |
  | H06 | propose [clearance_unverified, sponsorship_unverified] | same | PASS |
  | H07 | escalate `location_unknown` | escalate `location_unknown` | PASS |
  | H08 | escalate `liveness_error` | escalate `liveness_error` | PASS |
  | H09 | propose [sponsorship_unverified] | same | PASS |
  | H10 | propose (no flags) | propose (no flags) | PASS |

- **Controlled failure** (intended): [`output/controlled_failure_demo.txt`](../output/controlled_failure_demo.txt), commit `1ca2785`.
  - Case A was unsigned, and case B carried a forged signature. Both were run in PRODUCTION mode at a SEEDED clock, and both got `effective: refused_by_gate` and `written: []`.
  - Each failed Rule 16 only. In case B, `ssh-keygen -Y verify` exited 255 with "Could not verify signature".
  - `controlled_failure_check.py` exited 1 for both.
- **SSL failure on the first live run** (unintended): [`output/loop/20261218T025038Z/real/liveness_results.json`](../output/loop/20261218T025038Z/real/liveness_results.json).
  - All 47 requests have `"status": "error"`, `"http_code": null` and `CERTIFICATE_VERIFY_FAILED`.
  - The diagnosis and the certifi fix (commit `86c9c32`) are in [`evidence.md`](evidence.md) and in the README's Known Issues section.

### For "Gap Account"

A reviewer who has only the ZIP cannot verify these:
- **The private key.** The ZIP holds the public key in [`allowed-signers.txt`](../allowed-signers.txt) and signatures that verify against it. It cannot show where the private key exists, who holds it, or that it never left the author's Mac.
- **The passphrase.** It cannot show that the key has a passphrase, or that the passphrase was typed rather than supplied by an agent or a script.
- **The terminal session.** It cannot show that the author typed the name, fingerprint prefix, decision and flag acknowledgements in an interactive terminal.
- **The stranger run.** It cannot show whether someone other than the author ran the project independently. [`STRANGER-RUN.md`](../STRANGER-RUN.md) is the only account of it.

## Reviewer findings

## My Judgments — December 17, 2026

**Limit 3 — Real SSH signing path: GENUINE, significant.**

**Status: CLOSED — Dec 19.** End-to-end production workflow verified on Dec 19. See FRICTIONAL.md entry dated Dec 19 and commit a84f7cc.

The tests use a fake ssh-keygen implementation. Although the
controlled failure showed that a forged signature is rejected,
I needed to demonstrate that a genuine signature created by
my private key would pass verification end-to-end.

I personally ran agent.approve with my private key and
passphrase, verified the resulting signature with
controlled_failure_check.py, and confirmed that supervised_run
accepted the approved proposal in production mode (commit
a84f7cc). This closes Limit 3.

## Remaining limits: my personal judgments — December 19, 2026

**Limit 1: what a signature proves.**
- Proposed disposition: partially genuine.
- Author judgment: PARTIALLY GENUINE. The signature proves
  possession of the key and passphrase, not who typed. I accept
  this as a real limitation that the documentation acknowledges
  honestly.
- Evidence: [`agent/approve.py`](../agent/approve.py), lines 50–51: `ssh-keygen` runs with `SSH_AUTH_SOCK` removed. The trusted key is [`allowed-signers.txt`](../allowed-signers.txt), commit `b66b54e`.

**Limit 2: Claude runs as the same macOS user.**
- Proposed disposition: genuine.
- Author judgment: GENUINE. Claude could technically edit
  allowed-signers.txt. I accepted this risk and rely on git
  history for detection, not prevention.
- Evidence: [`tests/test_register.py`](../tests/test_register.py), `test_policy_refuses_allowed_signers`. `git log -- allowed-signers.txt` shows two commits: `3641a30` and `b66b54e` (the author's key).

**Limit 4: the production path end to end.** *Updated 2026-12-19.*
- Proposed disposition: partially genuine.
- Author judgment: PARTIALLY GENUINE. The mechanism is now
  demonstrated end to end on Dec 19 (commit a84f7cc), but it
  rested on synthetic liveness. I accept the proposed
  disposition.
- Evidence: commit `a84f7cc`, [`output/audit.jsonl`](../output/audit.jsonl) (`2026-12-19T17:29:25Z`, effective `approve`), [`output/approved_shortlist.json`](../output/approved_shortlist.json).

**Limit 5: held-out labels written by Claude after reading gate.py.**
- Proposed disposition: genuine.
- Author judgment: GENUINE. Claude wrote the held-out labels after reading gate.py, not independently. I spot-checked H03, H05, and H10 myself and confirmed they matched my reading of the spec. 10/10 shows consistency, not independent generalization.
- Evidence: [`eval/held_out/results_report.md`](../eval/held_out/results_report.md) (10/10). Author spot-checks in [`FRICTIONAL.md`](../FRICTIONAL.md), commits `92d19ec` and `2b42ad0`.

**Limit 6: test-mode evaluation runs and a SEEDED clock.**
- Proposed disposition: false positive as a defect, genuine as a scope limit.
- Author judgment: FALSE POSITIVE as a defect — each seeded
  run is clearly labeled. GENUINE as a scope limit — these
  runs do not show how the gate behaves on live postings.
- Evidence: [`agent/loop.py`](../agent/loop.py) docstring labels `eval_seeded` and `eval_changed` as test mode.

**Limit 7: Claude's changes to copied eng_job_5 code.**
- Proposed disposition: false positive as a risk.
- Author judgment: FALSE POSITIVE as a risk. Every change is
  listed, tested, and visible in git. I reviewed the import
  changes and Rule 16 modification myself.
- Evidence: commit `3641a30` (Phase 1 copy). Changes listed in [`SOURCES.md`](../SOURCES.md).

**Limit 8: Phase 3 forged production-shaped records.**
- Proposed disposition: partially genuine.
- Author judgment: PARTIALLY GENUINE. The records are harmless
  in their current location and clearly labeled as not
  approvals. I will delete them with temporary outputs after
  grades.
- Evidence: [`output/controlled_failure_demo.txt`](../output/controlled_failure_demo.txt), commit `1ca2785`. Records not committed; not in ZIP.

**Limit 9: not checked.**
- Proposed disposition: genuine.
- Author judgment: GENUINE. I did not check the terms of
  service before making live requests. This is a real gap
  I accept.
- Evidence: 94 live requests made on 2026-12-19. No file records a terms-of-service review.

## Known limits recorded by Claude (for the author to check, not to trust)

1. **What a signature proves.** It proves that the private key `~/.ssh/final_project_approval` and its passphrase were used. It does not prove who was at the keyboard.

2. **Claude runs as the same macOS user.** It could edit [`allowed-signers.txt`](../allowed-signers.txt), the code or the tests. Detection relies on `git diff` and review.

3. **The real signing path has never run.** *(Original finding, kept for record.)*

   **Status: SUPERSEDED by the 2026-12-19 evidence.** Real signing, approval and supervised run happened in commit `a84f7cc`. `controlled_failure_check.py` verified every rule PASS including Rule 16. `supervised_run` gave effective `approve`. See [`evidence.md`](evidence.md) and [`FRICTIONAL.md`](../FRICTIONAL.md), commit `41c7b17`.

4. **The production path has never run end to end.** *(Original finding, kept for record.)*

   **Status: SUPERSEDED.** Production path ran end to end on 2026-12-19. Evidence rested on synthetic liveness, clearly labeled throughout.

5. **The held-out labels were written by Claude after reading `gate.py`.** 10/10 shows consistency, not generalization.

6. **The two loop evaluation runs are test mode** with a SEEDED clock and TEST records.

7. **What Claude changed in copied eng_job_5 code:** import lines, Rule 16, signing step in approve.py, certifi TLS context, new modules loop.py and eval_events.py.

8. **Phase 3's forged production-shaped records** name the author as reviewer. Gitignored, labeled, never in approvals/.

9. **Not checked:** Greenhouse and Lever terms of service.