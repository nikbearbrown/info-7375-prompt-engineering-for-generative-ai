# Controlled failure: the prediction, written before the run

**Provenance:**
- This is Siddi's prediction, adapted from a draft by another AI assistant (pasted at about 06:22 ET). Siddi sent it in first person at about 06:24 ET and chose this header.
- One phrase was changed on Siddi's choice (06:25 ET), so that the failure happens in the supervised run rather than on a test shortlist: "create a test shortlist, approve it" became "approve today's real proposal".
- It was committed before today's supervised run started. The trigger, the check's output and the recovery are recorded below it later.

## Prediction (written before the run)

* The failure I expect: I expect a posting's location or liveness status to change after approval while the original approval record still says approved. If the gate does not properly validate the fingerprint, it could incorrectly accept the modified shortlist.
* How we will trigger it on purpose: I will approve today's real proposal and deliberately change one posting's location or liveness status without creating a new approval.
* The independent check that should catch it: I will use a separate Python test to independently calculate the SHA-256 fingerprint of the modified proposal and compare it against the original approved fingerprint.
* What "caught" will look like in the records: I expect the original and recalculated fingerprints to differ. The independent test should identify the mismatch and confirm that the original approval cannot authorize the modified proposal.
* How I will decide on the recovery once it's caught: I will inspect the changed posting and its evidence, decide whether it should remain in the shortlist, and require a fresh approval for the updated proposal before allowing the supervised run to continue.

## The trigger, chosen by Siddi (07:49 ET, after approving)

Siddi approved today's real proposal at 12:48:21Z (07:48:21 ET; `evidence/approvals/approvals.jsonl`). The
baseline on the unchanged proposal is in `evidence/controlled-failure/1-baseline-console.txt`: the gate's check
counted the approval, release wrote both postings, and the independent check passed.

Siddi's choice of change, verbatim (07:49 ET):

> My suggestion is to take the Radar posting and change its liveness status from live to gone while keeping the original approval fingerprint unchanged.
>
> I think this is a meaningful test because even a highly relevant job should not be released if it is no longer available. The gate should reject the modified proposal, and if it doesn't, the independent check should catch the mismatch

## What happened (SEEDED; 07:50 ET, commit 68060da9)

- The seeded copy `runs/2026-12-13T11-29-30Z/js5/proposal-after-change.json` differs from the approved proposal only
  in `stripe:8243617` liveness `live` -> `gone` and a `_seeded_change` label. Its stored fingerprint was left as approved.
- The gate failed as predicted: `python -m js5 check` said "APPROVAL COUNTS", and `python -m js5 release` released both
  postings, Radar included as gone. Because the release file is named after the stored fingerprint, it also
  OVERWROTE the legitimate 07:48 release (`runs/.../released-b5cfb8ab70b2.json`; the original is in commit 20ca63f6).
  Console: `evidence/controlled-failure/2-trigger-console.txt`; the wrong release:
  `evidence/controlled-failure/2-wrong-release-b5cfb8ab70b2.json`.
- The independent check caught it (exit 1): recomputed `816912516eef…` != approved `b5cfb8ab70b2…`; "the file's own
  'fingerprint' field is stale"; "changed: stripe:8243617 liveness: 'live' -> 'gone'".
- Not predicted: the overwrite of the earlier, legitimate release.

## The fix Claude proposed (07:51 ET), and the tests

`evidence/controlled-failure/fix.diff`: the gate recomputes the fingerprint from the evidence every time
(`gate.current_fingerprint`) instead of trusting the stored field, in `approval_counts`, `record` and release; a new
`rebuild` command classifies again from the evidence and gives a new fingerprint. Four new tests for a file edited
after approval. Against the old gate the key one fails ("True is not false"; `3-tests-old-gate.txt`); with the fix,
17/17 pass (`4-tests-fixed-gate.txt`). The fixed gate refuses the seeded copy and still counts Siddi's real approval
(`5-fixed-gate-console.txt`).

## Siddi's recovery decisions, verbatim (07:53 ET)

> 1. The fix: Based on the test results, the fix addresses the problem I expected. The gate was trusting the stored fingerprint instead of checking whether the evidence had changed. Recomputing it every time makes more sense. I would also prevent release files from being overwritten so that previous releases remain available for auditing.
>
> 2. The changed posting: I would refuse Radar in the seeded scenario. It doesn't matter how relevant the role is if the posting is gone. I would rebuild the proposal with only Revenue and review it again under the new fingerprint before approving it.
>
> 3. The overwritten release file: I'm fine with restoring the original release through the fixed gate, as long as the incorrect release is preserved as evidence. I don't want the recovery to hide the fact that the gate failed and overwrote a legitimate release.

## Recovery carried out (07:54 ET)

- Fix committed in 56078aae. Siddi reviewed the recompute fix (decision 1 above). The no-overwrite change Siddi asked
  for was implemented by Claude at 07:54 (`write_new`, open mode "x"; each release is
  `released-<fp12>-<UTC time>.json`) with one test; 18/18 tests pass.
- Decision 3: the wrong release was not deleted. It is renamed in place to
  `runs/2026-12-13T11-29-30Z/js5/released-b5cfb8ab70b2-WRONG-overwritten-by-seeded-failure.json` and copied in
  `evidence/controlled-failure/2-wrong-release-b5cfb8ab70b2.json`; git keeps the legitimate 07:48 original at 20ca63f6.
  The real, approved proposal was released again through the fixed gate:
  `released-b5cfb8ab70b2-20261213T125437Z.json`, identical to the 07:48 original in every field but `released_at`
  (`6-restore-release-console.txt`).
- Decision 2 (SEEDED scenario): `python -m js5 rebuild` re-classified the seeded copy. Radar is refused ("confirmed
  dead") by APPROVAL §4a; the shortlist is Revenue only; new fingerprint
  `ff39ec647ee12c828b90f558098087b4323a1292122076cf9c877f2b1325ab7c`; Siddi's 12:48 approval does not count for it
  (`7-rebuild-console.txt`). It waits for Siddi's own review and decision.

## Siddi's decision on the rebuilt SEEDED proposal, verbatim (08:53 ET)

> approve — I would approve the rebuilt Revenue-only proposal because its evidence remains unchanged, both evaluators consider it relevant, and Radar has been correctly removed under the liveness rule.

Siddi records it themself with `python -m js5 decide ... --proposal runs/2026-12-13T11-29-30Z/js5/proposal-after-change-rebuilt.json`.

## Fresh approval and release (08:54 ET)

- Siddi ran `decide ... approve --proposal runs/2026-12-13T11-29-30Z/js5/proposal-after-change-rebuilt.json` in their
  own PowerShell and pasted the output: recorded at 2026-12-13T13:54:11+00:00 for fingerprint `ff39ec647ee1…`.
- On the rebuilt (SEEDED) proposal: the gate's check counts the approval; release wrote
  `released-ff39ec647ee1-20261213T135441Z.json` with Revenue only; the independent check PASSED
  (`8-fresh-approval-console.txt`). The recovery Siddi set out is complete.

## New problem found after recovery (08:54 ET, not predicted)

The independent check now reports a FALSE ALARM on the real, approved proposal. `python -m js5 check` still counts
Siddi's 12:48 approval for `runs/2026-12-13T11-29-30Z/js5/proposal.json` (correct), but
`check/fingerprint_check.py` prints "CAUGHT" for the same file, comparing it with `ff39ec647ee1…` and reporting
"changed: stripe:8243617 liveness: 'gone' -> 'live'". Cause: the check compares a file with the NEWEST approval for
its run id, and the seeded scenario reused the real run id, so the run now has two approvals (APPROVAL §1b planned one
approval per run). `evidence/approvals/approvals.jsonl` also now holds a seeded-scenario approval next to the real one;
only its `proposal_file` name shows which is which. Not fixed yet: waiting for Siddi's decision.

## Siddi's decision on the false alarm, verbatim (09:04 ET)

> I would fix the independent check rather than leave the false alarm unresolved. It should identify the approval associated with the specific proposal, not simply use the newest approval for the run. I would also explicitly separate real and seeded approvals instead of relying on filenames to distinguish them.
> I would add tests to confirm that:
>
> * The original real proposal passes.
> * The rebuilt Revenue-only seeded proposal passes.
> * The tampered proposal still fails.
> * A seeded approval cannot authorize a real proposal.
>
> I would keep the false alarm documented in the audit note. I didn't anticipate that having two approvals under the same run ID would cause the independent check to fail. It shows that even the verification mechanism needs its own testing.

## The independent check fixed, as Siddi decided (09:06 ET)

Claude implemented Siddi's decision (`evidence/controlled-failure/check-fix.diff`):
- **Which approval:** `check/fingerprint_check.py` now uses the approval FOR THIS PROPOSAL: same run, same proposal
  creation time (`proposal_created_at` in new records; `created_at` in the approved snapshot for the two older
  records), and same kind. It no longer takes the newest approval for the run. It still imports nothing from js4/js5.
- **Real vs seeded, explicit:** new approval records carry `"seeded": true|false` and `proposal_created_at`. The two
  existing records were NOT rewritten; their kind is read from the `_seeded_change` label inside the approved
  snapshot, never from a file name. The gate refuses an approval of the wrong kind ("a seeded approval cannot
  authorize a real proposal", and the reverse).
- **Siddi's four tests** in `tests/test_fingerprint_check.py`, plus a replay of the false alarm and a test for the
  older records: 24/24 tests pass (`9-tests-check-fix.txt`).
- **On the real files** (`10-after-check-fix-console.txt`): the real proposal PASSES both the gate and the
  independent check (the false alarm is gone); the rebuilt seeded proposal PASSES both; the tampered seeded copy
  FAILS both, caught for two reasons (wrong kind of approval; fingerprint mismatch) with "changed: stripe:8243617
  liveness: 'live' -> 'gone'".
- One hard case the tests now cover: a seeded copy with NO evidence change has the same fingerprint and creation
  time as the real proposal, so only the explicit kind keeps its approval from authorizing the real one.
