# Recovery review

11 December 2026

## What my four checks showed

My first two checks showed that the lookup plan and trace both pointed to Databricks posting `8546367002`. The third check opened the saved response and showed a posting URL ending in `gh_jid=8324875002`. The fourth found zero matches for `"id":8546367002` in that response.

That matched my prediction. The planted trace recorded HTTP 200 and `open`, and its SHA-256 matched the saved bytes. The independent checker read the `id` inside the response, identified the other posting, and flagged one unsupported `open` claim. I kept the planted proposal on hold. Its gate receipt stayed `DEFERRED`.

## What I checked before approving

Before approving `P-PLANTED-2026-12-11-2`, I checked that the proposal covered one Databricks posting and cited its genuine R5 response. The saved body named `8546367002`, and the independent check passed all eight R5 records. The proposal listed the United States as the location and showed that the posting was silent on sponsorship. I checked the rebuilt fingerprint before using it for the decision.

## My decision

I approved the rebuilt proposal for manual review at 4:24:17 p.m. ET under `D-PLANTED-2026-12-11-2`. The evidence matched the exact posting and was within the six-hour window. I explicitly acknowledged that sponsorship remained unknown. The gate recorded `APPROVED` against fingerprint `e7c7be6e398ec261adc3244668df399bef8476f4e95db11112daa1b564cb775d` and wrote the review list under `failure/planted/approved/`.

Evidence in `evidence/failure/2026-12-11-trigger.txt`, `evidence/failure/2026-12-11-rebuild.txt`, and `evidence/failure/2026-12-11-recovery-decision-as-pasted.txt`.
