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
