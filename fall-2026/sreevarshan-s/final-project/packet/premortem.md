# Premortem

## The failure predicted before building

**Prediction, committed by the author in `9b502db` before any code was copied or any trigger was run** ([`CONTROLLED_FAILURE_PREDICTION.md`](../CONTROLLED_FAILURE_PREDICTION.md)): a valid-looking approval record run through the supervised runner in production mode would be refused by Rule 16 with `AUTHENTICITY_REFUSAL`, and no shortlist would be written, even though the fingerprint matched, the timestamps were valid and every flag was acknowledged.

**Why the author expected it** ([`FRICTIONAL.md`](../FRICTIONAL.md), 2026-12-17). In eng_job_5, Rule 16 set `rules[16] = (False, AUTHENTICITY_REFUSAL)` unconditionally in production. That was the fail-closed answer to review finding R1: a JSON file with the right strings cannot be told apart from one written by any other process. It also meant no production approval could ever act, and the instructor deducted a mark in JS5 for not demonstrating a genuine production approval, or a refusal when posting content changed.

**What happened.** Commit `1ca2785`, [`output/controlled_failure_demo.txt`](../output/controlled_failure_demo.txt):
- The prediction held. With the fix in place (Rule 16 now verifies an SSH signature), an **unsigned** production record passed rules 0–15 and failed Rule 16 alone: `refused_by_gate`, nothing written.
- A second case added by Claude, a **forged** `ssh_signature` string, was rejected by the real `ssh-keygen -Y verify` (exit 255) and also failed Rule 16 alone.
- [`controlled_failure_check.py`](../controlled_failure_check.py), which does not import `agent/`, recomputed the same fingerprint `fda67356…c75b` and reached the same verdict.

The ordering `9b502db` (prediction) → `a0fba13` (decision D6) → `3641a30` (fix) → `1ca2785` (trigger) can be checked with `git log`.

## Other ways this could fail

| Failure | Likelihood | Mitigation | Status |
|---|---|---|---|
| The author approves without reading the flags | Medium | Every flag must be typed by name, along with the fingerprint prefix | In code ([`agent/approve.py`](../agent/approve.py)); tested with a scripted TTY |
| The signing key is loaded into ssh-agent, so any process running as the author can sign | Medium (macOS can add keys to the agent automatically) | `SSH_AUTH_SOCK` removed before `ssh-keygen -Y sign`; the author keeps the key out of the agent | Tested that the variable is removed (`test_ssh_sign_command_and_no_agent`). Whether the key is in the agent is the author's to check |
| `allowed-signers.txt` is replaced with another key | Low, but Claude runs as the same macOS user | No agent code writes it (tested); the author committed it in `b66b54e`; any change shows in `git diff` | Detectable, not preventable. No settings rule is relied on (author's decision) |
| The real `ssh-keygen` behaves differently from the test fake ([`tests/fake_ssh.py`](../tests/fake_ssh.py)) | Medium | Real `-Y verify` ran against a forged signature in Phase 3 | **Open:** real `-Y sign` and a passing `-Y verify` have never run |
| Stale evidence treated as fresh, or a seeded clock presented as real | Low | Rules 3 and 13; production refuses an injected clock with `approvals/` or `output/` | Tested in eng_job_5 and carried over; every seeded run is labelled SEEDED |
| An ATS changes its response shape, so live postings look gone | Medium | Anything other than 200-with-matching-id or 404 is `error` → escalate, never propose | Tested with fake responses |
| Missing Greenhouse text read as "no sponsorship problem" | High without the rule | C24: no text means both flags stay unverified | Held-out H06 and dev D01 confirm |
| Held-out labels "fixed" after seeing results | Medium | `FROZEN.sha256`, checked by a test and by `agent.eval_events` before running | Frozen before the run; the run used unchanged files |
| Held-out labels share the gate author's blind spots | **High**: Claude wrote both | The author spot-checked H03, H05 and H10 ([`FRICTIONAL.md`](../FRICTIONAL.md)) | **Open:** see [`evidence.md`](evidence.md) |
| A live run proposes nothing, so the real approval path cannot be shown | Medium (most postings are skipped) | None needed: that is a valid outcome; the signed path can still be shown on a refusal | Open until `--live` runs |
