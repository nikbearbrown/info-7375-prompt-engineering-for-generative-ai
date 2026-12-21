
# The controlled failure
*Written by Anisha, before the trigger exists. Committed blank first.*

## 1. The failure I expect

I expect the agent to report that all shortlisted jobs are live even when one of the jobs is already closed.

## 2. How I will trigger it on purpose

I will use a copy of the shortlist containing one active job and one closed job. I will create a report that incorrectly says both jobs are live without changing the original data.

## 3. The independent check that should catch it

The independent checker should compare the claims in the report with the saved live-check records. It should catch any difference between the report and the actual evidence.

## 4. What I expect the check to report

I expect the checker to report one mismatch because the closed job has an HTTP 404 record but the report claims it is live. I also expect the gate to refuse the changed shortlist.

## 5. My planned recovery

I will remove the closed job, correct the report and run the checker again. I expect zero mismatches after recovery. I will check the fingerprint, approval expiry and live-check age before accepting the recovered shortlist. If there is no valid approval for the recovered shortlist, I will ask for fresh approval.

## 6. My review of the recovery (after it ran)

The trigger and recovery went as I predicted in sections 4 and 5. The checker detected one contradiction in the stale report, and the gate refused the changed shortlist.

When the recovery tried to reuse my old approval, the gate refused it even though the fingerprint matched because the approval had been revoked.

Before accepting the recovery, I checked that the closed posting was removed, the corrected report had zero contradictions, and the remaining posting returned HTTP 200. I then provided fresh approval and confirmed that the gate returned APPROVE.

I accepted the recovery because the fresh approval requirement was actually enforced, not just displayed as a warning.
